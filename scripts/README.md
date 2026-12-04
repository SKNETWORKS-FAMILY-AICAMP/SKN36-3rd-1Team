# scripts

데이터 수집·정제·검증과 DB 복원에 사용하는 실행 스크립트입니다.

## 처음 볼 파일

| 경로 | 역할 |
| --- | --- |
| [`../collectors/api/youthcenter_collector.py`](../collectors/api/youthcenter_collector.py) | 온통청년 API 수집 실행 (`YOUTH_POLICY_API_KEY`). 예전 [`fetch_youth_api.py`](fetch_youth_api.py)는 옛 엔드포인트·변수명(`YOUTH_CENTER_API_KEY`)을 쓰는 초기 기록용이다 |
| [`verify_youth_codes.py`](verify_youth_codes.py) | 온통청년 코드정의서 엑셀 대조. `openpyxl`이 필요하다(`requirements.txt`에 포함) |
| [`build_processed_dataset.py`](build_processed_dataset.py) | 초기 데이터 정제에 사용. 원본(`data/raw`)은 `.gitignore` 대상이라 저장소에 포함되지 않습니다. 먼저 [`download_raw.py`](download_raw.py)로 받거나(이미 있는 원본은 건너뛰고 기록은 Git 제외 위치 `data/raw/download_manifest.latest.json`에 씁니다. 추적 중인 `data/metadata/download_manifest.json`은 `--update-manifest`를 줄 때만 바뀝니다) 원본 위치를 `--raw-dir`로 지정하세요. 경로는 `--raw-dir`, `--processed-dir`, `--metadata-dir`로 지정할 수 있습니다. |
| [`fetch_official_pages.py`](fetch_official_pages.py) | `data/metadata/source_registry.csv`의 공개 HTML 원문 확보(접근 허용·약관 확인 후 `python scripts/fetch_official_pages.py`로 실행, import만으로는 아무것도 하지 않는다). 이미 있는 `data/raw/html/source_NNN.html`은 다시 요청하지 않고 `skipped_existing`으로 기록한다. 파일 번호가 레지스트리 행 순서를 따르므로 레지스트리 중간에 행을 넣거나 지우면 기존 파일과 어긋난다(스크립트 설명 참고) |
| [`verify_handoff_package.py`](verify_handoff_package.py) | 인계 데이터 검증 |
| [`restore_r3_isolated.py`](restore_r3_isolated.py) | **현재 최종 DB 복원(R3D)**. r3 번들을 verify 전용 프로젝트에만 복원하는 보호 래퍼(기본은 읽기 전용 preflight). 복원 본체는 [`restore_final_v140_r3.py`](restore_final_v140_r3.py)이고 기준값은 [`restore_profiles_v140.py`](restore_profiles_v140.py)의 `R3_PINS`다. 절차는 R3 Runbook |
| [`restore_final_v140.py`](restore_final_v140.py) | 이전 r2 번들(정책 246·B2 1,139) 복원·검증 도구. r2 번들 재현용으로만 남겨 두며, 현재 데이터(정책 249)에는 쓰지 않는다 |

`download_raw.py`는 받은 파일을 내용으로 확인한 뒤에만 저장합니다. pdf는 `%PDF` 머리글, hwp는 HWP 5.0(OLE)·HWPX(zip) 시그니처가 있어야 하고, Content-Type만 맞는 오류 페이지는 저장하지 않습니다. 실패가 1건이라도 있으면 종료 코드 1로 끝나고, `--update-manifest`를 줘도 추적 기록(`data/metadata/download_manifest.json`)을 바꾸지 않고 Git 제외 위치에 씁니다(#197·#204).

원문을 받는 스크립트(`download_raw.py`, `fetch_official_pages.py`, `fetch_youth_api.py`)는 수집기와 같은 User-Agent 상수(`collectors/api/_common.py`의 `USER_AGENT`, `SSOK-academic-project/0.4 (SKN36 bootcamp)`)를 씁니다.

팀원 로컬 실행은 아래 최종 DB 복원 가이드를 따릅니다.

`build_handoff_package.py`는 `python scripts/build_handoff_package.py`로 실행할 때만 `data/handoff/`(neo4j·qdrant 파일 15개)를 다시 쓴다. import만 해서는 아무것도 쓰지 않는다(`main()`과 `__main__` 가드). 인자·출력 경로·출력 내용은 이전과 같다.

`build_handoff_package.py`가 생성한 `load_neo4j.py`를 실행하기 전에 현재 셸에 `NEO4J_PASSWORD` 환경 변수를 설정하세요. 이 적재 스크립트는 `.env`를 자동으로 읽지 않습니다.

## 관련 문서

- [최종 DB 복원 Runbook (R3D)](../docs/development/ISSUE105_R3_RUNBOOK.md) · [이전 복원 가이드 (r2 이전)](../docs/development/ISSUE43_RESTORE_GUIDE.md)
