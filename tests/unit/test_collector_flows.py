"""수집기 전체 흐름(페이지 반복 → 원본 저장 → 정제 JSONL → 실행 기록)을 가짜 응답으로 확인한다.

실제 공공 API·인증키·data/ 폴더를 쓰지 않는다. 출력 경로는 임시 폴더로 바꾼다 (sample_only).
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from urllib.parse import quote_plus

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import requests  # noqa: E402

from collectors.api import gov24_collector as gov24, youthcenter_collector as youth  # noqa: E402

FAKE_KEY = "FAKE+FLOW/KEY_sample_only=="


def ok(payload):
    return SimpleNamespace(status_code=200, text=json.dumps(payload, ensure_ascii=False), json=lambda: payload)


def youth_item(number: int) -> dict:
    return {"plcyNo": f"2026000000{number:010d}", "plcyNm": f"가상 청년 정책 {number} (sample_only)",
            "sprtTrgtMinAge": "19", "sprtTrgtMaxAge": "34", "sprtTrgtAgeLmtYn": "Y", "zipCd": "11110"}


def youth_page(items: list, total: int) -> dict:
    """실제 온통청년 목록 응답 모양(resultCode·pagging.totCount 포함)."""
    return {"resultCode": 200, "resultMessage": "sample_only",
            "result": {"pagging": {"totCount": total}, "youthPolicyList": items}}


class CollectorFlowBase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="collector_flow_"))
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True))
        self.raw_root = self.tmp / "data" / "raw"
        common = sys.modules["_common"]              # 수집기는 _common을 최상위 모듈로 import한다
        for target, name, value in ((common, "RAW_ROOT", self.raw_root),):
            patcher = mock.patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.sleeps = []
        for patcher in (mock.patch("time.sleep", self.sleeps.append),
                        mock.patch.dict("os.environ", {"YOUTH_POLICY_API_KEY": FAKE_KEY,
                                                       "DATA_GO_KR_API_KEY": FAKE_KEY})):
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_log(self, source: str) -> str:
        return (self.raw_root / source / "run_log.jsonl").read_text(encoding="utf-8")

    def assert_no_key(self, text: str):
        self.assertNotIn(FAKE_KEY, text)
        self.assertNotIn(quote_plus(FAKE_KEY), text)


class TestYouthcenterFlow(CollectorFlowBase):
    def patch_paths(self):
        processed = self.tmp / "data" / "processed"
        for name, value in (("BASE_DIR", self.tmp), ("OUT_RAW", self.raw_root / "youthcenter"),
                            ("PROCESSED_ROOT", processed),
                            ("OUT_PROCESSED_JSONL", processed / "youthcenter_policies.jsonl")):
            patcher = mock.patch.object(youth, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        return processed / "youthcenter_policies.jsonl"

    def test_pages_are_collected_and_written(self):
        out = self.patch_paths()
        pages = {1: [youth_item(1), youth_item(2)], 2: [youth_item(3)]}
        calls = []

        def fake_get(url, params, **kwargs):
            calls.append(params["pageNum"])
            return ok(youth_page(pages[params["pageNum"]], 3))

        with mock.patch("requests.get", fake_get):
            summary = youth.run_collection(page_size=2, use_cache=False)
        self.assertEqual(calls, [1, 2])                            # 페이지마다 한 번씩만 요청
        self.assertEqual(summary["total_records_collected"], 3)
        rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["plcyNo"] for row in rows], [item["plcyNo"] for item in pages[1] + pages[2]])
        self.assertTrue((self.raw_root / "youthcenter" / "api" / "page_0002.json").is_file())
        self.assert_no_key(self.run_log("youthcenter"))

    def test_network_failure_is_recorded_without_key(self):
        self.patch_paths()

        def fake_get(url, params, **kwargs):
            if params["pageNum"] == 1:
                return ok(youth_page([youth_item(1), youth_item(2)], 4))
            query = "&".join(f"{k}={quote_plus(str(v))}" for k, v in params.items())
            raise requests.ConnectionError(f"Max retries exceeded with url: /go/ythip/getPlcy?{query}")

        with mock.patch("requests.get", fake_get):
            summary = youth.run_collection(page_size=2, use_cache=False)
        self.assertEqual(summary["total_records_collected"], 2)
        self.assertEqual(len(summary["errors"]), 1)
        self.assert_no_key(json.dumps(summary, ensure_ascii=False))
        self.assert_no_key(self.run_log("youthcenter"))
        self.assertEqual(sum(1 for s in self.sleeps if s in (0.5, 1.0)), 2)   # 재시도 대기 0.5초 → 1초
        # 중간 실패한 수집은 기존 정제 파일을 덮어쓰지 않고 .partial.jsonl에 쓴다.
        out = Path(youth.OUT_PROCESSED_JSONL)
        self.assertFalse(out.exists())
        self.assertTrue(out.with_name(out.stem + ".partial" + out.suffix).is_file())
        self.assertTrue(summary["refined_jsonl_partial"])


    def test_broken_code_definitions_are_recorded_in_summary(self):
        self.patch_paths()
        broken = self.tmp / "data" / "metadata" / "youthcenter_code_definitions.json"
        broken.parent.mkdir(parents=True)
        broken.write_text("{not json", encoding="utf-8")
        with mock.patch.object(youth, "OUT_CODE_JSON", broken), \
                mock.patch("requests.get", lambda url, params, **kw: ok(youth_page([youth_item(1)], 1))):
            summary = youth.run_collection(page_size=2, use_cache=False)
        self.assertEqual(len(summary["errors"]), 1)
        self.assertIn("코드정의서", summary["errors"][0])
        # 오류가 있으므로 정제 결과는 .partial.jsonl로 간다(기존 정제 파일 보호).
        self.assertTrue(summary["refined_jsonl_partial"])

    # --- #197: 목록이 중간에 끊긴 수집은 errors에 남아 기존 정제 파일을 덮어쓰지 않는다 ---
    BASELINE = b'{"plcyNo": "baseline sample_only"}\n'

    def write_baseline(self, out: Path) -> None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(self.BASELINE)

    def assert_baseline_kept(self, out: Path, summary: dict) -> None:
        self.assertEqual(out.read_bytes(), self.BASELINE)
        self.assertTrue(summary["refined_jsonl_partial"])
        self.assertTrue(out.with_name(out.stem + ".partial" + out.suffix).is_file())

    def test_error_response_is_recorded_and_not_cached(self):
        out = self.patch_paths()
        self.write_baseline(out)

        def fake_get(url, params, **kwargs):
            if params["pageNum"] == 1:
                return ok(youth_page([youth_item(1), youth_item(2)], 5))
            return ok({"resultCode": 500, "resultMessage": "서버 오류 sample_only", "result": {}})

        with mock.patch("requests.get", fake_get):
            summary = youth.run_collection(page_size=2, use_cache=False)
        self.assertEqual(len(summary["errors"]), 1)
        self.assertIn("resultCode=500", summary["errors"][0])
        self.assert_baseline_kept(out, summary)
        api_dir = self.raw_root / "youthcenter" / "api"
        self.assertTrue((api_dir / "page_0001.json").is_file())
        self.assertFalse((api_dir / "page_0002.json").exists())   # 오류 응답은 캐시하지 않는다

    def test_short_page_before_total_count_is_recorded(self):
        out = self.patch_paths()
        self.write_baseline(out)
        pages = {1: [youth_item(1), youth_item(2)], 2: [youth_item(3)]}
        with mock.patch("requests.get", lambda url, params, **kw: ok(youth_page(pages[params["pageNum"]], 5))):
            summary = youth.run_collection(page_size=2, use_cache=False)
        self.assertEqual(summary["errors"], ["List ended early: collected 3 of totCount 5"])
        self.assertEqual(summary["expected_total_count"], 5)
        self.assert_baseline_kept(out, summary)

    def test_empty_list_is_recorded(self):
        out = self.patch_paths()
        self.write_baseline(out)
        with mock.patch("requests.get", lambda url, params, **kw: ok(youth_page([], 0))):
            summary = youth.run_collection(page_size=2, use_cache=False)
        self.assertEqual(summary["errors"], ["List is empty: collected 0 records"])
        self.assert_baseline_kept(out, summary)

    def test_cached_error_response_is_fetched_again(self):
        out = self.patch_paths()
        api_dir = self.raw_root / "youthcenter" / "api"
        api_dir.mkdir(parents=True)
        (api_dir / "page_0001.json").write_text(json.dumps({"resultCode": 500, "result": {}}), encoding="utf-8")
        calls = []

        def fake_get(url, params, **kwargs):
            calls.append(params["pageNum"])
            return ok(youth_page([youth_item(1)], 1))

        with mock.patch("requests.get", fake_get):
            summary = youth.run_collection(page_size=2, use_cache=True)
        self.assertEqual(calls, [1])
        self.assertEqual(summary["errors"], [])
        self.assertFalse(summary["refined_jsonl_partial"])
        self.assertEqual(len(out.read_text(encoding="utf-8").splitlines()), 1)
        self.assertEqual(json.loads((api_dir / "page_0001.json").read_text(encoding="utf-8"))["resultCode"], 200)

    def test_max_pages_stop_is_not_an_error(self):
        # --max-pages로 일부만 받는 경우를 partial로 볼지는 팀 판단 대기(#197 "이번에 고치지 않는 것")라 동작을 바꾸지 않는다.
        self.patch_paths()
        with mock.patch("requests.get", lambda url, params, **kw: ok(youth_page([youth_item(1), youth_item(2)], 10))):
            summary = youth.run_collection(page_size=2, max_pages=1, use_cache=False)
        self.assertEqual(summary["errors"], [])


def gov24_service(number: int) -> dict:
    return {"서비스ID": f"SVC_SAMPLE_{number}", "서비스명": f"가상 서비스 {number} (sample_only)"}


class TestGov24Flow(CollectorFlowBase):
    BASELINE = b'{"service_id": "baseline sample_only"}\n'

    def patch_paths(self) -> Path:
        processed = self.tmp / "data" / "processed"
        out = processed / "gov24_public_services.jsonl"
        for name, value in (("OUT_RAW", self.raw_root / "gov24"), ("PROCESSED_ROOT", processed),
                            ("OUT_PROCESSED_JSONL", out)):
            patcher = mock.patch.object(gov24, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(gov24, "write_mapping_table_markdown", return_value=self.tmp / "mapping.md")
        patcher.start()
        self.addCleanup(patcher.stop)
        return out

    def run_with_baseline(self, fake_get, **kwargs) -> tuple[Path, dict]:
        out = self.patch_paths()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(self.BASELINE)
        with mock.patch("requests.get", fake_get):
            summary = gov24.run_collection(**{"per_page": 2, "use_cache": False, **kwargs})
        return out, summary

    def assert_baseline_kept(self, out: Path, summary: dict) -> None:
        self.assertEqual(out.read_bytes(), self.BASELINE)
        self.assertTrue(summary["refined_jsonl_partial"])

    # --- #204: 목록이 중간에 끊기거나 엔드포인트 사이에 빠진 서비스가 있으면 기존 정제 파일을 덮어쓰지 않는다 ---
    def test_empty_middle_page_before_match_count_is_recorded(self):
        def fake_get(url, params, **kwargs):
            data = [gov24_service(1), gov24_service(2)] if params["page"] == 1 else []
            return ok({"data": data, "matchCount": 4})

        out, summary = self.run_with_baseline(fake_get)
        self.assertEqual(len(summary["errors"]), 3)                      # 세 엔드포인트 모두 2/4건에서 끝남
        self.assertIn("ended early: collected 2 of matchCount 4", summary["errors"][0])
        self.assert_baseline_kept(out, summary)

    def test_error_body_without_data_is_recorded_and_not_cached(self):
        def fake_get(url, params, **kwargs):
            if url.endswith("supportConditions"):
                return ok({"code": -4, "msg": "등록되지 않은 인증키 sample_only"})
            return ok({"data": [gov24_service(1)], "matchCount": 1})

        out, summary = self.run_with_baseline(fake_get)
        self.assertTrue(any("supportConditions page 1 error response" in e for e in summary["errors"]))
        self.assertFalse((self.raw_root / "gov24" / "supportConditions" / "page_0001.json").exists())
        self.assert_baseline_kept(out, summary)

    def test_service_missing_from_one_endpoint_is_recorded(self):
        def fake_get(url, params, **kwargs):
            services = [gov24_service(1)] if url.endswith("supportConditions") else [gov24_service(1), gov24_service(2)]
            return ok({"data": services, "matchCount": len(services)})

        out, summary = self.run_with_baseline(fake_get)
        self.assertEqual(summary["merge_summary"]["missing_conditions_count"], 1)
        self.assertEqual(summary["errors"], ["1 services are missing from at least one endpoint (e.g. SVC_SAMPLE_2)"])
        self.assert_baseline_kept(out, summary)

    def test_cached_error_body_is_fetched_again(self):
        out = self.patch_paths()
        for endpoint in ("serviceList", "serviceDetail", "supportConditions"):
            folder = self.raw_root / "gov24" / endpoint
            folder.mkdir(parents=True)
            (folder / "page_0001.json").write_text(json.dumps({"code": -4, "msg": "sample_only"}), encoding="utf-8")
        calls = []

        def fake_get(url, params, **kwargs):
            calls.append(url.rsplit("/", 1)[-1])
            return ok({"data": [gov24_service(1)], "matchCount": 1})

        with mock.patch("requests.get", fake_get):
            summary = gov24.run_collection(per_page=2, use_cache=True)
        self.assertEqual(sorted(calls), ["serviceDetail", "serviceList", "supportConditions"])
        self.assertEqual(summary["errors"], [])
        self.assertEqual(len(out.read_text(encoding="utf-8").splitlines()), 1)

    def test_max_pages_stop_is_not_an_error(self):
        # --max-pages로 일부만 받는 경우를 partial로 볼지는 팀 판단 대기(#204 "이번에 고치지 않는 것")라 그대로 둔다.
        _, summary = self.run_with_baseline(
            lambda url, params, **kw: ok({"data": [gov24_service(1), gov24_service(2)], "matchCount": 10}), max_pages=1)
        self.assertEqual(summary["errors"], [])

    def test_max_pages_with_different_services_per_endpoint_is_not_an_error(self):
        # 일부만 받으면 엔드포인트마다 받은 서비스가 다를 수 있다. 그때는 결합 누락 검사를 하지 않는다.
        def fake_get(url, params, **kwargs):
            number = 1 if url.endswith("serviceList") else 2
            return ok({"data": [gov24_service(number), gov24_service(number + 10)], "matchCount": 10})

        _, summary = self.run_with_baseline(fake_get, max_pages=1)
        self.assertEqual(summary["errors"], [])

    def test_three_endpoints_are_merged(self):
        out = self.patch_paths()
        services = [gov24_service(n) for n in (1, 2)]
        calls = []

        def fake_get(url, params, **kwargs):
            calls.append(url.rsplit("/", 1)[-1])
            return ok({"data": services, "matchCount": len(services)})

        with mock.patch("requests.get", fake_get):
            summary = gov24.run_collection(per_page=10, use_cache=False)
        self.assertEqual(sorted(calls), ["serviceDetail", "serviceList", "supportConditions"])   # 엔드포인트당 1회
        self.assertEqual(summary["merge_summary"]["combined_success_count"], 2)
        self.assertEqual(len(out.read_text(encoding="utf-8").splitlines()), 2)
        self.assert_no_key(self.run_log("gov24"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
