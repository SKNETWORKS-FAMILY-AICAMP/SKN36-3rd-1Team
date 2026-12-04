# Issue #213 백엔드 배포 로컬 검증 기록 (2026-12-02)

- 환경: 강의실 노트북, Windows 11 + Docker Desktop(Engine 29.6.2, containerd 이미지 저장소, 방화벽 backend iptables, WSL2 VM 7.6GB), 기준 커밋 `dev` `8bea153`
- 범위: 배포 파일(`deploy/backend/`)의 이미지 빌드·Compose 실행·기존 로컬 R3D DB 연결·검색 통합·종료 절차. **AWS 실행, 외부 공개, 실제 OpenAI 호출, DB 쓰기·복원·재임베딩은 하지 않았다.**
- 비밀값: R3D 인증값은 기존 DPAPI 파일에서 실행 프로세스로만 읽고 출력하지 않았다. 테스트 env 파일(저장소 밖)은 테스트 후 삭제했다. `OPENAI_API_KEY`는 비워 두었다.
- 절차 문서: [백엔드 배포 Runbook](ISSUE213_BACKEND_DEPLOY_RUNBOOK.md), [R3D Ubuntu 복원 Runbook](ISSUE213_R3D_UBUNTU_RESTORE_RUNBOOK.md)

## 1. 운영 이미지

| 항목 | FastAPI `ssok-fastapi` | Django `ssok-django` |
|---|---|---|
| 베이스 | `python:3.13.15-slim-trixie@sha256:7c61056e…` (Python 3.13.15) | 같음 |
| 의존성 | `requirements.fastapi.txt` 39개 고정, `pip check` 통과 | `requirements.django.txt` 9개 고정(+gunicorn 27.0.1), `pip check` 통과 |
| 실행 | uvicorn worker 1, `0.0.0.0:8000`, UID 10001 | gunicorn gthread 2×4, `0.0.0.0:8001`, UID 10001, `--no-control-socket` |
| 빌드 컨텍스트 | 5.30MB (Dockerfile 전용 ignore) | 55KB |
| 빌드 중 자체 점검 | `.env` 없음, 앱 import, 품질 플래그 applied, 정책 249건 | `.env` 없음, DEBUG=false check, 정적 파일 2개 해시 일치, 404 화면 |
| 크기 | 426MB | 263MB |
| 단독 실행 | `/health` 200, `/api/policies` 249건, 54.6MiB | 운영 설정(HTTPS) 301·404·400·503 응답, 보안 헤더, 102MiB |
| 기존 테스트 | — | `manage.py test policies` 50/50 (이미지 안, 테스트 파일 읽기 전용 마운트) |

- 발견·수정: Gunicorn 27 제어 소켓이 홈 폴더(`/nonexistent`)에 만들어지지 않아 ERROR 로그 → `--no-control-socket`.
- Compose 빌드(`213-compose`)는 `docker build`(`213-local`)와 레이어·CMD·사용자가 같고 Compose 라벨 3개만 다르다.

## 2. Compose·R3D DB 통합 (4단계, 6단계 회귀)

| 항목 | 결과 |
|---|---|
| 기존 R3D DB | `docker start`만 사용(compose·restart 정책·볼륨·포트 변경 없음) |
| 무결성 | 번들 소스 래퍼 `--verify-only` PASS: 1,147노드/2,702관계, B2 1,249·B3 1,338 Point, Cross-DB 18,109, digest = 번들·2026-11-25 기록 |
| 테스트 전후 | fingerprint 동일 → 테스트 중 DB 쓰기 0 (4단계 `d9b7b735…`, 6단계 `f698807f…`) |
| Ollama | `ollama/ollama:0.40.19@sha256:7e8c7ba3…`(8.55GB), 모델 `qwen3-embedding:0.6b` digest `ac6da0dfba84…` = R2·§5.9.5 기록값, 639MB, Q8_0, 1024차원. 과거 B2 벡터 생성 시 digest는 미기록 |
| 기동 | ollama → fastapi → django healthy, 호스트 포트 게시 0, fastapi·django `cap_drop: ALL`·`no-new-privileges` |
| readiness 5단계 | PASS (db·ollama·model·embed·search) |
| 실제 검색 | 예: "청년 월세 지원" → `POL_009`(근거 5개, `CHK_B2_DOC_MOLIT_001_C006`, 공식 source_url) |
| 실제 FastAPI 경로 | 빈 키 `/api/ask` → 502 `LLM_UNAVAILABLE`(OpenAI 미호출), 이후 `/health` `ready:true` |
| Caddy 위치(edge 전용 클라이언트) | `/api/policies` 249건, Django 상세 200(CSS·JS 경로 포함), http 301, 허용 안 된 Host 400 |
| 정적 파일 | 이미지 → 내보내기 → 읽기 전용 리더의 SHA-256 동일, 쓰기 거부 |
| 시간 | 첫 임베딩 2.1초(4단계)·6.1초(6단계, 호스트 메모리 빠듯), 이후 0.1초 / 검색 이후 0.1~0.2초 |
| 자원 | 4단계 통합 테스트 직후(모델 로드 상태) `docker stats` 1회: ollama 1.323GiB, neo4j 536.3MiB, fastapi 171MiB, qdrant 120.9MiB, django 104.5MiB → 컨테이너별 합산 약 2.23GiB(2,287.5MiB, 호스트 전체·최대 사용량 아님). OOM·재시작·VM 스왑 0 |

## 3. 네트워크 격리 (6단계, Django를 `ssok-edge`만 연결한 뒤)

