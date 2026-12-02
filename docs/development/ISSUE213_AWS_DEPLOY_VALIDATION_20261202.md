# Issue #213 AWS 백엔드 배포 검증 기록 (2026-12-02)

> 대상 독자: SSOK 팀원, PR 리뷰어, 발표 평가 대비 인수인계 담당자
> 작성 기준: 아래 "AWS 실측" 값은 배포 담당자(B)가 AWS 서버에서 직접 실행해 얻은 결과다. 원본 보고서·로그는 AWS 서버(`/opt/ssok/r3d/reports/` 등)에 있으며, 이 문서 작성 과정에서 로컬로 가져와 다시 읽지 않았다. 기술 설명은 저장소 코드(배포 커밋 `3f4cf50`)로 확인했다.
> 비밀값: API 키·DB 비밀번호·평가자 비밀번호·서버 주소는 기록하지 않는다.

관련 문서: [백엔드 배포 Runbook](ISSUE213_BACKEND_DEPLOY_RUNBOOK.md) · [R3D Ubuntu 복원 Runbook](ISSUE213_R3D_UBUNTU_RESTORE_RUNBOOK.md) · [로컬 검증 기록](ISSUE213_LOCAL_VALIDATION_20261202.md) · [ISSUE105 R3 Runbook](ISSUE105_R3_RUNBOOK.md)

---

## 1. Executive Summary

| 항목 | 결과 |
|---|---|
| AWS 백엔드 배포 | **성공** — FastAPI·Django·Ollama·Qdrant·Neo4j·Caddy 6개 컨테이너 실행, 백엔드 3개 healthy |
| R3D DB 복원·무결성 | **PASS** — Preflight 6/6, Apply 27/27, Verify-only 20/20(복원 직후·서비스 실행 후 2회), Cross-DB 18,109회 검사 MISSING·MISMATCH·NOT_TESTED 0, 복원 직후와 배포 후 fingerprint 동일 |
| G1 네트워크 격리 | **AWS PASS** — 검사 실행 47/47(최초 40 + FastAPI 재생성 후 회귀 7). 로컬 Docker Desktop의 FAIL은 AWS에서 재현되지 않음 |
| Readiness | **PASS** — 5/5 두 차례(최초, OpenAI 키 반영 후) |
| HTTPS·인증 E2E | **PASS** — 비인증 401, 인증 후 화면·API·SSR·정적 파일 200, 내부 관리 경로 404, 외부 PC 브라우저에서 실제 질문 → AI 답변 생성 |
| G5 LLM 비용 보호 | **제한 시연 예외로 운영(팀 공식 승인 미확인)** — OpenAI 프로젝트 지출 한도 $5 등 외부 보호에 의존, 앱 자체 요청 제한 없음 |
| G6 보안 검사 범위 | **PASS 아님 — 제한 시연 예외 승인 대기**. OS·이미지 취약점 검사 미실시 |
| 승인 상태 (기능과 별개) | G5·G6 운영 예외의 팀 공식 승인, 최종 서비스 공개 승인 — **미확인**. 기능 배포 성공이 이 승인들을 뜻하지 않는다 |
| 남은 일 | 이미지·OS 취약점 검사, 부하·재부팅 복구 시험, Hard Limit 차단 시험, 실제 OpenAI 사용량 확인, 제한 시연 운영 조건의 팀 승인 |

**결론:** AWS 백엔드 배포와 실제 서비스 E2E 검증은 성공했고, 배포 전후 R3D 데이터 무결성이 유지됨을 확인했다. 단, 보안 검사 미실시 범위, 제한 시연 운영 조건(G5·G6)에 대한 팀 공식 예외 승인, 실제 OpenAI 사용량 확인은 남아 있다.

## 2. 검증 범위와 담당자 역할

| 담당 | 범위 | 이 문서에서의 위치 |
|---|---|---|
| 팀원 A | AWS Lightsail 인스턴스·SSH·방화벽, Docker 설치, Caddy(HTTPS·Basic Auth·라우팅), 도메인, React 빌드·배포 | 결과를 함께 확인한 항목으로만 기록한다. AWS 검증 당시 참조한 Caddy 설정은 A 담당 브랜치 `origin/feature/ssok-lightsail-web-deploy`(`42a1790`)의 `deploy/Caddyfile`·`compose.web.yaml`이다. 이후 PR #217로 `dev`에 병합됐고(문서 작업 기준 `be881a4`), 두 파일 내용은 `42a1790`과 같다(Git blob 동일). Compose의 Caddy 이미지 태그는 `caddy:2`이며, 2.11.9는 배포 당시 실행 중인 컨테이너에서 확인한 버전이다 |
| 팀원 B (작성자) | R3D DB 복원·검증, FastAPI·Django 이미지 빌드, 백엔드 Compose 실행, Ollama 모델, Django 정적 파일 내보내기, 네트워크·Readiness·통합 검증 | 이 문서의 실행·검증 주체 |
| 팀 | LLM 비용 상한·요청 제한(PRD §13), 보안 검사 범위, 제한 시연 예외 승인 | 미결정·미확인으로 기록 |

**검증하지 않은 범위:** 동시 사용자 부하, AWS 재부팅 후 전체 복구, OS·컨테이너 이미지 취약점, OpenAI Hard Limit 실제 차단, 프론트엔드 전체 기능 QA, 추천 품질 평가.

## 3. 실제 배포 환경 및 아키텍처

### 3.1 서버

| 항목 | 값 |
|---|---|
| 인스턴스 | AWS Lightsail 서울 리전, 4 vCPU · 16GB RAM · 320GB SSD |
| OS | Ubuntu 24.04.5 LTS |
| Docker | Engine 29.10.1, Compose 5.8.1, containerd 이미지 저장소, Firewall Backend iptables |
| 운영 목적 | 2026-12-04 제한된 발표·시연. 접근 대상은 팀원·평가자 |
| 공개 방식 | HTTPS + Caddy Basic Auth |

### 3.2 컨테이너와 네트워크

