"""주택도시기금(nhuf.molit.go.kr) 상품 안내 페이지 원본 수집기.

- robots.txt: Allow: / (2026-11-04 확인, docs/DATA_COLLECTION_REPORT.md 기록)
- 단건 순차 요청 + 요청 간 지연. 기존 원본 파일은 덮어쓰지 않는다(파일명이 다르면 새로 저장).
- 저장 후 <title>을 검사하여 기대 상품명이 포함되지 않으면 실패로 기록한다.
- 이미 있는 원본이라 저장을 건너뛰면 sha256은 이번 응답이 아니라 실제로 저장돼 있는 파일로 계산한다.
- 수집 기록은 기본으로 data/raw/nhuf_fetch_manifest.latest.json(Git 제외)에 쓰고,
  추적 중인 data/metadata/nhuf_fetch_manifest.json은 --update-manifest를 줄 때만 바꾼다.
  --update-manifest여도 실패한 대상이 하나라도 있으면 추적 기록을 바꾸지 않고 Git 제외 위치에 쓴다.
  실패한 실행이 기존 원본의 sha256을 null로 지우지 않게 하기 위해서다(#204). 실패가 있으면 종료 코드 1.

실행: python collectors/html/nhuf_fetcher.py [--update-manifest]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_DIR = Path(__file__).resolve().parents[2]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from collectors.api._common import KST, USER_AGENT  # noqa: E402

RAW_DIR = BASE_DIR / "data" / "raw" / "nhuf"
MANIFEST = BASE_DIR / "data" / "metadata" / "nhuf_fetch_manifest.json"          # Git 추적 (--update-manifest일 때만)
LATEST_MANIFEST = BASE_DIR / "data" / "raw" / "nhuf_fetch_manifest.latest.json"  # Git 제외 (기본)
HEADERS = {"User-Agent": USER_AGENT}
REQUEST_TIMEOUT_SECONDS = 20
REQUEST_INTERVAL_SECONDS = 1.5   # 단건 순차 요청 사이 대기

# (파일명, URL, 기대 title 키워드 목록)
TARGETS = [
    ("nhuf_youth_monthly_rent_deposit_guide.html",
     "https://nhuf.molit.go.kr/FP/FP05/FP0502/FP05020701.jsp",
     ["대출안내", "청년전용 보증부월세대출"]),
    ("nhuf_youth_monthly_rent_deposit_process.html",
     "https://nhuf.molit.go.kr/FP/FP05/FP0502/FP05020702.jsp",
     ["청년전용 보증부월세대출"]),
    ("nhuf_monthly_rent_process.html",
     "https://nhuf.molit.go.kr/FP/FP05/FP0502/FP05020202.jsp",
     ["주거안정월세대출"]),
]


def fetch_all(update_manifest: bool = False) -> list[dict]:
    """대상 페이지를 받아 저장하고 기록 파일 경로에 결과를 쓴다. 기록 위치는 모듈 상단 설명 참고."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for fname, url, keywords in TARGETS:
        entry = {"file_name": fname, "url": url, "fetched_at": datetime.now(KST).isoformat(),
                 "http_status": None, "title": None, "title_ok": False, "sha256": None,
                 "local_raw_path": f"data/raw/nhuf/{fname}", "error": None}
        try:
            r = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT_SECONDS)
            entry["http_status"] = r.status_code
            if r.status_code == 200:
                r.encoding = r.apparent_encoding or "utf-8"
                soup = BeautifulSoup(r.text, "html.parser")
                title = soup.title.get_text(strip=True) if soup.title else ""
                entry["title"] = title
                entry["title_ok"] = all(k in title for k in keywords)
                if entry["title_ok"]:
                    dest = RAW_DIR / fname
                    if dest.exists():
                        entry["error"] = "file_exists_not_overwritten"
                    else:
                        # 바이트로 써서 OS 줄바꿈 변환 없이 해시 대상과 저장 내용이 같게 한다.
                        dest.write_bytes(r.text.encode("utf-8"))
                    # 건너뛴 경우에도 이번 응답이 아니라 실제로 저장돼 있는 파일의 해시를 기록한다.
                    entry["sha256"] = hashlib.sha256(dest.read_bytes()).hexdigest()
                else:
                    entry["error"] = "unexpected_page_title"
            else:
                entry["error"] = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            entry["error"] = type(e).__name__
        results.append(entry)
        print(f"[{entry['http_status']}] title_ok={entry['title_ok']} {fname} :: {entry['title']} {entry['error'] or ''}")
        time.sleep(REQUEST_INTERVAL_SECONDS)
    failed = [entry["file_name"] for entry in results if entry["sha256"] is None]
    manifest_path = MANIFEST if update_manifest and not failed else LATEST_MANIFEST
    if update_manifest and failed:
        print(f"[WARN] 실패 {len(failed)}건이 있어 {MANIFEST.name}를 바꾸지 않고 {LATEST_MANIFEST.name}에 씁니다.")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Manifest written to {manifest_path}")
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="주택도시기금 상품 안내 페이지 원본 수집")
    parser.add_argument("--update-manifest", action="store_true",
                        help="추적 중인 data/metadata/nhuf_fetch_manifest.json을 이번 결과로 바꾼다")
    args = parser.parse_args(argv)
    results = fetch_all(update_manifest=args.update_manifest)
    # 실패가 있으면 종료 코드 1. 0으로 끝내면 자동화에서 원본을 다 받은 것으로 본다.
    return 1 if any(entry["sha256"] is None for entry in results) else 0


if __name__ == "__main__":
    sys.exit(main())

