"""여러 계층에 같은 값이 있어야 하는 상수·문구가 서로 어긋나지 않는지 확인한다. DB·LLM 호출 없음.

1) 화면(frontend)이 Checker·Pipeline 문구로 그룹 행·미판정·보류 안내를 알아본다 (ask_contract §8.3).
   v1.18부터 다섯 사유는 conditions[].reason_code로 먼저 알아보고, 코드가 없을 때만 문구로 비교한다(fallback).
   코드 값(checker.REASON_CODES ↔ frontend config/checkerReasons.ts CHECKER_REASON_CODE)도 여기서 대조한다.
   Checker 문구를 바꾸면 이 테스트가 실패한다. 그때는 아래 frontend 파일의 문구와
   frontend/src/components/__fixtures__/policyChecksFromChecker.json(실제 Checker 출력에서 가져온 픽스처)을
   같은 변경에서 다시 맞춘다. 픽스처는 v1.4.0 검색 결과의 정책 객체로 check_eligibility(profile, policy)를
   실행한 결과를 {정책ID_나이: 결과} 형태로 저장한 것이다.
2) 데이터 품질 '영향 항목'은 database/eligibility_fields.py 한 곳에서 관리한다.
3) 기본 데이터 릴리스 버전은 백엔드(handoff_data)와 프론트(loadGraph·vite.config) 경로가 같아야 한다.
"""

import json
import re
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.eligibility import checker  # noqa: E402
from backend.rag import pipeline  # noqa: E402
from database import eligibility_fields as fields  # noqa: E402

FRONTEND = PROJECT_ROOT / "frontend"
FIXTURE = FRONTEND / "src" / "components" / "__fixtures__" / "policyChecksFromChecker.json"


def ts_source(relative: str) -> str:
    return (FRONTEND / relative).read_text(encoding="utf-8")


def ts_string(source: str, pattern: str) -> str:
    match = re.search(pattern, source)
    if match is None:
        raise AssertionError(f"프론트 문구를 찾지 못했습니다: {pattern}")
    return match.group(1)


def ts_object(source: str, name: str) -> dict[str, str]:
    """`export const NAME ... = { key: 'value', ... }`의 문자열 값만 읽는다(주석 줄은 건너뜀)."""
    match = re.search(rf"export const {name}\b[^=]*= \{{(.*?)\n\}}", source, re.S)
    if match is None:
        raise AssertionError(f"프론트 상수를 찾지 못했습니다: {name}")
    return dict(re.findall(r"^\s*(\w+): '([^']+)',?\s*$", match.group(1), re.M))


def checker_reason(key: str) -> str:
    return ts_object(ts_source("src/config/checkerReasons.ts"), "CHECKER_REASON")[key]


def group_policy(logic: str) -> dict:
    """가상 조건 트리 (sample_only): 나이 조건 1개를 가진 루트 그룹."""
    tree = {"group_id": "G_SAMPLE", "logic": logic, "groups": [],
            "conditions": [{"type": "AGE", "operator": "BETWEEN", "value": "19~34", "name": "가상 나이"}]}
    return {"policy_id": "POL_SAMPLE", "graph_status": "FOUND",
            "graph": {"policy": {}, "eligibility": {"condition_tree": [tree]}}, "data_quality": {}}