| 컨테이너 | 이미지 | 네트워크 (배포 당시 IP) | 호스트 포트 |
|---|---|---|---|
| `ssok-web-caddy-1` | Caddy 2.11.9 (A 담당) | edge 172.18.0.2 | 80·443 (A 담당) |
| `ssok-backend-django-1` | `ssok-django:213-3f4cf50` | edge 172.18.0.4 | 없음 |
| `ssok-backend-fastapi-1` | `ssok-fastapi:213-3f4cf50` | edge 172.18.0.3 · DB 172.19.0.4 · internal 172.21.0.3 | 없음 |
| `ssok-backend-ollama-1` | `ollama/ollama:0.40.19` (digest 고정) | internal 172.21.0.2 | 없음 |
| `issue105-r3d-verify-qdrant-1` | Qdrant 1.12.4 (번들 compose) | DB 172.19.0.2 | `127.0.0.1:56756` |
| `issue105-r3d-verify-neo4j-1` | Neo4j 5.26.32 Community (번들 compose) | DB 172.19.0.3 | `127.0.0.1:56787` |

| 네트워크 | Subnet | Internal | IPv6 | 연결 |
|---|---|---|---|---|
| `ssok-edge` | 172.18.0.0/16 | false | false | Caddy, Django, FastAPI |
| `issue105-r3d-verify_default` | 172.19.0.0/16 | false | false | Qdrant, Neo4j, FastAPI |
| `ssok-backend-internal` | 172.21.0.0/16 | **true** | false | FastAPI, Ollama |

- 컨테이너 IP는 배포 당시 실측값이며 고정 IP가 아니다. 재생성 시 바뀔 수 있다.
- DB 호스트 포트는 R3D 번들 compose의 고정값이며 루프백(`127.0.0.1`)에만 열려 복원 래퍼·검증 도구가 사용한다.
- 네트워크 연결 구성은 [`deploy/backend/compose.deploy.yaml`](../../deploy/backend/compose.deploy.yaml)과 같다: fastapi `[edge, internal, r3d]`, django `[edge]`, ollama `[internal]`.

### 3.3 요청 흐름과 네트워크 경계

```mermaid
flowchart LR
    U["평가자 브라우저"] -->|"HTTPS + Basic Auth"| C["Caddy<br/>ssok-web-caddy-1"]

    subgraph EDGE["ssok-edge 172.18.0.0/16"]
        C
        D["Django SSR :8001"]
        F["FastAPI :8000"]
    end

    subgraph INT["ssok-backend-internal 172.21.0.0/16 (internal)"]
        O["Ollama :11434<br/>qwen3-embedding:0.6b"]
    end

    subgraph DB["issue105-r3d-verify_default 172.19.0.0/16"]
        Q["Qdrant :6333"]
        N["Neo4j :7687"]
    end

    C -->|"/api/*"| F
    C -->|"/policies/*"| D
    C -->|"/ssr-static/* · React (파일)"| S["/srv/ssr-static · /srv/react (ro)"]
    D -->|"GET /api/policies"| F
    F -->|"질의 임베딩"| O
    F -->|"벡터 검색"| Q
    F -->|"그래프 조회"| N
    F -->|"답변 생성 (HTTPS)"| AI["OpenAI API<br/>gpt-5.4-mini"]
```

- Caddy 라우팅 (**구성 파일 확인**, A 담당 `deploy/Caddyfile` `42a1790`, 이후 `dev` `be881a4`에 같은 내용으로 병합): `/health`·`/docs`·`/docs/*`·`/redoc`·`/openapi.json`을 `basic_auth`보다 앞에서 404로 응답하도록 설정되어 있고, 그 밖의 경로는 Basic Auth 뒤에서 `/api/*` → `fastapi:8000`, `/policies/*` → `django:8001`, `/ssr-static/*` → `/srv/ssr-static`, 나머지 → `/srv/react`로 처리한다. 실제 HTTP 실측 범위는 §9.2에 따로 적는다.
- FastAPI 앱 자체는 `/docs`·`/openapi.json`을 끄지 않았다([backend/api/main.py](../../backend/api/main.py)). 외부 404는 Caddy 라우팅의 결과다.
- **외부 송신 경로:** FastAPI는 `ssok-edge`·R3D DB·`ssok-backend-internal` 3개 네트워크에 연결되어 있고 이 중 `ssok-edge`와 R3D DB 네트워크는 Internal=false다. 외부 송신 가능한 네트워크에 연결된 상태에서 실제 OpenAI 호출에 성공했다. **어느 인터페이스·기본 게이트웨이로 나가는지는 검사하지 않았다.** 다이어그램의 OpenAI 화살표는 논리적 호출 관계이며 송신 네트워크를 뜻하지 않는다.
- Ollama는 `internal: true` 네트워크에만 연결되어 있다. Ollama의 외부 송신 차단은 §8에서 검사한 IP·DNS·TCP 경로 범위의 결과다.

## 4. 배포 기준 커밋과 데이터 릴리스

두 커밋은 역할이 다르다. **서비스 코드는 배포 커밋, DB 데이터는 데이터 원본 커밋**에서 온다.

