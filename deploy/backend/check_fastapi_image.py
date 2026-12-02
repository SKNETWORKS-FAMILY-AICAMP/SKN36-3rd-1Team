"""FastAPI 운영 이미지 빌드 중 자체 점검 (Issue #213).

fastapi.Dockerfile이 이미지 안에서 한 번 실행한다. 네트워크·DB·Ollama·LLM에 접속하지 않고,
이미지에 넣은 파일만으로 "실행에 필요한 파일이 빠지지 않았는가"를 확인한다. 하나라도 실패하면 빌드를 멈춘다.

    python check_fastapi_image.py /app

확인 항목
1. 비밀 파일(.env)이 이미지에 없다.
2. FastAPI 앱 모듈을 import할 수 있다 (backend/·database/·ai/ 누락, 의존성 누락 확인).
3. 정적 품질 플래그(database/data_quality/neo4j_semantic_flags_v1_4_0.json)가 현재 릴리스 manifest와 맞아 적용된다.
   → 파일이 빠지면 검색은 조용히 "전체 보류"로 바뀌므로 빌드 단계에서 막는다.
4. 정책 목록이 릴리스 파일의 manifest 해시 검증을 통과하고 1건 이상 읽힌다.
"""

import sys
from pathlib import Path


def main(app_root: str) -> int:
    root = Path(app_root).resolve()
    sys.path.insert(0, str(root))

    # 1. 비밀 파일: database.embedding.load_env_file()이 읽는 위치(<앱 루트>/.env)에 파일이 없어야 한다.
    if (root / ".env").exists():
        print("FAIL: 이미지에 .env가 들어 있습니다 (비밀정보는 실행할 때 환경 변수로 넣는다)")
        return 1

    # 2. 앱 import. 모듈 수준에서는 DB·Ollama·LLM에 접속하지 않는다(연결은 첫 검색 때 연다).
    import backend.api.main  # noqa: F401

    # 3. 정적 품질 플래그
    from database import data_quality_flags

    flags = data_quality_flags.load_flags()
    if flags["status"] != "applied":
        print(f"FAIL: 정적 품질 플래그 상태가 applied가 아닙니다: {flags['status']} {flags.get('reason', '')}")
        return 1

    # 4. 정책 목록 (manifest SHA-256 검증 포함, 불일치면 ValueError)
    from backend.api.policy_catalog import PolicyCatalog

    listing = PolicyCatalog().list(q="", region="", category="", status="all", sort="name", offset=0, limit=1)
    if listing.total < 1:
        print("FAIL: 정책 목록이 비어 있습니다")
        return 1

    print(f"OK: 앱 import, 품질 플래그 {flags['file']} applied, 정책 목록 {listing.total}건")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("사용법: python check_fastapi_image.py <앱 루트 경로>")
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