| 출발 → 대상 | 이름 | IP 직접 | 판정 |
|---|---|---|---|
| django → fastapi | 연결 | 연결 | PASS |
| django·edge 클라이언트 → ollama, fastapi internal IP | 불가 | 불가 | PASS |
| **django·edge 클라이언트 → qdrant·neo4j** | 불가 | **연결** | **FAIL** |
| fastapi → ollama·qdrant·neo4j·django | 연결 | 연결 | PASS |
| ollama → 외부(1.1.1.1:443)·DB IP | — | 불가 | PASS |

- 원인(로컬): 일반 bridge 네트워크끼리 기본 게이트웨이를 거쳐 연결된다(172.23.0.4 → 172.23.0.1 → 172.22.0.2:6333). `internal: true` 네트워크는 IP로도 막힌다.
- 독립 재현: 팀장의 PR 브랜치(`d68b696`) 독립 검증에서도 같은 IP 직접 연결 현상이 확인됐다(PR #214 리뷰).
- 조치: 로컬 Docker 방화벽·R3D compose는 바꾸지 않았다. AWS에서 재검증하고 방화벽 규칙을 정하기 전에는 외부 공개하지 않는다([배포 Runbook §0 G1](ISSUE213_BACKEND_DEPLOY_RUNBOOK.md#0-외부-공개-전-필수-조건)).

## 4. 종료 절차

| 시점 | Neo4j | Qdrant |
|---|---|---|
| 4단계 `docker stop`(기본 10초) | exit **137**(강제 종료, OOM 아님) | 143 |
| 6단계 재기동 | WARN·ERROR 없음, 이후 verify-only PASS | 정상 |
| 6단계 `docker stop -t 60` / `-t 30` | exit **0**, 11.4초, 로그 "shutdown initiated"→"Stopped." 약 11초 | 143, 0.4초 |

→ Neo4j 종료에 약 11초가 걸려 기본 10초를 넘는다. 계획된 중지는 `-t 60`(배포 Runbook §7.1).

## 5. Ubuntu 복원 도구 (5단계, 실제 복원 없음)

| 도구 | 검증 |
|---|---|
| `r3d_bundle_extract.py` | 실제 번들(SHA-256 `cfa1001d…` 재계산 일치) PASS: 7개·SHA256SUMS 6개·소스 1,012개, 기존 압축 해제본과 동일. 악성 ZIP 16종 Linux(Python 3.13.15)에서 의도한 사유로 거부, Python 3.12.13에서도 정상 동작 |
| `r3d_report_check.py` | 실제 보고서(02-preflight·03-apply·04-verify-only·4단계 2건) PASS, 변조 사본 18종 거부(Linux) |
| `r3d_ubuntu_preflight.sh` | 비밀 파일 검사 정상 1·음성 8(Linux), 로컬에서 기존 R3D 충돌·정지 컨테이너 포트 예약·`XDG_STATE_HOME` 미설정·셸 인증 변수 검출 |
| 복원 래퍼 | Linux 컨테이너에서 import·`--help` 정상, POSIX 잠금 경로 계산 확인(실제 잠금·복원은 미실행) |

## 6. 의존성 보안 (6단계)

- 운영 Python 의존성 43개 OSV 조회: 알려진 취약점 0. Django 5.2.19 = 5.2 LTS 최신 패치.
- 베이스 이미지는 3.13.15 유지. 팀 결정이 아니라 2026-12-02 배포 담당자의 기술 판단(검증한 이미지·통합 테스트 재현성 유지, 발표 직전 변경 위험 감소)이며, 중대한 보안 취약점이 확인되면 갱신 후 재검증한다. 3.13.18 존재. 이미지 OS 패키지·Ollama·Qdrant·Neo4j·Caddy 이미지 취약점은 검사하지 않았다.

## 7. 확인하지 않은 것

> 이 절은 로컬 검증 시점(2026-12-02) 기록이며 그대로 보존한다. AWS에서 이후 확인된 항목은 §8에 따로 적는다.

- AWS Ubuntu: containerd 이미지 ID 대조, 래퍼 실제 실행(fcntl 잠금·Docker 소유 검사), uv 3.13.15 venv, bridge 격리 동작, 방화벽 backend
- 실제 Caddy·TLS·도메인, 실제 OpenAI 답변 E2E와 비용, 동시 요청 부하, 서버 재부팅 복구
- Linux bind mount에서 폴더 교체 시 옛 폴더 참조(Docker Desktop에서는 재현되지 않음, 스크립트는 폴더 안 갱신 방식)

## 8. 후속: AWS 검증 결과 (2026-12-02)

위 로컬 결과(§3 FAIL, §7 미확인 포함)는 그대로 두고, 이후 AWS에서 확인된 내용만 덧붙인다. 상세는 [AWS 배포 검증 기록](ISSUE213_AWS_DEPLOY_VALIDATION_20261202.md).

- 네트워크 격리: 로컬 Docker Desktop의 G1 FAIL(§3)은 AWS Ubuntu Docker Engine에서 재현되지 않았다. AWS 최초 네트워크 검사 40/40, FastAPI 재생성 후 회귀 7/7 PASS. 로컬 FAIL 기록은 유지한다(AWS 기록 §8).
- 정적 파일: 로컬에서 미확인이던 Linux bind mount 기반 SSR 정적 파일 반영(§7)이 AWS에서 확인됐다. Caddy 재시작 없이 반영됐고, 이미지 → 호스트 → Caddy → 인증된 HTTPS 응답까지 `detail.css` SHA-256이 같았다(AWS 기록 §10).
