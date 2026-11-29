"""v1.18 조건 사유 코드(conditions[].reason_code). Checker가 화면이 구분하는 사유에만 코드를 붙이는지 확인한다.

DB·LLM 호출 없음. 조건 트리는 모두 가상 데이터(sample_only)다.
"""

import sys
import unittest
from pathlib import Path

from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.api.schemas import ConditionResult  # noqa: E402
from backend.eligibility import checker  # noqa: E402
from backend.eligibility.checker import check_eligibility, summarize_conditions_for_display  # noqa: E402

AGE = {"type": "AGE", "operator": "BETWEEN", "value": "19~34", "name": "가상 나이"}
HOLD_TEXT = "데이터 품질 경고로 자동 판정을 보류합니다."
PROFILE = {"age": 25, "region": None, "income": None}
NO_AGE = {"age": None, "region": None, "income": None}


def tree(logic="AND", conditions=None, groups=None):
    return {"group_id": "G_SAMPLE", "logic": logic,
            "conditions": [AGE] if conditions is None else conditions,
            "groups": [] if groups is None else groups}


def policy(*trees, quality=None):
    return {"policy_id": "POL_SAMPLE", "graph_status": "FOUND",
            "graph": {"policy": {}, "eligibility": {"condition_tree": list(trees)}},
            "data_quality": quality or {}}


def hold(*fields):
    return {"hold_auto_eligibility": True, "affected_attributes": list(fields)}


def codes(result):
    return [(row["field"], row.get("reason_code")) for row in result["conditions"]]


class CheckerReasonCodeTests(unittest.TestCase):
    def test_codes_are_the_five_contract_values(self):
        self.assertEqual(checker.REASON_CODES, {
            "missing_age", "unknown_group", "invalid_group", "quality_requirement", "quality_hold"})

    def test_missing_age(self):
        result = check_eligibility(NO_AGE, policy(tree()))
        age = result["conditions"][0]
        self.assertEqual(age["reason"], "사용자의 만 나이가 입력되지 않았습니다.")
        self.assertEqual(age["reason_code"], checker.REASON_CODE_MISSING_AGE)
        # 종합 결과 행에는 코드가 없다(키 생략 = API null).
        self.assertNotIn("reason_code", result["conditions"][-1])

    def test_compared_age_has_no_code(self):
        result = check_eligibility(PROFILE, policy(tree()))
        self.assertEqual(codes(result), [("age", None), ("eligibility", None)])

    def test_unknown_group(self):
        row = check_eligibility(PROFILE, policy(tree("UNKNOWN")))["conditions"][0]
        self.assertEqual(row["reason"], checker.UNKNOWN_GROUP_REASON)
        self.assertEqual(row["reason_code"], checker.REASON_CODE_UNKNOWN_GROUP)

    def test_unknown_group_keeps_code_when_quality_hold_is_appended(self):
        row = check_eligibility(PROFILE, policy(tree("UNKNOWN"), quality=hold("all")))["conditions"][0]
        self.assertTrue(row["reason"].startswith(checker.UNKNOWN_GROUP_REASON))
        self.assertIn(HOLD_TEXT, row["reason"])
        self.assertEqual(row["reason_code"], checker.REASON_CODE_UNKNOWN_GROUP)

    def test_invalid_group(self):
        broken = {"group_id": "G_BAD", "logic": "AND", "conditions": "잘못된 형식", "groups": []}
        row = check_eligibility(PROFILE, policy(broken))["conditions"][0]
        self.assertEqual(row["reason"], "조건 그룹의 내부 구조가 올바르지 않습니다.")
        self.assertEqual(row["reason_code"], checker.REASON_CODE_INVALID_GROUP)

    def test_quality_requirement_placeholder(self):
        result = check_eligibility(PROFILE, policy(tree(), quality=hold("income")))
        income = next(row for row in result["conditions"] if row["field"] == "income")
        self.assertTrue(income["reason"].startswith("데이터 품질 경고로 해당 자격 요건의 확인이 필요합니다."))
        self.assertEqual(income["reason_code"], checker.REASON_CODE_QUALITY_REQUIREMENT)

    def test_quality_hold_on_compared_row(self):
        age = check_eligibility(PROFILE, policy(tree(), quality=hold("age")))["conditions"][0]
        self.assertEqual(age["status"], "needs_check")
        self.assertTrue(age["reason"].endswith(HOLD_TEXT))
        self.assertEqual(age["reason_code"], checker.REASON_CODE_QUALITY_HOLD)

    def test_missing_age_with_quality_hold_becomes_quality_hold(self):
        # 사유가 더는 미입력 문장 하나가 아니므로 화면이 '나이 입력'만으로 안내하지 않게 품질 보류 코드로 바뀐다.
        age = check_eligibility(NO_AGE, policy(tree(), quality=hold("age")))["conditions"][0]
        self.assertTrue(age["reason"].startswith("사용자의 만 나이가 입력되지 않았습니다."))
        self.assertEqual(age["reason_code"], checker.REASON_CODE_QUALITY_HOLD)

    def test_other_reasons_have_no_code(self):
        no_tree = check_eligibility(PROFILE, policy())
        self.assertTrue(no_tree["conditions"][0]["reason"].startswith("확인 가능한 자격 조건 구조가 없어"))
        self.assertEqual(codes(no_tree), [("eligibility", None)])
        # 그래프가 없으면 전체 품질 보류 문구가 덧붙으므로 그 행은 품질 보류 코드다.
        missing = check_eligibility(PROFILE, {"policy_id": "POL_SAMPLE", "graph_status": "MISSING_IN_GRAPH"})
        self.assertIn(HOLD_TEXT, missing["conditions"][0]["reason"])
        self.assertEqual(codes(missing), [("eligibility", "quality_hold")])
        two_roots = check_eligibility(PROFILE, policy(tree(), tree()))
        self.assertIsNone(two_roots["conditions"][-1].get("reason_code"))
        for logic in ("AND", "OR", "NOT"):
            with self.subTest(logic=logic):
                self.assertIsNone(check_eligibility(PROFILE, policy(tree(logic)))["conditions"][-1].get("reason_code"))

    def test_every_code_is_on_a_needs_check_row_that_passes_the_api_schema(self):
        cases = [
            (NO_AGE, policy(tree())),
            (PROFILE, policy(tree("UNKNOWN"), quality=hold("all"))),
            (PROFILE, policy({"group_id": "G_BAD", "logic": "AND", "conditions": None, "groups": []})),
            (PROFILE, policy(tree(), quality=hold("income"))),
            (PROFILE, policy(tree(), quality=hold("age"))),
        ]
        seen = set()
        for profile, item in cases:
            for row in check_eligibility(profile, item)["conditions"]:
                ConditionResult.model_validate(row)
                if row.get("reason_code"):
                    self.assertEqual(row["status"], "needs_check")
                    seen.add(row["reason_code"])
        self.assertEqual(seen, checker.REASON_CODES)


