"""복지로 수집기: 요청 한도 초과(429 재시도 소진·게이트웨이 22번)면 남은 상세 요청을 멈춘다.

실제 공공 API에 접속하지 않는다. requests.get을 가짜 응답으로 바꾸고, 원본·정제·실행 기록은 임시 폴더에만 쓴다 (sample_only).
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from collectors.api import bokjiro_collector  # noqa: E402

FAKE_KEY = "FAKE_KEY_sample_only"
SERV_IDS = ["WLF0000000001", "WLF0000000002", "WLF0000000003", "WLF0000000004"]

LIST_XML = (
    "<wantedList><resultCode>0</resultCode><totalCount>4</totalCount>"
    + "".join(f"<servList><servId>{sid}</servId><servNm>sample_only {sid}</servNm></servList>" for sid in SERV_IDS)
    + "</wantedList>"
)
QUOTA_22_XML = ("<OpenAPI_ServiceResponse><cmmMsgHeader><returnReasonCode>22</returnReasonCode>"
                "<returnAuthMsg>LIMITED_NUMBER_OF_SERVICE_REQUESTS_EXCEEDS_ERROR</returnAuthMsg>"
                "</cmmMsgHeader></OpenAPI_ServiceResponse>")


def detail_ok(serv_id: str) -> str:
    return (f"<wantedDtl><resultCode>0</resultCode><servId>{serv_id}</servId>"
            f"<servNm>sample_only {serv_id}</servNm></wantedDtl>")


def xml_response(status: int, body: str):
    return SimpleNamespace(status_code=status, text=body, content=body.encode("utf-8"), json=lambda: {})


class TestBokjiroQuotaStop(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="bokjiro_quota_"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        processed = self.dir / "processed"
        self.run_logs = []
        patches = [
            mock.patch.object(bokjiro_collector, "load_env_value", lambda *names: FAKE_KEY),
            mock.patch.object(bokjiro_collector, "OUT_RAW", self.dir / "raw" / "bokjiro"),
            mock.patch.object(bokjiro_collector, "PROCESSED_ROOT", processed),
            mock.patch.object(bokjiro_collector, "OUT_PROCESSED_JSONL", processed / "bokjiro_welfare_services.jsonl"),
            mock.patch.object(bokjiro_collector, "write_run_log", lambda source, summary: self.run_logs.append(summary)),
            mock.patch("time.sleep"),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def run_with(self, detail_answer):
        """detail_answer(serv_id)가 돌려준 응답을 상세 요청에 쓴다. 보낸 상세 요청의 servId 목록을 돌려준다."""
        detail_calls = []

        def fake_get(_url, params=None, **_kwargs):
            if params["callTp"] == "L":
                return xml_response(200, LIST_XML)
            detail_calls.append(params["servId"])
            return detail_answer(params["servId"])

        with mock.patch("requests.get", fake_get):
            summary = bokjiro_collector.run_collection(page_rows=100, fetch_details=True, use_cache=False)
        return detail_calls, summary

    def assert_stopped_at_second(self, detail_calls, summary, expected_status, expected_code):
        # 두 번째 항목에서 한도 초과 → 세 번째·네 번째는 요청하지 않는다.
        self.assertEqual(sorted(set(detail_calls)), SERV_IDS[:2])
        self.assertEqual(summary["quota_status"], expected_status)
        self.assertEqual(summary["quota_stopped_at"], {
            "stage": "detail", "code": expected_code, "serv_id": SERV_IDS[1],
            "index": 2, "total": 4, "remaining": 2,
        })
        self.assertEqual(summary["detail_xml_collected"], 1)
        self.assertEqual(summary["detail_failed"], 1)
        # 이미 받은 결과는 오류가 있으므로 기존 규칙대로 .partial.jsonl로 간다.
        self.assertTrue(summary["refined_jsonl_partial"])
        self.assertTrue((self.dir / "processed" / "bokjiro_welfare_services.partial.jsonl").exists())
        self.assertFalse((self.dir / "processed" / "bokjiro_welfare_services.jsonl").exists())
        self.assertEqual(self.run_logs, [summary])

    def test_exhausted_429_stops_remaining_detail_requests(self):
        def answer(serv_id):
            if serv_id == SERV_IDS[0]:
                return xml_response(200, detail_ok(serv_id))
            return xml_response(429, "Too Many Requests (sample_only)")

        detail_calls, summary = self.run_with(answer)
        self.assertEqual(detail_calls.count(SERV_IDS[1]), 3)   # http_get 재시도 3회를 다 쓴 뒤에 멈춘다
        self.assert_stopped_at_second(detail_calls, summary, "QUOTA_EXCEEDED_HTTP_429", "429")

    def test_gateway_code_22_is_handled_the_same(self):
        def answer(serv_id):
            if serv_id == SERV_IDS[0]:
                return xml_response(200, detail_ok(serv_id))
            return xml_response(200, QUOTA_22_XML)

        detail_calls, summary = self.run_with(answer)
        self.assertEqual(detail_calls.count(SERV_IDS[1]), 1)
        self.assert_stopped_at_second(detail_calls, summary, "QUOTA_EXCEEDED_CODE_22", "22")

    def test_plain_5xx_keeps_going_to_next_item(self):
        def answer(serv_id):
            if serv_id == SERV_IDS[1]:
                return xml_response(503, "Service Unavailable (sample_only)")
            return xml_response(200, detail_ok(serv_id))

        detail_calls, summary = self.run_with(answer)
        self.assertEqual(sorted(set(detail_calls)), SERV_IDS)  # 5xx 뒤에도 다음 항목을 계속 요청한다
        self.assertEqual(summary["quota_status"], "NORMAL")
        self.assertIsNone(summary["quota_stopped_at"])
        self.assertEqual(summary["detail_xml_collected"], 3)
        self.assertEqual(summary["detail_failed"], 1)
        self.assertTrue(summary["refined_jsonl_partial"])

    def test_list_quota_records_stop_page_and_skips_details(self):
        # 1쪽(2건, totalCount 4)은 받고 2쪽에서 한도 초과 → 받은 2건의 상세도 요청하지 않는다.
        page1 = (LIST_XML.split("<servList>")[0]
                 + "".join(f"<servList><servId>{sid}</servId><servNm>sample_only</servNm></servList>"
                           for sid in SERV_IDS[:2])
                 + "</wantedList>")
        calls = []

        def fake_get(_url, params=None, **_kwargs):
            calls.append((params["callTp"], params.get("pageNo")))
            if params["callTp"] == "L" and params["pageNo"] == 1:
                return xml_response(200, page1)
            if params["callTp"] == "L":
                return xml_response(200, QUOTA_22_XML)
            return xml_response(200, detail_ok(params["servId"]))

        with mock.patch("requests.get", fake_get):
            summary = bokjiro_collector.run_collection(page_rows=2, fetch_details=True, use_cache=False)
        self.assertEqual(calls, [("L", 1), ("L", 2)])
        self.assertEqual(summary["quota_status"], "QUOTA_EXCEEDED_CODE_22")
        self.assertEqual(summary["quota_stopped_at"], {"stage": "list", "code": "22", "page": 2})
        self.assertEqual(summary["list_records_collected"], 2)
        self.assertEqual(summary["detail_xml_collected"], 0)
        self.assertTrue(summary["refined_jsonl_partial"])

    def test_list_429_exhausted_records_stop_page(self):
        with mock.patch("requests.get", lambda *_a, **_k: xml_response(429, "Too Many Requests (sample_only)")):
            summary = bokjiro_collector.run_collection(page_rows=100, fetch_details=True, use_cache=False)
        self.assertEqual(summary["quota_status"], "QUOTA_EXCEEDED_HTTP_429")
        self.assertEqual(summary["quota_stopped_at"], {"stage": "list", "code": "429", "page": 1})
        self.assertEqual(summary["detail_xml_collected"], 0)


if __name__ == "__main__":
    unittest.main()