| 구분 | 값 |
|---|---|
| 서비스 배포 커밋 | `3f4cf50e88dda2636d97c6461dcebebe76c8269f` (PR #214 merge, 부모 `5a725f9`·`ef98b7b`) |
| 백엔드 이미지 태그 | `213-3f4cf50` |
| 데이터 릴리스 번들 | `rag-final-v140-r3` / `rag-final-v140-r3-57d90f23308a.zip` (39,225,228 bytes) |
| ZIP SHA-256 | `cfa1001de5c193e199ed3fc93e086e9589a020b94bd2c59b85fd949a281e0d1a` |
| 데이터 원본 커밋 | `57d90f23308a9106addf58902bdfb64e9a99e1a4` (번들 소스. 복원 래퍼·본체는 이 소스로 실행) |
| Manifest SHA-256 | `b31307223f7334ffb7588d55670318d07d36e3fc18a78f62e8c961fdad04f3da` |

- 복원은 번들 안 소스(`57d90f2`)의 `scripts/restore_r3_isolated.py`로 실행한다. 현재 `dev`의 `scripts/restore_profiles_v140.py`는 번들 소스와 달라 래퍼의 소스 동일성 검사를 통과하지 못하기 때문이다([R3D Ubuntu 복원 Runbook](ISSUE213_R3D_UBUNTU_RESTORE_RUNBOOK.md)).
- 작성 시점 로컬 `feature/213-aws-backend-deployment` HEAD(`ef98b7b`)와 `3f4cf50`은 `deploy/`·`backend/`·`docs/development/ISSUE213_*` 내용이 같다(`git diff --stat` 차이 0).

## 5. AWS 배포 실행 순서

| # | 단계 | 담당 | 결과 |
|---|---|---|---|
| 1 | 기본 AWS 환경 구축(인스턴스·Docker·`ssok-edge`·`/opt/ssok`·uv·Python 3.13.15)과 Caddy 기동 | A (환경 일부 B) | Caddy는 이후 단계 내내 실행 중 |
| 2 | R3D 번들 전송·SHA-256 대조·안전 압축 해제, Ubuntu 사전 점검, Write Freeze → Preflight → Apply(승인 1회) → Verify-only → Freeze 해제 | A·B | `00-extract.json`·`00-ubuntu-preflight.txt` 보관, 6/6 · 27/27 · 20/20 PASS |
| 3 | FastAPI·Django 이미지 빌드 | B | 각 약 55초 |
| 4 | Ollama 모델 다운로드, Ollama 운영 컨테이너 기동 | B | 모델 digest 기록값 일치 |
| 5 | G1 사전 검사 | B | 16/16 PASS |
| 6 | FastAPI·Django 기동 | B | 백엔드 3개 healthy |
| 7 | Readiness, G1 추가 검사 | B | 5/5, G1 최초 전체 40/40 PASS |
| 8 | Django 정적 파일 내보내기, 실행 중인 Caddy에 반영 확인 | B | 종료 코드 0, SHA-256 일치, Caddy 재시작 없음 |
| 9 | 내부 HTTP·SSR·HTTPS·브라우저 통합 검사 | A·B | §9 |
| 10 | OpenAI API 키 등록, FastAPI 단독 재생성 | B | 나머지 서비스·DB 유지 |
| 11 | Readiness 재검증, 실제 브라우저 E2E | A·B | 5/5, AI 답변 생성 |
| 12 | 네트워크 회귀 검사, 비밀값 노출 검사 | B | 7/7, 3/3 PASS |
| 13 | 배포 후 DB Verify-only, 보고서 보존 | B | 20/20 PASS, 체크섬 OK |

- React 빌드·배포는 A 담당이며, 위 단계들과의 정확한 시간 순서는 제공 자료로 확인하지 않아 표에 넣지 않았다.
- G1 사전 검사 16과 최초 전체 40의 관계: 40/40은 사전 검사 16을 포함한 최초 검사 전체다(§8.2).

## 6. R3D 복원 및 무결성 검사

### 6.1 Write Freeze

| 이벤트 | UTC | KST (UTC+9) |
|---|---|---|
| Write Freeze 시작 | 06:18:02 | 15:18:02 |
| Apply 승인 | 06:22:31 | 15:22:31 |
| Write Freeze 해제 | 06:29:41 | 15:29:41 |

Freeze 기간 7분 39초. 기록은 서버의 `write-freeze-record.md`. 복원·검증 중 기존 DB 볼륨 삭제나 Apply 재실행은 하지 않았다.

**안전장치 작동 사례:** 복원 과정에서 이미 있는 Verify-only 보고서를 다시 만들거나 체크섬 파일을 덮어쓰려는 실행이 있었고, 안전장치에 의해 중단됐다(제공된 실행 기록 기준. 어느 도구의 어느 검사가 막았는지는 이 문서에서 다시 확인하지 않음). 이후 기존 보고서의 SHA-256은 모두 일치했다. 증거 파일 보호와 중복 실행 방지 장치가 실제로 동작한 사례다.

### 6.2 단계별 결과

| 단계 | 결과 | 비고 |
|---|---|---|
| Preflight | 6/6 PASS | 빈 서버·고정 이미지·루프백 바인딩 등 래퍼 사전 검사 |
| Apply | 27/27 PASS | 승인 1회. `partial_publish=false` |
| Verify-only (복원 직후) | 20/20 PASS | DB writes 0, embedding_calls 0 |
| Verify-only (배포·실서비스 실행 후) | 20/20 PASS | `04-backend-verify-only.json` |

### 6.3 데이터 수량

| 항목 | 값 |
|---|---:|
| 정책 | 249 |
| 문서 | 273 |
| 릴리스 청크 | 672 |
| Neo4j 노드 / 관계 | 1,147 / 2,702 |
| `requires_condition` 관계 | 211 |
| Qdrant Point B2 / B3 / 합계 | 1,249 / 1,338 / 2,587 |

### 6.4 Cross-DB 검사

Point마다 7개 항목(`point_id`, `chunk_id_document`, `policy_exists`, `document_exists`, `supported_by`, `document_policy_id`, `content_hash`)을 Neo4j와 대조한다. **18,109는 고유 데이터 건수가 아니라 Point 수 × 7 항목의 검사 횟수**다.

| 컬렉션 | 계산 | 결과 |
|---|---|---|
| B2 | 1,249 × 7 = 8,743 | PASS |
| B3 | 1,338 × 7 = 9,366 | PASS |
| 합계 | 8,743 + 9,366 = **18,109** | MISSING 0 · MISMATCH 0 · NOT_TESTED 0 |

추가 확인(래퍼 보고서 기준): 전체 벡터·보호 Payload 불변, 전체 그래프 속성 검증, B2·B3 Payload keyword 인덱스 각 8개, Alias 매핑 정상.

### 6.5 Fingerprint

| 시점 | Fingerprint |
|---|---|
| 복원 직후 Verify-only | `25f5060c1e1a36c92e990e3e18f45ab6c2e8fab5f72ea7ab8b86e14bfb557064` |
| 배포·서비스 실행 후 Verify-only | `25f5060c1e1a36c92e990e3e18f45ab6c2e8fab5f72ea7ab8b86e14bfb557064` (동일) |

- 최초 Apply 전 **빈 서버**의 fingerprint(Apply 승인에 쓰는 값)와 위 **복원 후** fingerprint는 다른 값이다. 위 표는 복원 후 값끼리의 비교다.
**DB 컨테이너 메타데이터 (AWS 보고서 기준, 복원 직후와 배포 후 검사에서 동일):**

| 컨테이너 | 컨테이너 ID | started_at (UTC) |
|---|---|---|
| Qdrant | `dc2fffbede0688718ed5c03945f4c68329e3a53fa0bfe94afbbfc60380a78e01` | `2026-12-02T06:18:11.836455737Z` (KST 15:18:11) |
| Neo4j | `5060b263dff759c0e6f19f9a441c86610245064f4f20380f73788e3de2aaf7a4` | `2026-12-02T06:18:12.081880721Z` (KST 15:18:12) |

검사 시점의 Docker 메타데이터에서 DB 재생성·재기동 흔적은 발견되지 않았다(같은 컨테이너 ID·시작 시각·볼륨).

**무결성 판단 근거 (종합):**

1. 복원 직후·배포 후 Verify-only 각각 20/20 PASS
2. Fingerprint 동일
3. B2·B3 벡터와 보호 Payload digest 일치
4. Neo4j 전체 그래프 속성 검증
5. Cross-DB 18,109회 검사 PASS
6. 같은 DB 컨테이너 ID·시작 시각·볼륨 유지

위 근거로 **검사 범위에서** 배포 전후 데이터 무결성이 유지된 것으로 판단한다. fingerprint 일치 하나만으로 전체 DB 불변을 단정하지 않으며, 두 검사 사이의 모든 일시적 데이터 변경이나 무단 접근이 절대 없었다고 단정하지도 않는다.

참고: fingerprint에는 DB 시작 시각도 반영되어 DB를 재기동하면 내용이 같아도 값이 바뀐다(로컬 검증 4·6단계 사례, 배포 Runbook §7). 재기동 후에는 fingerprint 일치가 아니라 Verify-only 검사기 PASS와 세부 검증으로 판단한다(§16).

## 7. 컨테이너 빌드 및 운영 검증

### 7.1 이미지

| 항목 | FastAPI | Django |
|---|---|---|
| 이미지 | `ssok-fastapi:213-3f4cf50` | `ssok-django:213-3f4cf50` |
| AWS 빌드 시간 | 약 55.2초 | 약 55.3초 |
| 크기 | 약 426MB | 약 263MB |
| 베이스 | `python:3.13.15-slim-trixie` (digest 고정) | 같음 |
| 실행 사용자 | UID/GID 10001 (`ssok`) | UID/GID 10001 |
| 서버 | uvicorn worker 1, `0.0.0.0:8000` | gunicorn gthread 2 workers × 4 threads, `0.0.0.0:8001`, `--timeout 30`, `--no-control-socket` |
| 컨테이너 제한 | `mem_limit` 1536m, `cap_drop: ALL`, `no-new-privileges` | `mem_limit` 512m, `cap_drop: ALL`, `no-new-privileges` |
| 빌드 중 자체 점검 | `.env` 없음, 앱 import, 품질 플래그 applied, 정책 ≥ 1건 | `.env` 없음, `DEBUG=false` check, 정적 파일 해시, 404 화면 |

근거: [`fastapi.Dockerfile`](../../deploy/backend/fastapi.Dockerfile), [`django.Dockerfile`](../../deploy/backend/django.Dockerfile), [`compose.deploy.yaml`](../../deploy/backend/compose.deploy.yaml).

### 7.2 Ollama와 임베딩 모델

| 항목 | 값 | 출처 |
|---|---|---|
| Ollama | 0.40.19 (digest 고정), `mem_limit` 3g, cpus 2 | compose 설정 |
| 모델 | `qwen3-embedding:0.6b`, ID `ac6da0dfba84`, 다운로드 639MB, 1024차원 | AWS 실측 |
| 실행 | CPU, context 4096 | AWS 실측(실행 상태 조회값). 저장소 설정에서 context 값을 지정하지 않았다 |
| Keepalive·동시성 | `OLLAMA_KEEP_ALIVE=24h`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1` | compose 설정 |
| 로딩 후 메모리 | 약 1.2GiB | AWS 실측(§12) |

- `readiness_check.py`는 설치된 모델 digest가 기록값 `ac6da0dfba84a81f…`(R2 검색 검증·ISSUE105 §5.9.5 기록)과 같은지 확인한다. 모델 ID `ac6da0dfba84`는 이 digest의 앞 12자리다.
- **과거 B2 벡터를 만든 시점의 모델 digest는 기록되지 않았다.** 따라서 "검색 검증 기록과 같은 모델"까지만 말할 수 있고, 최초 B2 벡터 생성 모델과 digest가 완전히 같다고 단정하지 않는다.

## 8. G1 네트워크 격리 및 회귀 검사

### 8.1 배경

로컬 Docker Desktop 29.6.2(iptables)에서는 `ssok-edge`의 컨테이너가 R3D DB 컨테이너 IP로 직접 연결됐다(로컬 FAIL). 팀장 독립 검증에서도 같은 현상이 재현됐다([로컬 검증 기록 §3](ISSUE213_LOCAL_VALIDATION_20261202.md)).

### 8.2 AWS 결과

**최초 검사 (사전 검사 16 포함):**

| 검사 묶음 | 결과 |
|---|---:|
| Edge → DB(Qdrant·Neo4j)·Ollama DNS·IP 접근 차단 | 6/6 |
| 호스트 포트 우회 차단 | 8/8 |
| 정상 호스트 DB 연결(루프백 포트) | 2/2 |
| Django 격리 | 11/11 |
| FastAPI 정상 서비스 연결 | 4/4 |
| Ollama 격리 | 9/9 |
| **최초 검사 소계** | **40/40 PASS** |

**FastAPI 재생성(OpenAI 키 등록) 후 TCP 회귀 검사:**

| 출발 → 대상 | 기대 | 결과 |
|---|---|---|
| Django → FastAPI (DNS `fastapi`) | 허용 | PASS |
| Django → FastAPI edge IP | 허용 | PASS |
| Django → FastAPI internal IP | 차단 | PASS |
| Django → FastAPI DB 네트워크 IP | 차단 | PASS (**최초 40개에 없던 추가 항목**) |
| Django → Qdrant IP | 차단 | PASS |
| Django → Neo4j IP | 차단 | PASS |
| Django → Ollama IP | 차단 | PASS |
| **소계** | | **7/7 PASS** |

- **검사 실행 합계 47/47 PASS.** 47은 기존 검사의 재실행과 추가 검사 경로(FastAPI DB 네트워크 IP)를 포함한 **실행 횟수**이며, 서로 다른 47개 검사 항목이 아니다.
- 재생성 후 FastAPI가 같은 네트워크·IP를 유지하고 호스트 포트를 게시하지 않는다는 확인은 위 TCP 회귀 7개와 **별도의 구성 확인**이다(47에 포함하지 않음).
- AWS의 Docker Firewall Backend는 iptables다. `DOCKER-USER`에 사용자 규칙을 **추가하지 않았다.** 기존 구성에서 차단이 확인되어 방화벽 규칙을 바꾸지 않았다.
- 로컬과 AWS의 결과가 다른 정확한 원인(어느 iptables 규칙이 각 패킷을 막았는지)은 추적하지 않았다.
- Docker 네트워크의 IPv6 비활성은 확인했다. 호스트 전체 IPv6 외부 접근과 모든 네트워크 공격 경로는 검증하지 않았다.
- Docker 엔진 업그레이드나 네트워크 재생성 뒤에는 결과가 달라질 수 있으므로 같은 검사를 다시 실행한다.

## 9. Readiness 및 실제 서비스 통합

### 9.1 Readiness

[`readiness_check.py`](../../deploy/backend/readiness_check.py)는 FastAPI 컨테이너 안에서 **별도 프로세스**로 db → ollama → model(digest) → embed → search 5단계를 확인한다. LLM은 호출하지 않는다.

| 단계 | 최초 | OpenAI 키 반영·FastAPI 재생성 후 |
|---|---|---|
| db | PASS | PASS |
| ollama | PASS | PASS |
| model | PASS | PASS |
| embed | PASS, 1024차원, 2.0초 | PASS, 0.1초 |
| search | PASS, 정책 1건, 1.24초 | PASS, 0.19초 |
| 합계 | 5/5 | 5/5 |

- 실제 API 서버 상태: `GET /health` → 200, `status=ok`, `ready=true`(내부 확인. 외부에서는 Caddy가 404).
- 둘은 다른 것을 본다. Readiness는 별도 프로세스의 검색 경로 확인이고, `/health`의 `ready`는 서버 프로세스가 실제 검색에 한 번 이상 성공했는지(`search_ready`)를 나타낸다([backend/api/main.py](../../backend/api/main.py)).
- 시간 값은 각 1회 측정이다. 평균·p95·동시 부하 성능으로 일반화하지 않는다. 최초 embed 2.0초는 모델 첫 로딩이 포함된 값으로 보인다(분리 측정은 하지 않음).

### 9.2 HTTPS·인증·라우팅

| 요청 | 비인증 | 인증 후 |
|---|---|---|
| `/` | 401 | 200 `text/html` |
| `/api/policies` | 401 | 200 `application/json` |
| `/policies/POL_YC_009/` | — | 200 `text/html` |
| `/ssr-static/policies/detail.css` | 401 | 200 `text/css` |
| `/ssr-static/policies/detail.js` | — | 200 `text/javascript` |
| `/health`, `/docs`, `/redoc`, `/openapi.json` | 미검사 | 404 |

- 내부 관리 경로는 평가자 인증정보를 포함한 `curl -u` 요청으로만 실측했다. Caddyfile이 이 경로를 인증 전에 404로 처리하도록 설정된 것은 구성 파일 확인 사실이며(§3.3), 비인증 요청의 404는 실측하지 않았다.

### 9.3 내부 연동

| 확인 | 결과 |
|---|---|
| Django → FastAPI `GET /api/policies` | 200, 정책 249건, 지역 18개, 카테고리 5개 |
| Django SSR `POL_YC_009` | 200, HTML 응답, CSS·JS 참조 포함 |
| 외부 PC 브라우저 | 로그인, 서비스 화면 표시, 실제 질문 → AI 답변 생성 (§11) |

프론트엔드 전체 기능에 대한 포괄적 QA는 하지 않았다.

## 10. Django 정적 파일 배포

| 항목 | 값 |
|---|---|
| 도구 | [`export_ssr_static.sh`](../../deploy/backend/export_ssr_static.sh) |
| 원본 이미지 | `ssok-django:213-3f4cf50` |
| 호스트 경로 → Caddy | `/opt/ssok/deploy/ssr-static` → `/srv/ssr-static` (RW=false) |
| 파일 | `policies/detail.css` 약 6.9KB, `policies/detail.js` 약 1.3KB |
| 결과 | 종료 코드 0, 2개 파일 SHA-256이 이미지 원본과 일치 |
| `detail.css` SHA-256 | `046892df34bcfe4b6960eb09ed65799fe36b821ed814cbed6badeff7b6ce4138` |

- 이미지 → AWS 호스트 → Caddy 컨테이너 → 인증된 HTTPS 응답까지 `detail.css` SHA-256이 같았다.
- 스크립트는 대상 폴더 자체를 바꾸지 않고 폴더 안의 파일을 갱신한다. Linux bind mount에서 Caddy 재시작 없이 반영됨을 확인했다(로컬 검증 기록 §7의 미확인 항목이 AWS에서 해소됨).
- 완전한 원자적 배포나 모든 장애 시나리오의 롤백 성공은 확인하지 않았다. 스크립트는 갱신 전 내용을 `.ssr-static.prev`에 백업한다.

## 11. OpenAI 연동 및 비용 보호

### 11.1 코드에 구현된 보호 ([backend/llm/generator.py](../../backend/llm/generator.py))

| 설정 | 값 | 의미 |
|---|---|---|
| `DEFAULT_MODEL` | `gpt-5.4-mini` (`LLM_MODEL`로 변경 가능) | 운영 모델 |
| `DEFAULT_MAX_OUTPUT_TOKENS` | 1000 (`LLM_MAX_OUTPUT_TOKENS`) | 응답 1회의 출력 토큰 상한 |
| `DEFAULT_TIMEOUT_SECONDS` | 25.0 (`LLM_TIMEOUT_SECONDS`) | 호출 1회 제한 시간. 요청 전체 마감 55초([backend/core/deadline.py](../../backend/core/deadline.py)) 안에서만 호출 |
| `SDK_MAX_RETRIES` | 0 | OpenAI SDK 자동 재시도 끔 |
| `TRANSIENT_RETRIES` | **1** | 연결 실패·공급자 5xx일 때만 앱이 1번 더 보냄(마감 안에 들어올 때만) |
| 429 | 재시도 없음 → `LLMRateLimitedError` (503 `LLM_RATE_LIMITED`) | |
| 시간 초과 | 재시도 없음 → `LLMTimeoutError` | |

- **SDK 재시도 0은 "질문당 OpenAI 호출 최대 1회"가 아니다.** 연결 실패·5xx에서는 질문 1건에 최대 2회 호출될 수 있다. 정상 경로에서 Pipeline은 질문당 생성 함수를 1번 호출한다([backend/rag/pipeline.py](../../backend/rag/pipeline.py)).
- **출력 1000토큰은 호출 1회당 상한이다.** 재시도가 일어나면 질문 1건의 토큰·비용은 그만큼 늘 수 있다. 입력 토큰(근거 문맥)은 이 상한과 별개다.
- 앱 자체의 사용자별·전체 요청 수 제한(Rate Limiting)은 없다.
- **동시 처리 범위 (코드 확인):** `/api/ask`는 동기 함수(`def ask`)라 uvicorn worker 1개의 스레드 풀에서 실행된다. `search_lock`은 **검색 호출(`search_policy_context`)만** 직렬화한다([backend/api/main.py](../../backend/api/main.py)). Checker와 LLM 호출은 잠금 밖이므로 여러 질문이 동시에 들어오면 **OpenAI 호출도 동시에 나갈 수 있다.** 앱에 LLM 동시 호출 수를 제한하는 별도 장치는 없다. 스레드 풀 크기는 라이브러리 기본값이며 이 배포에서 따로 설정·측정하지 않았다.

### 11.2 제한 시연 운영 정책 (G5)

| 항목 | 내용 |
|---|---|
| OpenAI 프로젝트 | `SSOK-DEMO` 전용 |
| 지출 한도 | 월 $5, Hard Limit 활성, 알림 50%·80%·100% |
| 허용 모델 | `gpt-5.4-mini`만 |
| API 키 | 시연 전용 발급, 만료일 설정, 시연 종료 후 폐기 예정 |
| 접근 제한 | Caddy Basic Auth 유지 (팀원·평가자만) |
| `/api/ask` 상태 | **임시 차단하지 않았다.** 기존 Caddy Basic Auth 뒤에서 활성화 |
| 앱 Rate Limiting·Redis·Caddy 추가 모듈 | 하루 규모 제한 시연 목적상 **추가 개발하지 않기로 선택** |

- **근거의 성격:** 위 OpenAI 프로젝트·한도·알림·모델 제한·키 만료 설정은 OpenAI 콘솔에서의 사용자 설정 완료 보고를 근거로 한다. 이 문서 작성 과정에서 콘솔을 직접 확인하지 않았다.
- **Runbook 대비 완화 사항:** [배포 Runbook §0](ISSUE213_BACKEND_DEPLOY_RUNBOOK.md#0-외부-공개-전-필수-조건) G5는 "LLM 비용 상한·요청 제한 팀 결정 전 `/api/ask` 비공개"였다. 이번 배포는 앱 요청 제한 없이 Basic Auth와 OpenAI 프로젝트 한도로 `/api/ask`를 열었다. **팀 공식 예외 승인 여부는 확인되지 않았다.**
- 지출 한도는 사용량 집계 지연 때문에 정확히 $5에서 차단된다고 보장하지 않는다. Hard Limit 도달 차단 시험은 하지 않았다. 실제 사용량·과금액은 아직 확인하지 않았다.

### 11.3 키 등록과 실제 E2E

- 키는 `/opt/ssok/secrets/backend.env`(권한 600)에 값 출력 없이 등록하고 설정 존재만 확인했다.
- FastAPI만 `--force-recreate`로 재생성했다. Django·Ollama·DB는 유지했다. 이후 백엔드 3개 healthy, Readiness 5/5, G1 회귀 7/7.
- 브라우저 질문: "서울에 거주하는 만 27세 미취업 청년인데, 취업 준비에 도움을 받을 수 있는 정부 지원 정책을 알려줘."

| 결과 | 값 |
|---|---|
| `POST /api/ask` | 200 |
| 답변 | 실제 AI 답변 생성 |
| 정책 추천 | 2건 표시 |
| 로그 | "생성 본문의 신청·자격 안내를 구조화된 정책 정보에 맞춰 바꿨습니다." |

- 위 로그는 Pipeline이 LLM 본문의 신청·자격 안내를 Checker 판정·구조화된 정책 정보에 맞춰 고쳤다는 뜻이다(내용은 로그에 남기지 않음). 오류가 아니라 설계된 후처리다.
- **추가 검토 필요:** 자연어 질문 속 조건(서울, 27세, 미취업)과 화면에서 별도로 전달되는 구조화된 프로필의 차이, 지역 관련 추천 적합성. 원인은 확정하지 않았다. 배포 성공과 추천 품질의 완전성은 별개다.

## 12. 서버 자원 실측

`docker stats` 단일 시점 값이다. Ollama의 GiB 값은 Docker 출력에서 반올림된 값이며 합계 계산 시 1GiB = 1,024MiB로 환산했다.

| 서비스 | 최초 기동 | 모델 로딩 후 | E2E 이후 |
|---|---:|---:|---:|
| FastAPI | 44.78 MiB | 45.8 MiB | 124.4 MiB |
| Django | 89.28 MiB | 89.13 MiB | 98.76 MiB |
| Ollama | 112 MiB | 1.2 GiB (≈1,228.8 MiB) | 1.201 GiB (≈1,229.8 MiB) |
| Caddy | 12.91 MiB | 12.91 MiB | 14.67 MiB |
| Qdrant | 86.85 MiB | 87.31 MiB | 86.59 MiB |
| Neo4j | 470.7 MiB | 472.6 MiB | 472.6 MiB |
| **컨테이너 합계 (계산값)** | **816.5 MiB (≈0.80 GiB)** | **≈1,936.6 MiB (≈1.89 GiB)** | **≈2,026.8 MiB (≈1.98 GiB)** |

| 호스트 | 최초 기동 | 모델 로딩 후 |
|---|---|---|
| 사용 메모리 / available | 1.6GiB / 13GiB | 2.8GiB / 12GiB |

- 디스크: 총 309G, 사용 16G, 여유 294G (`df` 표시값). Swap 없음.
- 컨테이너 메모리 설정 상한 합계는 7.25GiB(Caddy 제외)로, 실측과 다른 값이다.
- 이 표는 Peak 메모리, 평균 부하, 동시 접속 최대치, 최소 운영 사양을 의미하지 않는다.
- **OOM 위험은 두 종류로 구분한다.**
  - **컨테이너 cgroup 한도:** 컨테이너가 자기 `mem_limit`(예: Ollama 3g, FastAPI 1536m, Neo4j 1280m)에 가까워지면 먼저 그 cgroup 안에서 메모리 회수가 시도된다. 그래도 필요한 메모리를 확보하지 못하면 **그 cgroup 안의 프로세스**가 OOM으로 종료될 수 있고, 종료된 것이 컨테이너 주 프로세스이면 컨테이너도 종료될 수 있다. 한도 도달이 곧 컨테이너 전체 종료를 뜻하지는 않으며, 호스트에 여유가 있어도 일어날 수 있다. 측정 시점 Ollama는 약 1.2GiB / 3GiB였다(Peak는 측정하지 않음).
  - **호스트 메모리 부족:** 컨테이너 상한 합계(7.25GiB, Caddy 제외)는 호스트 16GB보다 작지만, 빌드·복원 같은 일회성 작업이 겹치면 호스트 전체가 부족해질 수 있다. Swap이 없으면 메모리를 내보낼 곳이 없어 위험이 높아진다. 페이지 캐시 회수 등으로도 필요한 메모리를 확보하지 못하면 커널 OOM이 발생할 수 있으며, 종료 대상 프로세스는 보장되지 않는다.
- DB 컨테이너가 OOM 등으로 강제 종료되면 §16의 Verify-only 절차를 따른다.

## 13. G1~G7 최종 상태표

| # | 조건 | 상태 (2026-12-02 AWS) | 근거 |
|---|---|---|---|
| G1 | edge → DB IP 직접 연결 차단 | **PASS (AWS)** — 로컬 Docker Desktop은 FAIL 유지 | §8, 47/47 |
| G2 | R3D 복원 무결성 | **PASS** | §6 |
| G3 | 백엔드 검색 준비 | **PASS** | §9.1 |
| G4 | 공개 경로 최소화·HTTPS | **PASS (확인한 경로 범위)** | §9.2. Caddy 설정은 A 담당 |
| G5 | LLM 비용 상한·요청 제한 | **제한 시연 예외로 운영 — 팀 공식 승인 미확인** | §11.2 |
| G6 | 보안 검사 범위 | **PASS 아님 — 제한 시연 예외 승인 대기** | §15 |
| G7 | 비밀 파일·비밀값 노출 | **PASS (검사한 범위)** | §15 |

- G1~G4·G7은 **기술 검증 결과**다. G5·G6의 운영 예외 승인과 최종 서비스 공개 승인은 팀 결정 사항이며 이 표의 PASS와 별개로 **미확인**이다. 현재 서비스는 Basic Auth 뒤에서 팀원·평가자에게만 열려 있다.

## 14. 발견 사항과 기술적 판단 근거

| 발견·판단 | 근거 | 결과 |
|---|---|---|
| G1이 로컬 FAIL, AWS PASS | Docker Desktop과 Ubuntu Docker Engine의 bridge 간 전달 동작 차이로 보이나 규칙 단위 원인은 미추적 | AWS에서 `DOCKER-USER` 규칙을 추가하지 않음. 엔진·네트워크 변경 시 재검사 |
| OpenAI 키 반영 시 FastAPI만 재생성 | env는 컨테이너 생성 시 주입됨. 다른 서비스·DB를 건드리지 않아 무결성 위험 최소화 | 같은 네트워크·IP 유지, 회귀 7/7, fingerprint 불변 |
| 앱 Rate Limiting 미구현 | 하루 규모·인증된 소수 사용자 시연. 추가 개발의 회귀 위험 대비 효과가 작다고 판단 | 외부 보호(OpenAI 프로젝트 한도·Basic Auth)에 의존. 팀 승인 필요 |
| 모델 digest 동일성 범위 제한 | B2 벡터 생성 시점 digest 미기록 | "기록값과 같은 모델"로만 표현 |
| 정적 파일 폴더 안 갱신 방식 | bind mount 대상 폴더를 교체하면 컨테이너가 옛 폴더를 볼 수 있음 | AWS에서 Caddy 재시작 없이 반영 확인 |
| Qdrant HTTP API Key 경고 관찰 | 내부 통신이 HTTP라 API 키가 평문으로 전달된다는 클라이언트 경고 | 내부 Docker 네트워크 통신이며 TLS 암호화는 아니다. 기록만 하고 변경하지 않음 |

## 15. 미검증 범위 및 잔여 리스크

### 15.1 확인한 보안 항목 (G7 등)

- Python 운영 의존성 43개 OSV 조회 당시 알려진 취약점 0건(로컬 검증 시점 기준).
- FastAPI·Django non-root(UID 10001), `cap_drop: ALL`, `no-new-privileges`.
- 네트워크 격리·회귀 검사(§8), HTTPS와 평가자 인증(§9.2).
- `/opt/ssok/secrets` 700, `backend.env` 600, `django.env` 600.
- 실제 OpenAI API Key·Qdrant API Key·Neo4j Password 원문이 다음 3곳에 없는지 검사: Git 추적 파일, FastAPI 이미지 메타데이터, FastAPI 컨테이너 로그 → **3/3 PASS**.

### 15.2 위 검사가 보장하지 않는 것

- Git 전체 과거 이력의 비밀값 검사
- Docker 이미지 모든 파일·레이어 검사
- 모든 서비스(Django·Caddy·DB 등)의 비밀값 노출 검사
- 운영 컨테이너 환경 변수는 Docker 관리 권한이 있는 사용자(`docker inspect`)에게 보인다
- **공유 계정 위험:** 서버는 공유 `ubuntu` 계정을 사용하고 이 계정은 `docker` 그룹(사실상 root와 같은 권한)에 속한다. 이 계정에 접속할 수 있는 사람은 파일 권한(600)과 무관하게 컨테이너 환경 변수·비밀 파일을 읽을 수 있다. 잔여 위험으로 기록한다

### 15.3 미실시·미검증

| 항목 | 리스크 |
|---|---|
| AWS OS 전체 취약점 검사 | 알려진 OS 취약점 미파악 |
| Docker 이미지 전체 취약점 검사(Python 베이스 Debian 패키지, Ollama·Qdrant·Neo4j·Caddy) | 동일 |
| 동시 사용자 부하 테스트 | FastAPI worker 1·검색 직렬화 구조에서 동시 질문 시 대기·마감 초과 가능. LLM 호출은 동시에 나갈 수 있어(§11.1) 비용이 한꺼번에 늘 수 있음 |
| AWS 재부팅·실제 장애 후 전체 복구 | 자동 기동 순서·DB 강제 종료 후 무결성 미확인 |
| OpenAI Hard Limit 도달 차단 | 집계 지연 동안 한도 초과 가능 |
| 실제 OpenAI 사용량·과금 | 미확인 |
| 추천 품질(자연어 조건 vs 구조화 프로필, 지역 적합성) | §11.3 |
| 내부 Qdrant 통신 TLS | HTTP 평문 |

## 16. 운영·장애 복구 및 인수인계

근거: [배포 Runbook §3·§7](ISSUE213_BACKEND_DEPLOY_RUNBOOK.md).

```bash
cd /opt/ssok/repo
DC="docker compose -f deploy/backend/compose.deploy.yaml --env-file /opt/ssok/deploy/compose.deploy.env"
```

| 상황 | 조치 |
|---|---|
| SSH 연결 종료 | 서버·컨테이너는 계속 실행된다. 아무것도 하지 않는다 |
| AWS 인스턴스 중지 | 서비스가 멈춘다. 다시 시작하면 아래 "재기동 순서"를 따른다(R3D DB는 자동 시작되지 않음) |
| AWS 인스턴스 삭제 | 디스크(DB 볼륨·`/opt/ssok/r3d/reports/`·비밀 파일)까지 사라진다. **삭제 전에 보고서·필요 데이터의 서버 밖 보관 위치와 삭제 시점을 팀이 합의**한다. 합의 없이 삭제하지 않는다 |
| 상태 확인 | `$DC ps`(3개 healthy), 컨테이너 안 `/health`의 `ready`, `$DC exec -T fastapi python - < deploy/backend/readiness_check.py` |
| 모델 로딩 확인 | `$DC exec ollama ollama ps` (keepalive 24h) |
| FastAPI 환경 변수 변경 | env 파일 수정(값 출력 금지) → `$DC up -d --no-deps --force-recreate fastapi` → healthy·Readiness·G1 회귀 검사 |
| 재기동 순서 (Runbook §7) | Docker 확인 → `docker start issue105-r3d-verify-qdrant-1 issue105-r3d-verify-neo4j-1`(compose up·down 금지) → `$DC up -d` → `$DC ps`(3개 healthy) → Readiness → Caddy(A) HTTPS 확인 |
| 계획된 중지 (Runbook §7.1) | 백엔드 먼저 `$DC stop` → `docker stop -t 60 issue105-r3d-verify-neo4j-1` → `docker stop -t 30 issue105-r3d-verify-qdrant-1` → `docker inspect`로 exit·OOM 확인(정상 0 또는 143, 137은 강제 종료) |
| DB 강제 종료·OOM·exit 137 발생 | ① 종료 원인 확인(`docker inspect`의 exit·OOMKilled, 로그) ② **백엔드가 실행 중이면 `$DC stop`으로 중지**해 DB 검증 전에 서비스 요청이 들어오지 않게 한다. 백엔드 3개는 `restart: unless-stopped`라 재부팅·Docker 재시작 뒤 DB보다 먼저 자동으로 떠 있을 수 있다 ③ 기존 DB 컨테이너를 `docker start`로 기동하고 정상 상태 확인(재생성 금지) ④ **새 보고서 파일명**으로 Verify-only 실행 ⑤ 보고서 검사기 PASS와 데이터 건수·벡터·Payload·그래프·Cross-DB 세부 검증 확인 ⑥ fingerprint가 바뀌었으면 DB 시작 시각 변경 등 원인을 구분해 기록(재기동 후에는 바뀌는 것이 정상이므로 기존 값과의 일치를 요구하지 않음) ⑦ 검증 PASS 후에 `$DC up -d` → Readiness → HTTPS 확인. 기존 DB 컨테이너·볼륨·보고서는 유지하고 **Apply는 재실행하지 않는다** |
| 금지 | DB 볼륨 삭제, `docker compose down -v`, `prune`, Apply 재실행, 보고서 수정·삭제, 운영 env로 `$DC config` 출력 모드 |
| Caddy·React | A 담당. 라우팅·인증 변경 시 B와 G1·§9.2 경로를 함께 재확인 |
| 시연 종료 후 | 시연 전용 API 키 폐기, OpenAI 사용량 확인, 인스턴스 운영 종료 시점·데이터 보관 여부 팀 협의 |

실제 AWS 재부팅 복구 테스트는 하지 않았다.

## 17. 검증 증거 및 보고서 경로

AWS 서버 `/opt/ssok/r3d/reports/` (이 문서 작성 중 로컬로 가져와 읽지 않음):

| 파일 | 내용 | 권한 |
|---|---|---|
| `00-extract.json` | 안전 압축 해제 결과 | 444 |
| `00-ubuntu-preflight.txt` | Ubuntu 사전 점검 출력 | 444 |
| `01-preflight.json` | 래퍼 Preflight 6/6 | 444 |
| `02-apply.json` | Apply 27/27 | 444 |
| `03-verify-only.json` | 복원 직후 Verify-only 20/20 | 444 |
| `04-backend-verify-only.json` | 서비스 실행 후 Verify-only 20/20 | 444 |
| `reports.sha256` | 기존 보고서 5개 체크섬 | 444 |
| `04-backend-verify-only.sha256` | 신규 보고서 체크섬 | 444 |
| `write-freeze-record.md` | Write Freeze 기록 | 664 |

- 기존 보고서 5개와 신규 1개의 SHA-256 검사 모두 OK, 보관 단계 종료 코드 0.
- 권한 444는 일반 쓰기를 막는 것일 뿐, 변경 불가능한 WORM 저장소 보관을 뜻하지 않는다. 서버 밖 사본 보관 위치는 팀 결정 사항이다.
- 그 밖의 증거(Readiness·G1·HTTP 응답·`docker stats`)는 서버 터미널 출력이며 별도 파일로 보관하지 않았다.

## 18. 최종 결론

AWS 백엔드 배포 및 실제 서비스 E2E 검증은 성공했다. 검사 범위에서 배포 전후 R3D 데이터 무결성이 유지됨을 확인했다(Verify-only 20/20 두 차례, fingerprint·DB 컨테이너 ID·시작 시각 동일, Cross-DB 18,109회 검사 오류 0). 로컬에서 FAIL이던 G1 네트워크 격리는 AWS에서 47/47 검사 실행으로 통과했다.

단, 보안 검사 미실시 범위(OS·이미지 취약점, 부하·재부팅 복구), 제한 시연 운영 조건(G5 앱 요청 제한 없음, G6 검사 범위)에 대한 팀 공식 예외 승인, 실제 OpenAI 사용량 확인은 남아 있다. 기능 배포의 성공은 이 승인들이나 최종 서비스 공개 승인을 대신하지 않는다.
