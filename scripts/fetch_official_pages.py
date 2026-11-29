"""공개 HTML 원문 확보 보조 스크립트. 접근 허용 여부 및 각 기관 약관 확인 후 실행.

- data/metadata/source_registry.csv의 HTML·첨부 행만 대상으로 하며 HTML만 저장한다(PDF 자동 다운로드 없음).
- 이미 있는 원본(data/raw/html/source_NNN.html)은 다시 요청하지도 덮어쓰지도 않는다.
- User-Agent는 수집기 공통 상수(collectors.api._common.USER_AGENT)를 쓴다.

주의(알려진 한계): 저장 파일명 source_NNN은 레지스트리 CSV의 행 순서(1부터)로 매긴다.
레지스트리 중간에 행을 넣거나 지우면 같은 번호가 다른 출처를 가리키게 되고, 위의 "이미 있으면 건너뛰기"
때문에 새 출처가 옛 파일로 오인될 수 있다. 레지스트리를 바꾼 뒤에는 data/raw/html을 비우거나
기록(fetch_manifest.json)의 url과 대조해야 한다. 파일명 규칙 변경은 기존 원본과의 대응 때문에 보류했다.

실행: python scripts/fetch_official_pages.py
"""
import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collectors.api._common import USER_AGENT  # noqa: E402

REGISTRY = ROOT / "data" / "metadata" / "source_registry.csv"
OUT_DIR = ROOT / "data" / "raw" / "html"
MANIFEST = ROOT / "data" / "metadata" / "fetch_manifest.json"
TARGET_KINDS = ("official_html", "notice_pdf_attachment", "pdf_attachment")
REQUEST_TIMEOUT_SECONDS = 18
REQUEST_INTERVAL_SECONDS = 2


def read_registry(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def fetch_pages(rows: list[dict], out_dir: Path, root: Path, session: requests.Session,
                sleep=time.sleep) -> list[dict]:
    """레지스트리 행을 차례로 받아 HTML만 저장하고 행별 기록을 돌려준다."""
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for i, row in enumerate(rows, 1):
        if row["kind"] not in TARGET_KINDS:
            continue
        url = row["source_url"]
        # 파일명은 레지스트리 행 순서에 의존한다(모듈 설명의 "알려진 한계" 참고).
        path = out_dir / f"source_{i:03}.html"
        entry = {"name": row["source_name"], "url": url, "status": "failed"}
        if path.exists():
            # 이미 있는 원본은 다시 요청하지 않는다. 해시는 저장돼 있는 파일로 계산한다.
            entry.update({"status": "skipped_existing", "path": path.relative_to(root).as_posix(),
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
            manifest.append(entry)
            continue
        try:
            r = session.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
            entry["http_status"] = r.status_code
            entry["content_type"] = r.headers.get("content-type", "")
            r.raise_for_status()
            if "text/html" not in entry["content_type"] and not r.text.lstrip().lower().startswith("<!doctype html"):
                entry["status"] = "non_html_skip"
            else:
                path.write_bytes(r.content)
                entry.update({"status": "saved_html", "path": path.relative_to(root).as_posix(),
                              "sha256": hashlib.sha256(r.content).hexdigest()})
        except requests.RequestException as exc:
            entry["error"] = str(exc)[:250]
        manifest.append(entry)
        sleep(REQUEST_INTERVAL_SECONDS)
    return manifest


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="source_registry.csv의 공개 HTML 원문 확보 (약관 확인 후 실행)")
    parser.parse_args(argv)
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    manifest = fetch_pages(read_registry(REGISTRY), OUT_DIR, ROOT, session)
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("checked", len(manifest), "saved", sum(m["status"] == "saved_html" for m in manifest),
          "skipped_existing", sum(m["status"] == "skipped_existing" for m in manifest))
    print("주의: HTML만 저장하며 PDF 첨부 자동 다운로드는 하지 않습니다. 공식 다운로드 링크를 직접 확인하세요.")


if __name__ == "__main__":
    main()
