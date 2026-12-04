"""
전체 색인(database/full_index.py) 단위 테스트 — Qdrant 메모리 모드 + 가짜 임베딩, 서버·Ollama·LLM 없이 실행

실행 방법 (프로젝트 루트에서):
    .venv\\Scripts\\python.exe -m unittest tests/unit/test_full_index.py -v

검사 내용
- 구성 3종의 청크 수(1,081 / 1,117 / 1,141), point id = uuid5(chunk_id), 문서 246·정책 237 포함, C1 저장 응답 재현
- dry-run은 컬렉션을 만들지 않는다 / confirm_write 없이 쓰지 않는다 / 보호 컬렉션·알 수 없는 구성 거부
- 이어 하기(partial → complete), 재실행 시 추가 쓰기 0, 충돌(차원·예상 밖 point·payload 불일치) 시 쓰지 않고 중단
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database import full_index as fi  # noqa: E402
from database import handoff_data as hd  # noqa: E402
from database.qdrant import store  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/unit 공용 가드(legacy_dataset_gate) import용
from legacy_dataset_gate import legacy_dataset_only  # noqa: E402  (v1.3.2 실데이터 테스트는 data/handoff에서만)

SMALL_DOCUMENTS = ("DOC_NHUF_003", "DOC_YC_003", "DOC_GOV_048")


def setUpModule():
    # Qdrant 메모리 모드의 "payload index는 효과 없음" 경고만 숨긴다 (서버에서는 인덱스가 만들어진다)
    import logging
    logging.getLogger().setLevel(logging.ERROR)


def fake_embedder(texts):
    """가짜 임베딩 (sample_only): 글자 수로 만든 결정적 1024차원 벡터."""
    return [[((len(text) + index) % 7 + 1) / 10.0 for index in range(fi.EMBEDDING_DIM)] for text in texts]


@legacy_dataset_only
class TestConfigs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = hd.load_documents()
        cls.metadata = hd.load_policy_metadata()
        cls.plans = {name: fi.plan_full_index(name, documents=cls.documents, policy_metadata=cls.metadata)
                     for name in fi.available_configs()}

    def test_expected_counts_and_ids(self):
        for name, plan in self.plans.items():
            with self.subTest(config=name):
                self.assertTrue(plan["ready"], plan)
                self.assertEqual(plan["chunks"], fi.FULL_INDEX_CONFIGS[name]["expected_chunks"])
                self.assertTrue(plan["unique_point_ids"])
                self.assertTrue(plan["point_id_is_uuid5_chunk_id"])
                self.assertEqual(plan["restore_mismatch"], 0)
                self.assertEqual((plan["documents"], plan["policies"]), (246, 237))
                expected_model = ("qwen3-embedding:4b", 2560) if name == "A_B2_4B" else ("qwen3-embedding:0.6b", 1024)
                self.assertEqual((plan["model"], plan["dim"]), expected_model)
                self.assertEqual((plan["distance"], plan["embedding_input_rule"]), ("Cosine", "policy_section_body_v2"))
                self.assertIsNone(plan["query_template"])
                self.assertIsNone(plan["collection_state"])          # client 없이 계획만

    def test_c1_reproduced_from_saved_responses(self):
        plan = self.plans["C_B3C1"]
        self.assertEqual(plan["versions"], {"B3": 1010, "C1": 131})
        self.assertEqual({k: v["accepted"] for k, v in plan["c1"].items()},
                         {"DOC_LH_001": 57, "DOC_NHUF_003": 23, "DOC_NHUF_005": 21})

    def test_collection_names_are_distinct_experiment_names(self):
        names = [config["collection"] for config in fi.FULL_INDEX_CONFIGS.values()]
        self.assertEqual(len(names), len(set(names)))
        for name in names:
            store.assert_experiment_collection(name)
            self.assertNotIn(name, fi.PROTECTED_COLLECTIONS)
        # A_B2와 A_B2_4B는 같은 B2 청크(모델만 다름) → 지문이 같아야 하고, 나머지 구성끼리는 다르다
        self.assertEqual(self.plans["A_B2"]["chunk_fingerprint"], self.plans["A_B2_4B"]["chunk_fingerprint"])
        self.assertEqual(len({plan["chunk_fingerprint"] for plan in self.plans.values()}), 3)

    def test_existing_configs_keep_default_model(self):
        for name in ("A_B2", "B_B3", "C_B3C1"):
            self.assertEqual(fi.config_model(fi.get_config(name)), ("qwen3-embedding:0.6b", 1024))
            self.assertEqual(fi.make_run_info(name)["embedding_dim"], 1024)
        self.assertEqual(fi.make_run_info("A_B2_4B")["embedding_model"], "qwen3-embedding:4b")

    def test_unknown_and_protected_configs_are_rejected(self):
        with self.assertRaises(fi.FullIndexError):
            fi.get_config("D_UNKNOWN")
        protected = {"collection": fi.PROTECTED_COLLECTIONS[0], "strategy": "B2", "expected_chunks": 107}
        with mock.patch.dict(fi.FULL_INDEX_CONFIGS, {"X_PROTECTED": protected}):
            with self.assertRaises(fi.FullIndexError):
                fi.get_config("X_PROTECTED")


@legacy_dataset_only
class TestWriteSafety(unittest.TestCase):
    def setUp(self):
        self.client = store.get_client(location=":memory:")
        all_documents = {d["document_id"]: d for d in hd.load_documents()}
        self.documents = [all_documents[document_id] for document_id in SMALL_DOCUMENTS]
        self.metadata = hd.load_policy_metadata()
        self.chunks, _ = fi.build_config_chunks("B_B3", self.documents)
        self.collection = fi.FULL_INDEX_CONFIGS["B_B3"]["collection"]
        self.hashes = {d["document_id"]: d["content_hash"] for d in self.documents}

    def _execute(self, chunks=None, **kwargs):
        return fi.execute_full_index("B_B3", client=self.client, embedder=fake_embedder, documents=self.documents,
                                     policy_metadata=self.metadata, chunks=chunks or self.chunks, **kwargs)

    def test_dry_run_does_not_create_collection(self):
        state = fi.inspect_collection(self.client, self.collection, self.chunks, self.hashes)
        self.assertEqual(state["state"], "absent")
        self.assertFalse(self.client.collection_exists(self.collection))

    def test_write_requires_confirmation(self):
        with self.assertRaises(fi.FullIndexError):
            self._execute()
        self.assertFalse(self.client.collection_exists(self.collection))

    def test_full_write_verify_and_idempotent_rerun(self):
        result = self._execute(confirm_write=True, run_id="RUN_SAMPLE")
        self.assertEqual(result["state_before"]["state"], "absent")
        self.assertEqual(result["written"], len(self.chunks))
        self.assertTrue(result["verification"]["passed"], result["verification"])
        again = self._execute(confirm_write=True, run_id="RUN_SAMPLE_2")
        self.assertEqual(again["state_before"]["state"], "complete")
        self.assertEqual(again["written"], 0)
        self.assertEqual(store.count_points(self.client, self.collection), len(self.chunks))

    def test_verify_full_index_checks_the_injected_collection(self):
        """collection 인자(#111 P1-3): 기본은 구성의 정식 이름, 주입하면 그 컬렉션만 같은 기준으로 검증한다."""
        self._execute(confirm_write=True)
        default = fi.verify_full_index("B_B3", client=self.client, chunks=self.chunks, documents=self.documents)
        explicit = fi.verify_full_index("B_B3", client=self.client, chunks=self.chunks, documents=self.documents,
                                        collection=self.collection)
        self.assertTrue(default["passed"] and explicit["passed"], (default, explicit))
        with self.assertRaisesRegex(ValueError, "not found"):     # 주입한 이름만 본다 (정식 이름으로 돌아가지 않음)
            fi.verify_full_index("B_B3", client=self.client, chunks=self.chunks, documents=self.documents,
                                 collection="exp_sample_only_absent__tmp_" + "0" * 32)
        partial = "exp_sample_only_partial__tmp_" + "1" * 32       # 일부만 적재한 다른 컬렉션 → 같은 기준으로 불합격
        with mock.patch.dict(fi.FULL_INDEX_CONFIGS, {"B_B3": {**fi.FULL_INDEX_CONFIGS["B_B3"], "collection": partial}}):
            fi.execute_full_index("B_B3", client=self.client, embedder=fake_embedder, documents=self.documents,
                                  policy_metadata=self.metadata, chunks=self.chunks[:1], confirm_write=True)
        result = fi.verify_full_index("B_B3", client=self.client, chunks=self.chunks, documents=self.documents,
                                      collection=partial)
        self.assertFalse(result["passed"])
        self.assertEqual(result["count"], 1)

    def test_resume_writes_only_missing_points(self):
        half = self.chunks[: len(self.chunks) // 2]
        self._execute(chunks=half, confirm_write=True)               # 중단된 상황 재현: 절반만 적재
        state = fi.inspect_collection(self.client, self.collection, self.chunks, self.hashes)
        self.assertEqual(state["state"], "partial")
        result = self._execute(confirm_write=True)
        self.assertEqual(result["written"], len(self.chunks) - len(half))
        self.assertTrue(result["verification"]["passed"])

    def test_conflicts_stop_without_writing(self):
        # 1) 차원이 다른 같은 이름 컬렉션
        store.ensure_collection(self.client, self.collection, 8)
        with self.assertRaises(fi.FullIndexError):
            self._execute(confirm_write=True)
        self.assertEqual(store.count_points(self.client, self.collection), 0)

    def test_unexpected_point_and_payload_mismatch_are_conflicts(self):
        self._execute(confirm_write=True)
        other_chunks, _ = fi.build_config_chunks("A_B2", self.documents)         # 다른 구성(B2) 청크
        state = fi.inspect_collection(self.client, self.collection, other_chunks, self.hashes)
        self.assertEqual(state["state"], "conflict")                            # 예상 밖 point(B3)가 있음
        changed = [dict(chunk) for chunk in self.chunks]
        changed[0]["char_end"] -= 1
        changed[0]["text"] = changed[0]["text"][:-1]
        state = fi.inspect_collection(self.client, self.collection, changed, self.hashes)
        self.assertEqual(state["state"], "conflict")
        self.assertIn("payload 불일치", " ".join(state["reasons"]))
        count = store.count_points(self.client, self.collection)
        with self.assertRaises(fi.FullIndexError):
            self._execute(chunks=changed, confirm_write=True)
        self.assertEqual(store.count_points(self.client, self.collection), count)


@legacy_dataset_only
class Test4BConfigSafety(unittest.TestCase):
    """4B 구성(2560차원): 차원·모델이 다른 데이터와 섞이지 않는지 (메모리 Qdrant, 가짜 2560차원 벡터)"""

    def setUp(self):
        self.client = store.get_client(location=":memory:")
        documents = {d["document_id"]: d for d in hd.load_documents()}
        self.documents = [documents[document_id] for document_id in SMALL_DOCUMENTS]
        self.metadata = hd.load_policy_metadata()
        self.chunks, _ = fi.build_config_chunks("A_B2_4B", self.documents)
        self.collection = fi.FULL_INDEX_CONFIGS["A_B2_4B"]["collection"]
        self.hashes = {d["document_id"]: d["content_hash"] for d in self.documents}

    def _embedder(self, dim):
        return lambda texts: [[0.1] * dim for _ in texts]

    def test_write_with_2560_dim_and_verify(self):
        result = fi.execute_full_index("A_B2_4B", client=self.client, embedder=self._embedder(2560),
                                       documents=self.documents, policy_metadata=self.metadata,
                                       chunks=self.chunks, confirm_write=True)
        self.assertTrue(result["verification"]["passed"], result["verification"])
        self.assertEqual(self.client.get_collection(self.collection).config.params.vectors.size, 2560)
        self.assertEqual(result["run_info"]["embedding_model"], "qwen3-embedding:4b")

    def test_wrong_dimension_embedder_is_rejected(self):
        with self.assertRaises(ValueError):                                  # build_points가 차원 불일치를 막는다
            fi.execute_full_index("A_B2_4B", client=self.client, embedder=self._embedder(1024),
                                  documents=self.documents, policy_metadata=self.metadata,
                                  chunks=self.chunks, confirm_write=True)

    def test_existing_1024_collection_with_4b_name_is_conflict(self):
        store.ensure_collection(self.client, self.collection, 1024)
        state = fi.inspect_collection(self.client, self.collection, self.chunks, self.hashes, "qwen3-embedding:4b", 2560)
        self.assertEqual(state["state"], "conflict")

    def test_06b_payload_in_4b_collection_is_conflict(self):
        # 0.6B 기록(payload의 모델·차원)이 들어 있는 point는 4B 기준으로 검사하면 불일치
        fi.execute_full_index("A_B2_4B", client=self.client, embedder=self._embedder(2560),
                              documents=self.documents, policy_metadata=self.metadata,
                              chunks=self.chunks, confirm_write=True)
        state = fi.inspect_collection(self.client, self.collection, self.chunks, self.hashes)   # 기본값 = 0.6B·1024
        self.assertEqual(state["state"], "conflict")


class TestMainClosesClient(unittest.TestCase):
    """회귀: CLI가 만든 Qdrant client를 닫지 않고 끝내던 문제 (정상·예외 모두 close)."""

    def _main(self, plan_side_effect):
        client = mock.Mock()
        with mock.patch.object(fi.handoff_data, "load_documents", return_value=[]),                 mock.patch.object(fi.handoff_data, "verify_manifest_checksums", return_value=[]),                 mock.patch.object(fi.handoff_data, "load_payload_metadata", return_value={}),                 mock.patch.object(fi.store, "get_client", return_value=client),                 mock.patch.object(fi, "plan_full_index", side_effect=plan_side_effect),                 mock.patch("builtins.print"):
            self.assertEqual(fi.main(["--config", "A_B2"]), 0)
        return client

    def test_client_closed_on_success(self):
        client = self._main(lambda *a, **k: {"ready": True})
        client.close.assert_called_once()

    def test_client_closed_on_error(self):
        client = mock.Mock()
        with mock.patch.object(fi.handoff_data, "load_documents", return_value=[]),                 mock.patch.object(fi.handoff_data, "verify_manifest_checksums", return_value=[]),                 mock.patch.object(fi.handoff_data, "load_payload_metadata", return_value={}),                 mock.patch.object(fi.store, "get_client", return_value=client),                 mock.patch.object(fi, "plan_full_index", side_effect=RuntimeError("가상 실패 (sample_only)")):
            with self.assertRaises(RuntimeError):
                fi.main(["--config", "A_B2"])
        client.close.assert_called_once()

    def test_no_db_does_not_create_client(self):
        with mock.patch.object(fi.handoff_data, "load_documents", return_value=[]),                 mock.patch.object(fi.handoff_data, "verify_manifest_checksums", return_value=[]),                 mock.patch.object(fi.handoff_data, "load_payload_metadata", return_value={}),                 mock.patch.object(fi.store, "get_client", side_effect=AssertionError("접속 금지")),                 mock.patch.object(fi, "plan_full_index", return_value={"ready": True}),                 mock.patch("builtins.print"):
            self.assertEqual(fi.main(["--config", "A_B2", "--no-db"]), 0)


class TestMainExitCode(unittest.TestCase):
    """#204: --execute 뒤 검증(verification.passed)이 실패하면 종료 코드 1로 끝난다."""

    def _execute(self, passed: bool) -> int:
        client = mock.Mock()
        result = {"config": "A_B2", "verification": {"passed": passed}}
        patches = (
            mock.patch.object(fi.handoff_data, "load_documents", return_value=[]),
            mock.patch.object(fi.handoff_data, "verify_manifest_checksums", return_value=[]),
            mock.patch.object(fi.handoff_data, "load_payload_metadata", return_value={}),
            mock.patch.object(fi.store, "get_client", return_value=client),
            mock.patch.object(fi, "plan_full_index", return_value={"ready": True}),
            mock.patch.object(fi, "config_model", return_value=("sample_only", 2)),
            mock.patch.object(fi, "get_config", return_value={}),
            mock.patch.object(fi.em, "make_ollama_embedder", return_value=lambda texts: []),
            mock.patch.object(fi.em, "summarize_ollama_metrics", return_value={}),
            mock.patch.object(fi, "execute_full_index", return_value=result),
            mock.patch.object(fi, "git_state", return_value={}),
            mock.patch("builtins.print"),
        )
        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)
        return fi.main(["--config", "A_B2", "--execute", "--confirm-write"])

    def test_failed_verification_exits_with_1(self):
        self.assertEqual(self._execute(passed=False), 1)

    def test_passed_verification_exits_with_0(self):
        self.assertEqual(self._execute(passed=True), 0)


class TestRunIdUsesKst(unittest.TestCase):
    def test_default_run_id_is_kst_even_when_machine_clock_is_utc(self):
        """회귀: 타임존 없는 datetime.now()라 PC 시간대(예: UTC 서버)에 따라 index_run_id 날짜가 달라지던 문제."""
        from datetime import datetime as real_datetime, timezone

        instant = real_datetime(2026, 11, 28, 16, 30, 0, tzinfo=timezone.utc)   # KST 2026-11-29 01:30

        class UtcMachineDatetime(real_datetime):
            @classmethod
            def now(cls, tz=None):
                return instant.astimezone(tz) if tz is not None else instant.replace(tzinfo=None)
        name = fi.available_configs()[0]
        with mock.patch.object(fi, "datetime", UtcMachineDatetime):
            run_id = fi.make_run_info(name)["index_run_id"]
        self.assertEqual(run_id, f"RUN_FULL_{name}_20261129_013000")
        self.assertEqual(fi.KST.utcoffset(None).total_seconds(), 9 * 3600)


if __name__ == "__main__":
    unittest.main(verbosity=2)