class DisplaySummaryReasonCodeTests(unittest.TestCase):
    def housing(self, reason, label="가구·주거 조건", code=None):
        row = {"field": "housing", "label": label, "status": "needs_check", "reason": reason}
        if code is not None:
            row["reason_code"] = code
        return row

    def test_merged_row_keeps_common_code_only(self):
        review_label = checker._SOURCE_REVIEW_LABELS["household"]
        same = summarize_conditions_for_display([
            self.housing("가상 무주택 확인", code="quality_hold"),
            self.housing("가상 가구 원문 확인", label=review_label, code="quality_hold")])
        self.assertEqual(same[0]["reason_code"], "quality_hold")
        mixed = summarize_conditions_for_display([
            self.housing("가상 무주택 확인", code="quality_hold"),
            self.housing("가상 가구 원문 확인", label=review_label)])
        self.assertIsNone(mixed[0]["reason_code"])
        plain = summarize_conditions_for_display([
            self.housing("가상 무주택 확인"), self.housing("가상 가구 원문 확인", label=review_label)])
        self.assertNotIn("reason_code", plain[0])


class ConditionResultSchemaTests(unittest.TestCase):
    base = {"field": "age", "label": "나이", "reason": "가상 사유", "status": "needs_check"}

    def test_reason_code_is_optional_and_defaults_to_null(self):
        self.assertIsNone(ConditionResult.model_validate(self.base).reason_code)
        self.assertIsNone(ConditionResult.model_validate({**self.base, "reason_code": None}).reason_code)

    def test_known_codes_are_accepted(self):
        for code in checker.REASON_CODES:
            with self.subTest(code=code):
                self.assertEqual(ConditionResult.model_validate({**self.base, "reason_code": code}).reason_code, code)

    def test_unknown_code_or_code_on_decided_row_is_rejected(self):
        with self.assertRaises(ValidationError):
            ConditionResult.model_validate({**self.base, "reason_code": "made_up"})
        for status in ("eligible", "ineligible"):
            with self.subTest(status=status), self.assertRaises(ValidationError):
                ConditionResult.model_validate({**self.base, "status": status, "reason_code": "missing_age"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