class TestFrontendCheckerWording(unittest.TestCase):
    def test_group_reason_prefixes_match_checker(self):
        source = ts_source("src/lib/conditionGroups.ts")
        for logic in ("AND", "OR", "NOT"):
            with self.subTest(logic=logic):
                frontend = ts_string(source, rf"\b{logic}: '([^']+)'")
                result = checker.check_eligibility({"age": 25, "region": None, "income": None}, group_policy(logic))
                self.assertEqual(result["conditions"][-1]["reason"], frontend)

    def test_unjudged_prefixes_match_checker(self):
        # 미판정 사유: UNKNOWN 그룹(config/checkerReasons.ts unknownGroup)과 조건 구조 없음(conditionGroups.ts).
        prefixes = [checker_reason("unknownGroup"),
                    ts_string(ts_source("src/lib/conditionGroups.ts"), r"MISSING_TREE_REASON_PREFIX = '([^']+)'")]
        unknown = checker.check_eligibility({"age": 25, "region": None, "income": None}, group_policy("UNKNOWN"))
        missing = checker.check_eligibility({"age": 25, "region": None, "income": None},
                                            {"policy_id": "POL_SAMPLE", "graph_status": "MISSING_IN_GRAPH"})
        reasons = [unknown["conditions"][0]["reason"], missing["conditions"][0]["reason"]]
        for reason in reasons:
            with self.subTest(reason=reason):
                self.assertTrue(any(reason.startswith(prefix) for prefix in prefixes), reason)

    def test_missing_age_reason_matches_checker(self):
        # 화면이 비교하는 Checker 사유 문장은 config/checkerReasons.ts 한 곳에 모여 있다(TurnView는 그 상수를 쓴다).
        frontend = checker_reason("missingAge")
        result = checker.check_eligibility({"age": None, "region": None, "income": None}, group_policy("AND"))
        self.assertEqual(result["conditions"][0]["reason"], frontend)

    def test_reason_codes_match_checker(self):
        # v1.18: 코드 값은 checker.py REASON_CODE_* 한 곳에서 관리하고, 프론트 상수는 같은 값이어야 한다.
        source = ts_source("src/config/checkerReasons.ts")
        codes = ts_object(source, "CHECKER_REASON_CODE")
        reasons = ts_object(source, "CHECKER_REASON")
        self.assertEqual(set(codes.values()), set(checker.REASON_CODES))
        self.assertEqual(set(codes), set(reasons))  # 코드와 문장은 같은 종류끼리 1:1
        constants = {"missingAge": "MISSING_AGE", "unknownGroup": "UNKNOWN_GROUP", "invalidGroup": "INVALID_GROUP",
                     "qualityRequirement": "QUALITY_REQUIREMENT", "qualityHold": "QUALITY_HOLD"}
        for key, suffix in constants.items():
            with self.subTest(key=key):
                self.assertEqual(codes[key], getattr(checker, f"REASON_CODE_{suffix}"))

    def test_reason_code_rows_carry_matching_wording(self):
        # 각 코드가 붙은 Checker 행의 사유에는 프론트가 fallback으로 비교하는 문장이 들어 있다(1:1 대응).
        source = ts_source("src/config/checkerReasons.ts")
        by_code = {code: ts_object(source, "CHECKER_REASON")[key]
                   for key, code in ts_object(source, "CHECKER_REASON_CODE").items()}
        hold = {"hold_auto_eligibility": True}
        age_policy = group_policy("AND")
        cases = [
            ({"age": None, "region": None, "income": None}, age_policy),
            ({"age": 25, "region": None, "income": None}, group_policy("UNKNOWN")),
            ({"age": 25, "region": None, "income": None},
             {**age_policy, "graph": {"policy": {}, "eligibility": {"condition_tree": [
                 {"group_id": "G_BAD", "logic": "AND", "conditions": None, "groups": []}]}}}),
            ({"age": 25, "region": None, "income": None}, {**age_policy, "data_quality": {**hold, "affected_attributes": ["income"]}}),
            ({"age": 25, "region": None, "income": None}, {**age_policy, "data_quality": {**hold, "affected_attributes": ["age"]}}),
        ]
        seen = set()
        for profile, item in cases:
            for row in checker.check_eligibility(profile, item)["conditions"]:
                code = row.get("reason_code")
                if code is None:
                    continue
                seen.add(code)
                with self.subTest(code=code):
                    self.assertIn(by_code[code], row["reason"])
        self.assertEqual(seen, set(checker.REASON_CODES))

    def test_hold_notice_matches_pipeline(self):
        # v1.13: 화면은 보류 안내를 문장 대신 notice.code로 알아본다.
        frontend = ts_string(ts_source("src/lib/answerView.ts"), r"HOLD_NOTICE_CODE = '([^']+)'")
        self.assertIn(f'_warn_notice("{frontend}", HOLD_NOTICE_TEXT)', Path(pipeline.__file__).read_text(encoding="utf-8"))

    def test_fixture_group_rows_use_current_checker_wording(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        allowed = set(checker._GROUP_REASONS.values())
        statuses = {"eligible", "ineligible", "needs_check"}
        for key, check in fixture.items():
            for condition in check["conditions"]:
                with self.subTest(policy=key, reason=condition["reason"][:40]):
                    self.assertIn(condition["status"], statuses)
                    if condition["reason"].endswith("(종합 결과)."):
                        self.assertIn(condition["reason"], allowed)


class TestSharedEligibilityFields(unittest.TestCase):
    def test_pipeline_and_checker_use_shared_fields(self):
        self.assertIs(pipeline.SCOPED_CONDITION_FIELDS, fields.SCOPED_ELIGIBILITY_FIELDS)
        quality = {"hold_auto_eligibility": True, "affected_attributes": sorted(fields.SCOPED_ELIGIBILITY_FIELDS)}
        self.assertEqual(checker._affected_fields(quality, {}, False), set(fields.SCOPED_ELIGIBILITY_FIELDS))
        unknown = {"hold_auto_eligibility": True, "affected_attributes": ["not_a_field"]}
        self.assertEqual(checker._affected_fields(unknown, {}, False), {fields.ALL_ELIGIBILITY_FIELDS})

    def test_search_quality_codes_only_use_shared_fields(self):
        from database import hybrid_search as hs

        used = {field for meta in hs.QUALITY_CODE_META.values() for field in meta.get("affects", [])}
        self.assertLessEqual(used, fields.SCOPED_ELIGIBILITY_FIELDS | {fields.ALL_ELIGIBILITY_FIELDS})


class TestDatasetVersionPaths(unittest.TestCase):
    def test_frontend_and_backend_point_to_same_release(self):
        from database import handoff_data as hd

        folder = f"v{hd.RELEASE_V140_VERSION}"
        self.assertEqual(hd.DEFAULT_HANDOFF_DIR.name, folder)
        load_graph = ts_source("src/graph/loadGraph.ts")
        dataset = ts_source("src/config/dataset.ts")
        vite = (FRONTEND / "vite.config.ts").read_text(encoding="utf-8")
        # 프론트 데이터 버전은 config/dataset.ts의 DATASET_VERSION 하나다(#170).
        version = re.search(r"""DATASET_VERSION\s*=\s*['"](v[^'"]+)['"]""", dataset)
        self.assertIsNotNone(version, "config/dataset.ts에서 DATASET_VERSION을 찾지 못했습니다")
        # Vite import.meta.glob은 상수를 못 써서 loadGraph.ts에 경로 문자열 2곳이 남는다. 주석이 아닌 코드 문자열만 본다.
        glob_folders = re.findall(r"""['"][^'"]*data/releases/(v[^/'"]+)[^'"]*['"]""", load_graph)
        self.assertGreaterEqual(len(glob_folders), 2)          # loadGraph glob 2곳
        # vite fs.allow는 같은 상수(DATASET_DIR)를 가져다 쓴다.
        self.assertRegex(vite, r"""import\s*\{[^}]*\bDATASET_DIR\b[^}]*\}\s*from\s*['"]\./src/config/dataset['"]""")
        self.assertIn("${DATASET_DIR}", vite)
        self.assertEqual(set(glob_folders) | {version.group(1)}, {folder})


class TestBackendSharedLiterals(unittest.TestCase):
    """여러 파일에 반복되던 리터럴을 상수 하나로 모은 뒤에도 값·연결이 그대로인지 확인한다 (값 그대로)."""

    def test_dataset_versions_come_from_handoff_data(self):
        from database import data_quality_flags as dqf
        from database import full_index as fi
        from database import handoff_data as hd

        self.assertEqual(hd.LEGACY_DATASET_VERSION, "1.3.2")
        self.assertEqual(hd.DEFAULT_HANDOFF_DIR, PROJECT_ROOT / "data" / "releases" / "v1.4.0-candidate")
        self.assertIs(fi.DEFAULT_DATASET_VERSION, hd.LEGACY_DATASET_VERSION)
        self.assertIs(dqf.LEGACY_DATASET_VERSION, hd.LEGACY_DATASET_VERSION)
        self.assertEqual(hd.REVIEWED_NOISE_DATASET_VERSIONS, frozenset({"1.3.2", "1.4.0-candidate"}))

    def test_embedding_model_and_legacy_collection_are_shared(self):
        from database import embedding as em
        from database import embedding_resume as er
        from database import full_index as fi
        from database import hybrid_search as hs

        self.assertEqual(em.DEFAULT_EMBEDDING_MODEL, "qwen3-embedding:0.6b")
        self.assertIs(fi.EMBEDDING_MODEL, em.DEFAULT_EMBEDDING_MODEL)
        self.assertEqual(er.BASELINE_MODEL, "qwen3-embedding:0.6b")   # Issue #41 고정값 (의도적으로 따로 둔다)
        self.assertEqual(fi.LEGACY_EXPERIMENT_COLLECTION, "exp_b2_qwen3emb06b_v1")
        self.assertEqual(fi.PROTECTED_COLLECTIONS, ("exp_b2_qwen3emb06b_v1",))
        self.assertIs(hs.LEGACY_EXPERIMENT_COLLECTION, fi.LEGACY_EXPERIMENT_COLLECTION)
        self.assertEqual(hs.VECTOR_SIZE_CACHE_SECONDS, 30)


if __name__ == "__main__":
    unittest.main(verbosity=2)
