"""복지로 캐시 정제 실패가 기존 JSONL을 덮어쓰지 않는지 확인한다 (sample_only)."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from collectors.api import bokjiro_collector  # noqa: E402

VALID_ID = "WLF0000000001"
SECOND_ID = "WLF0000000002"
BASELINE = b'{"policy_name":"sample_only baseline"}\n'


def detail_xml(serv_id: str) -> str:
    return f"<wantedDtl><servId>{serv_id}</servId><servNm>sample_only</servNm></wantedDtl>"


class TestBokjiroCachedDetail(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        raw = root / "raw"
        listed = "".join(f"<servList><servId>{sid}</servId></servList>" for sid in (VALID_ID, SECOND_ID))
        (raw / "list").mkdir(parents=True)
        (raw / "list" / "page_0001.xml").write_text(
            f"<wantedList><resultCode>0</resultCode><totalCount>2</totalCount>{listed}</wantedList>",
            encoding="utf-8",
        )
        self.detail = raw / "detail"
        self.detail.mkdir()
        (self.detail / f"{VALID_ID}.xml").write_text(detail_xml(VALID_ID), encoding="utf-8")
        self.output = root / "processed" / "bokjiro_welfare_services.jsonl"
        self.output.parent.mkdir()
        self.output.write_bytes(BASELINE)
        self.partial = self.output.with_suffix(".partial.jsonl")

        patches = (
            mock.patch.object(bokjiro_collector, "load_env_value", return_value="FAKE_KEY_sample_only"),
            mock.patch.object(bokjiro_collector, "OUT_RAW", raw),
            mock.patch.object(bokjiro_collector, "PROCESSED_ROOT", self.output.parent),
            mock.patch.object(bokjiro_collector, "OUT_PROCESSED_JSONL", self.output),
            mock.patch.object(bokjiro_collector, "write_run_log"),
            mock.patch("requests.get", side_effect=AssertionError("캐시 테스트에서는 API를 호출하지 않는다")),
            mock.patch.dict(os.environ),
        )
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("COLLECTOR_ALLOW_PARTIAL", None)

    def test_truncated_cached_detail_preserves_baseline_and_writes_partial(self):
        cache = self.detail / f"{SECOND_ID}.xml"
        cache.write_text(f"<wantedDtl><servId>{SECOND_ID}</servId>", encoding="utf-8")

        summary = bokjiro_collector.run_collection()

        self.assertEqual(self.output.read_bytes(), BASELINE)
        rows = self.partial.read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(row)["official_id"] for row in rows], [VALID_ID])
        self.assertEqual(summary["detail_cached"], 2)
        self.assertTrue(summary["refined_jsonl_partial"])
        self.assertEqual(len(summary["errors"]), 1)
        self.assertIn(cache.name, summary["errors"][0])
        bokjiro_collector.write_run_log.assert_called_once_with("bokjiro", summary)

    def test_valid_cached_details_write_normal_output(self):
        (self.detail / f"{SECOND_ID}.xml").write_text(detail_xml(SECOND_ID), encoding="utf-8")

        summary = bokjiro_collector.run_collection()

        rows = self.output.read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(row)["official_id"] for row in rows], [VALID_ID, SECOND_ID])
        self.assertFalse(self.partial.exists())
        self.assertFalse(summary["refined_jsonl_partial"])
        self.assertEqual(summary["errors"], [])
