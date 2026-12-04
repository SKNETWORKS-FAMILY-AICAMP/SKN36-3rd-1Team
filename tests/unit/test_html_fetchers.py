"""HTML 원문 수집기(nhuf_fetcher, fetch_official_pages)의 기록·건너뛰기 동작.

실제 사이트에 접속하지 않는다. 응답은 가짜이고 출력 경로는 임시 폴더로 바꾼다 (sample_only).
"""

import hashlib
import json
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

import requests  # noqa: E402

from collectors.html import nhuf_fetcher  # noqa: E402
from scripts import fetch_official_pages  # noqa: E402

TRACKED_NHUF_MANIFEST = PROJECT_ROOT / "data" / "metadata" / "nhuf_fetch_manifest.json"


def nhuf_page(title: str) -> SimpleNamespace:
    return SimpleNamespace(status_code=200, text=f"<html><title>{title}</title><body>sample_only\n</body></html>",
                           apparent_encoding="utf-8", encoding=None)


class TestNhufFetcherManifest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="nhuf_fetch_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.raw = self.tmp / "data" / "raw" / "nhuf"
        self.tracked = self.tmp / "data" / "metadata" / "nhuf_fetch_manifest.json"
        self.latest = self.tmp / "data" / "raw" / "nhuf_fetch_manifest.latest.json"
        for name, value in (("RAW_DIR", self.raw), ("MANIFEST", self.tracked), ("LATEST_MANIFEST", self.latest)):
            patcher = mock.patch.object(nhuf_fetcher, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        # 대상마다 기대 title을 모두 담은 가짜 페이지를 돌려준다.
        titles = {url: " < ".join(keywords) for _name, url, keywords in nhuf_fetcher.TARGETS}
        for patcher in (mock.patch("requests.get", lambda url, **_kw: nhuf_page(titles[url])),
                        mock.patch.object(nhuf_fetcher.time, "sleep"),
                        mock.patch("builtins.print")):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_default_run_writes_untracked_latest_manifest_only(self):
        tracked_before = TRACKED_NHUF_MANIFEST.read_bytes()
        results = nhuf_fetcher.fetch_all()
        self.assertTrue(self.latest.is_file())
        self.assertFalse(self.tracked.exists())                    # 추적 파일은 건드리지 않는다
        self.assertEqual(TRACKED_NHUF_MANIFEST.read_bytes(), tracked_before)
        self.assertEqual(json.loads(self.latest.read_text(encoding="utf-8")), results)

    def test_update_manifest_flag_writes_tracked_manifest(self):
        self.assertEqual(nhuf_fetcher.main(["--update-manifest"]), 0)
        self.assertTrue(self.tracked.is_file())
        self.assertFalse(self.latest.exists())

    def test_failed_run_keeps_tracked_manifest_and_exits_1(self):
        # #204: 요청이 실패하면 sha256이 null이 된다. 그 결과로 추적 기록을 통째로 바꾸지 않는다.
        self.tracked.parent.mkdir(parents=True)
        before = b'[{"file_name": "sample_only", "sha256": "baseline"}]\n'
        self.tracked.write_bytes(before)

        def fail(url, **_kw):
            raise requests.ConnectionError("sample_only")

        with mock.patch("requests.get", fail):
            self.assertEqual(nhuf_fetcher.main(["--update-manifest"]), 1)
        self.assertEqual(self.tracked.read_bytes(), before)
        written = json.loads(self.latest.read_text(encoding="utf-8"))
        self.assertEqual([entry["sha256"] for entry in written], [None] * len(nhuf_fetcher.TARGETS))

    def test_saved_hash_matches_file_bytes(self):
        results = nhuf_fetcher.fetch_all()
        for entry in results:
            saved = self.raw / entry["file_name"]
            self.assertIsNone(entry["error"])
            self.assertEqual(entry["sha256"], hashlib.sha256(saved.read_bytes()).hexdigest())

    def test_existing_file_is_kept_and_hashed_from_disk(self):
        # 회귀: 예전에는 저장을 건너뛰어도 이번 응답 본문의 해시를 기록했다.
        fname = nhuf_fetcher.TARGETS[0][0]
        self.raw.mkdir(parents=True)
        old = "<html><title>옛 원본 (sample_only)</title></html>".encode("utf-8")
        (self.raw / fname).write_bytes(old)
        entry = next(e for e in nhuf_fetcher.fetch_all() if e["file_name"] == fname)
        self.assertEqual((self.raw / fname).read_bytes(), old)     # 덮어쓰지 않는다
        self.assertEqual(entry["error"], "file_exists_not_overwritten")
        self.assertEqual(entry["sha256"], hashlib.sha256(old).hexdigest())


class FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []
        self.headers = {}

    def get(self, url, timeout=None):
        self.calls.append(url)
        answer = self.responses[url]
        if isinstance(answer, Exception):
            raise answer
        return answer


def html_response(body: bytes, status: int = 200, content_type: str = "text/html; charset=utf-8"):
    def raise_for_status():
        if status >= 400:
            raise requests.HTTPError(f"HTTP {status} (sample_only)")
    return SimpleNamespace(status_code=status, headers={"content-type": content_type}, content=body,
                           text=body.decode("utf-8"), raise_for_status=raise_for_status)


class TestFetchOfficialPages(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="official_pages_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.out = self.tmp / "data" / "raw" / "html"
        self.rows = [
            {"kind": "official_html", "source_name": "가상 기관 A (sample_only)", "source_url": "https://example.invalid/a"},
            {"kind": "api", "source_name": "대상 아님 (sample_only)", "source_url": "https://example.invalid/api"},
            {"kind": "official_html", "source_name": "가상 기관 C (sample_only)", "source_url": "https://example.invalid/c"},
        ]

    def run_fetch(self, responses):
        session = FakeSession(responses)
        sleeps = []
        manifest = fetch_official_pages.fetch_pages(self.rows, self.out, self.tmp, session, sleep=sleeps.append)
        return session, manifest

    def test_import_has_no_side_effect(self):
        # 모듈 최상단에서 수집을 실행하지 않는다(import만으로 요청·파일 쓰기 없음).
        self.assertTrue(callable(fetch_official_pages.main))

    def test_saves_html_and_skips_existing_without_request(self):
        self.out.mkdir(parents=True)
        existing = self.out / "source_003.html"
        existing.write_bytes(b"<!doctype html><p>old sample_only</p>")
        session, manifest = self.run_fetch({"https://example.invalid/a": html_response(b"<html>new A</html>")})
        self.assertEqual(session.calls, ["https://example.invalid/a"])   # 이미 있는 C는 요청하지 않는다
        self.assertEqual([m["status"] for m in manifest], ["saved_html", "skipped_existing"])
        self.assertEqual(existing.read_bytes(), b"<!doctype html><p>old sample_only</p>")
        self.assertEqual(manifest[1]["sha256"], hashlib.sha256(existing.read_bytes()).hexdigest())
        self.assertEqual(manifest[0]["path"], "data/raw/html/source_001.html")

    def test_request_errors_are_recorded(self):
        session, manifest = self.run_fetch({
            "https://example.invalid/a": requests.ConnectionError("down (sample_only)"),
            "https://example.invalid/c": html_response(b"not found", status=404),
        })
        self.assertEqual([m["status"] for m in manifest], ["failed", "failed"])
        self.assertIn("down", manifest[0]["error"])
        self.assertIn("404", manifest[1]["error"])
        self.assertFalse(list(self.out.glob("*.html")))

    def test_non_request_errors_are_not_swallowed(self):
        # except 범위를 requests 예외로 좁혔다: 코드 오류(예: 응답 형식 이상)는 숨기지 않는다.
        broken = SimpleNamespace(status_code=200, headers=None)
        with self.assertRaises(AttributeError):
            self.run_fetch({"https://example.invalid/a": broken})


if __name__ == "__main__":
    unittest.main(verbosity=2)
