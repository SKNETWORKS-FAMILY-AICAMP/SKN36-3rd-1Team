"""scripts/download_raw.py의 저장 전 형식 검사. 네트워크는 쓰지 않는다 (sample_only)."""

from scripts.download_raw import HEADERS, looks_like


def test_pdf_must_be_pdf():
    assert looks_like("pdf", "application/pdf", b"%PDF-1.7 sample_only")
    assert looks_like("pdf", "application/octet-stream", b"%PDF-1.4")
    # 서버가 200으로 돌려준 오류 HTML은 PDF로 저장하지 않는다.
    assert not looks_like("pdf", "text/html; charset=utf-8", b"<!DOCTYPE html><title>error</title>")


def test_html_must_be_html():
    assert looks_like("html", "text/html; charset=utf-8", b"<html></html>")
    assert looks_like("html", "", b"  <!doctype html><html>")
    assert not looks_like("html", "application/pdf", b"%PDF-1.7")


def test_user_agent_is_not_browser_disguise():
    assert "Mozilla" not in HEADERS["User-Agent"]


# --- #197: 형식 검사는 Content-Type이 아니라 파일 시그니처로, 실패하면 종료 코드 1 ---
ERROR_HTML = b"<!DOCTYPE html><title>error sample_only</title>"


def test_pdf_content_type_alone_is_not_enough():
    # 오류 HTML이 Content-Type만 application/pdf로 오는 경우
    assert not looks_like("pdf", "application/pdf", ERROR_HTML)
    assert looks_like("pdf", "application/pdf", b"\n%PDF-1.6 sample_only")   # 앞에 몇 바이트가 붙은 PDF


def test_hwp_must_have_hwp_signature():
    assert looks_like("hwp", "application/octet-stream", bytes.fromhex("d0cf11e0a1b11ae1") + b"sample_only")
    assert looks_like("hwp", "application/haansofthwp", b"PK\x03\x04sample_only")   # HWPX
    assert not looks_like("hwp", "application/octet-stream", ERROR_HTML)


def test_unknown_type_is_not_saved():
    assert not looks_like("docx", "application/octet-stream", b"PK\x03\x04")


class _Response:
    status_code = 200

    def __init__(self, content: bytes, content_type: str):
        self.content = content
        self.headers = {"Content-Type": content_type}


def test_error_page_does_not_overwrite_hwp_and_exit_code_is_1(tmp_path, monkeypatch, capsys):
    from scripts import download_raw

    target = {"provider": "sample", "doc_id": "RAW_SAMPLE_001", "title": "sample_only", "url": "https://example.invalid/a.hwp",
              "file_name": "a.hwp", "type": "hwp"}
    original = bytes.fromhex("d0cf11e0a1b11ae1") + b"original sample_only"
    (tmp_path / "raw" / "sample").mkdir(parents=True)
    (tmp_path / "raw" / "sample" / "a.hwp").write_bytes(original)
    monkeypatch.setattr(download_raw, "BASE_DIR", tmp_path)
    monkeypatch.setattr(download_raw, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(download_raw, "METADATA_DIR", tmp_path / "metadata")
    monkeypatch.setattr(download_raw, "DOWNLOAD_TARGETS", [target])
    monkeypatch.setattr(download_raw.requests.Session, "get",
                        lambda self, url, **kw: _Response(ERROR_HTML, "application/octet-stream"))
    monkeypatch.setattr("sys.argv", ["download_raw.py", "--force"])

    assert download_raw.main() == 1
    assert (tmp_path / "raw" / "sample" / "a.hwp").read_bytes() == original
    assert "Failed: 1" in capsys.readouterr().out


def test_all_success_exit_code_is_0(tmp_path, monkeypatch):
    from scripts import download_raw

    target = {"provider": "sample", "doc_id": "RAW_SAMPLE_002", "title": "sample_only", "url": "https://example.invalid/b.pdf",
              "file_name": "b.pdf", "type": "pdf"}
    monkeypatch.setattr(download_raw, "BASE_DIR", tmp_path)
    monkeypatch.setattr(download_raw, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(download_raw, "METADATA_DIR", tmp_path / "metadata")
    monkeypatch.setattr(download_raw, "DOWNLOAD_TARGETS", [target])
    monkeypatch.setattr(download_raw.requests.Session, "get",
                        lambda self, url, **kw: _Response(b"%PDF-1.7 sample_only", "application/pdf"))
    monkeypatch.setattr("sys.argv", ["download_raw.py"])

    assert download_raw.main() == 0
    assert (tmp_path / "raw" / "sample" / "b.pdf").read_bytes().startswith(b"%PDF")


def test_failed_update_manifest_run_keeps_tracked_manifest(tmp_path, monkeypatch):
    # #204: --update-manifest여도 실패가 있으면 추적 기록(sha256)을 null로 덮지 않고 Git 제외 위치에 쓴다.
    from scripts import download_raw

    target = {"provider": "sample", "doc_id": "RAW_SAMPLE_003", "title": "sample_only", "url": "https://example.invalid/c.pdf",
              "file_name": "c.pdf", "type": "pdf"}
    tracked = tmp_path / "metadata" / "download_manifest.json"
    tracked.parent.mkdir(parents=True)
    tracked.write_bytes(b'[{"raw_id": "RAW_SAMPLE_003", "sha256": "baseline"}]\n')
    monkeypatch.setattr(download_raw, "BASE_DIR", tmp_path)
    monkeypatch.setattr(download_raw, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(download_raw, "METADATA_DIR", tmp_path / "metadata")
    monkeypatch.setattr(download_raw, "DOWNLOAD_TARGETS", [target])

    def fail(self, url, **kw):
        raise download_raw.requests.ConnectionError("sample_only")

    monkeypatch.setattr(download_raw.requests.Session, "get", fail)
    monkeypatch.setattr("sys.argv", ["download_raw.py", "--force", "--update-manifest"])

    assert download_raw.main() == 1
    assert tracked.read_bytes() == b'[{"raw_id": "RAW_SAMPLE_003", "sha256": "baseline"}]\n'
    latest = (tmp_path / "raw" / "download_manifest.latest.json").read_text(encoding="utf-8")
    assert '"sha256": null' in latest
