# Issue #213 백엔드 배포 Runbook (FastAPI · Django · Ollama) — 초안

> 상태 (2026-12-02): **로컬 검증 완료, AWS 기능 배포·E2E 검증 완료(배포 커밋 `3f4cf50`). 운영 승인은 미확인.**
> 로컬(Docker Desktop) 결과는 [로컬 검증 기록](ISSUE213_LOCAL_VALIDATION_20261202.md), AWS 결과(R3D 복원, 백엔드 실행, G1 네트워크 검사, HTTPS·Basic Auth 뒤 실제 E2E)는
> [AWS 배포 검증 기록](ISSUE213_AWS_DEPLOY_VALIDATION_20261202.md)에 있다. 서비스는 2026-12-04 제한 시연을 위해 Basic Auth 뒤에서 팀원·평가자에게만 열려 있다.
> 기능 배포 성공은 G5·G6 제한 시연 예외의 팀 공식 승인이나 최종 서비스 공개 승인을 뜻하지 않으며, 두 승인 모두 **미확인**이다(§0).
> R3D DB 복원은 [ISSUE105 R3 Runbook](ISSUE105_R3_RUNBOOK.md)을 따르며 이 문서는 복원 절차·안전장치를 바꾸지 않는다.

## 0. 외부 공개 전 필수 조건

Caddy로 80/443을 외부에 열기 전에 아래 조건을 **모두** 충족하고 기록한다. 하나라도 미충족이면 공개하지 않는다(서버 내부 확인만 진행).

| # | 조건 | 상태 (2026-12-02, 세부 근거는 [AWS 배포 검증 기록](ISSUE213_AWS_DEPLOY_VALIDATION_20261202.md)) | 확인 방법·담당 |
|---|---|---|---|
| G1 | **edge 쪽에서 DB로의 IP 직접 연결 차단** | **로컬 FAIL 유지** — Docker Desktop 29.6.2(iptables)에서 `ssok-edge` → R3D bridge IP(Qdrant·Neo4j) 연결됨, 팀장 독립 검증(`d68b696`)에서도 재현. **AWS PASS** — 최초 40/40, FastAPI 재생성 후 회귀 7/7(Firewall Backend iptables, `DOCKER-USER` 사용자 규칙 추가 없음). AWS 기록 §8 | AWS에서 §3.1 점검 재실행 → 닿으면 방화벽 backend 확인 후 규칙 적용(아래) → 재점검 결과 "불가" 기록. Docker 엔진·네트워크 변경 시 재점검. A+B |
| G2 | R3D 복원 무결성 | **AWS PASS** — 복원 직후·배포 후 Verify-only 각각 20/20, Cross-DB 18,109회 검사 PASS. AWS 기록 §6 | Ubuntu 복원 Runbook 단계 6~10, 검사기 3종 PASS. B |
| G3 | 백엔드 검색 준비 | **AWS PASS** — Readiness 5/5 두 차례, 실제 FastAPI `ready=true`. AWS 기록 §9.1 | readiness 5단계 PASS(§3). B |
| G4 | 공개 경로 최소화 | **AWS PASS(확인한 범위)** — HTTPS·Basic Auth, API·SSR·정적 파일·브라우저 E2E, 인증 후 내부 관리 경로 404. 비인증 내부 경로 404는 미실측. AWS 기록 §9.2 | Caddy가 `/api/*`·`/policies/*`·`/ssr-static/*`·React만 제공, `/health`·`/docs`·`/openapi.json` 외부 404, HTTPS. A+B |
| G5 | LLM 비용 상한·요청 제한 | **팀 미결정**(PRD §13). **제한 시연 운영 완화 적용 중, 팀 공식 승인 미확인** — `/api/ask`를 Basic Auth 뒤에서 활성화, 전용 OpenAI 프로젝트, 사용자 설정 보고 기준 월 $5 Hard Limit·모델 제한·키 만료일. 앱 자체 Rate Limiting 없음. Hard Limit 차단 시험·실제 사용량 확인 미실시. AWS 기록 §11 | **원칙:** 결정 전에는 `/api/ask`를 공개하지 않는다. 위 완화는 이 원칙의 제한 시연 예외이며 원칙을 대체하지 않는다. 팀 |
| G6 | 보안 검사 범위 확인 | **PASS 아님 — 제한 시연 예외 승인 대기.** Python 의존성 OSV 검사(아래 표)만 실시, OS·이미지 취약점 검사 미실시 | 이미지 OS 패키지 검사 여부를 팀이 결정. 팀 |
| G7 | 비밀 파일 | **AWS PASS(검사한 범위)** — secrets 700, `backend.env`·`django.env` 600, 지정 비밀값 3종의 Git 추적 파일·FastAPI 이미지 메타데이터·FastAPI 로그 노출 검사 3/3. 검사 범위 밖 항목은 AWS 기록 §15 | `/opt/ssok/secrets` 700, `*.env` 600, 저장소·이미지·로그에 값 없음. B |

> 최종 서비스 공개 승인과 G5·G6 예외 승인은 **미확인**이다. 위 PASS는 기술 검증 결과이며 운영 승인을 뜻하지 않는다.

**G1 방화벽 확인·적용 순서 (AWS, A 담당 협의 후. 로컬 Docker 방화벽은 바꾸지 않는다)**

```bash
docker info 2>/dev/null | grep -i 'Firewall Backend'                # iptables 또는 nftables
sudo iptables -S DOCKER-USER 2>/dev/null; sudo nft list ruleset 2>/dev/null | grep -n -i docker | head
docker network inspect ssok-edge issue105-r3d-verify_default --format '{{.Name}} {{range .IPAM.Config}}{{.Subnet}}{{end}}'
```

- iptables backend면 `DOCKER-USER` 체인에 "`ssok-edge` 서브넷 → R3D 서브넷 DROP"을 둔다. nftables backend면 Docker 문서의 nftables 사용자 규칙 방식으로 같은 의미의 규칙을 둔다(규칙 문법은 서버에서 확인 후 A 담당자와 확정, 이 문서에 미리 고정하지 않음).
- FastAPI의 DB 연결은 FastAPI 자신의 R3D 네트워크 주소에서 나가므로 이 규칙의 대상이 아니다. 적용 후 readiness `db` PASS와 §3.1 "불가"를 함께 확인한다.
- R3D compose(네트워크를 `internal`로 바꾸기 등)는 바꾸지 않는다.

**보안 검사 범위 (G6)**

| 대상 | 검사 | 결과 (2026-12-02) |
|---|---|---|
| 운영 Python 의존성 43개(`requirements.fastapi.txt`·`requirements.django.txt` 고정 버전) | OSV(PyPI) 알려진 취약점 조회 | 0건 |
| Django | 5.2 LTS 최신 패치 여부(PyPI) | 5.2.19 = 최신 |
| Python 베이스 이미지 `3.13.15-slim-trixie` | 버전 차이만 확인(취약점 검사 아님) | 3.13.18(2026-11-24) 존재. 3.13.15 유지는 **팀 결정이 아니라** 2026-12-02 배포 담당자(B)의 기술 판단: 검증한 이미지·통합 테스트의 재현성을 유지하고 발표 직전 변경 위험을 줄이기 위함. 중대한 보안 취약점이 확인되면 버전 갱신 후 이미지 점검·readiness를 다시 검증한다 |
| 베이스 이미지 Debian 패키지, Ollama·Qdrant·Neo4j 이미지, Caddy, 서버 OS | **검사하지 않음** | 이미지 취약점 스캐너(예: docker scout, trivy) 실행은 설치·승인 필요 |

## 1. 구성

| 서비스 | 이미지 | 내부 주소 | 네트워크 | 호스트 포트 |
|---|---|---|---|---|
| fastapi | `ssok-fastapi:<태그>` (uvicorn worker 1) | `fastapi:8000` | `ssok-edge`, `ssok-backend-internal`, `issue105-r3d-verify_default` | 없음 |
| django | `ssok-django:<태그>` (gunicorn gthread 2×4) | `django:8001` | `ssok-edge` (FastAPI 호출도 이 네트워크) | 없음 |
| ollama | `ollama/ollama:0.40.19@sha256:7e8c7ba3…` | `ollama:11434` | `ssok-backend-internal`(internal, 외부 송신 없음) | 없음 |
| (R3D) qdrant · neo4j | 번들 compose 그대로 | `qdrant:6333`, `neo4j:7687` | `issue105-r3d-verify_default` | `127.0.0.1:56756`, `127.0.0.1:56787` (번들 고정값) |
| (A 담당) caddy | A 담당 | — | `ssok-edge` | 80, 443 |

- 파일: [`deploy/backend/compose.deploy.yaml`](../../deploy/backend/compose.deploy.yaml) (프로젝트 이름 `ssok-backend`)
- `ssok-backend-internal`은 FastAPI ↔ Ollama 전용이고 `internal: true`라 Ollama는 외부로 나가지 못한다. FastAPI의 OpenAI 송신은 `ssok-edge`(일반 bridge)로 나간다.
- Django는 Ollama·DB를 쓰지 않으므로 `ssok-edge`에만 연결한다(2026-12-02 변경: 로컬 검증에서 Django → Ollama 접근이 가능했던 것을 막음). Django → FastAPI는 `ssok-edge`의 `fastapi:8000`이다.
- 모델 다운로드는 `--profile model-pull`의 일회성 서비스(`ssok-backend-model-download` 네트워크)로만 한다.

### 1.1 서버 사양과 선정 근거

**선택 사양 (권장, 실제 생성):** AWS Lightsail 서울 리전, 16GB RAM · 4 vCPU · 320GB SSD, Ubuntu 24.04 LTS.

| 구분 | 값 | 출처 |
|---|---|---|
| 컨테이너 메모리 상한 합계 | **7.25GiB** = fastapi 1.5 + django 0.5 + ollama 3 + qdrant 1 + neo4j 1.25 (Caddy·OS 제외) | 설정값: `compose.deploy.yaml`의 `mem_limit`, R3D 번들 compose의 `mem_limit` |
| 로컬 통합 실측 (컨테이너별 합산 추정치) | 약 **2.23GiB** = ollama 1.323GiB + neo4j 536.3MiB + fastapi 171MiB + qdrant 120.9MiB + django 104.5MiB (= 2,287.5MiB). OOM·재시작 0 | 측정값: [로컬 검증 기록 §2](ISSUE213_LOCAL_VALIDATION_20261202.md). 통합 테스트 직후(모델 로드 상태) `docker stats` 1회의 컨테이너별 값을 더한 것이다. 설정 상한(7.25GiB)과 다르고, 호스트 전체 사용량·최대 사용량·부하 시 값이 아니다 |
| 디스크 | Ollama 이미지 8.55GB, 모델 639MB (+ Python 이미지 2개, R3D 번들·압축 해제본·DB 볼륨) | 측정값: 로컬 |
| AWS 기본 환경 확인 (2026-12-02) | Lightsail `ssok-demo`, 가용 메모리 약 14GiB, CPU 4개, 디스크 여유 약 307GiB, Ubuntu 24.04.5 LTS, Docker Engine 29.10.1, Docker Compose v5.8.1, containerd 이미지 저장소(`io.containerd.snapshotter.v1`) 활성 | 측정값: 배포 담당자가 SSH에서 직접 확인. **기본 환경 확인일 뿐 서비스 배포가 아니다**(clone·DB 복원·빌드·컨테이너 실행 전). 이후 배포 결과는 [AWS 배포 검증 기록](ISSUE213_AWS_DEPLOY_VALIDATION_20261202.md) |
| 미검증 | Caddy·OS·Docker 페이지 캐시 사용량, 이미지 빌드·R3D 복원 작업 중 최대 메모리 | 측정하지 않음 |

**선정 근거:** 상시 실행 상한(7.25GiB)만 보면 8GB도 이론상 가능하지만, 상한 합계에 Caddy·OS·페이지 캐시가 빠져 있고, 배포 중에는 이미지 빌드·번들 압축 해제·R3D 복원(apply·verify)·모델 다운로드가 상시 서비스와 겹친다. 메모리 상한에 닿아 DB 복원이나 Ollama가 강제 종료되면 재복원 비용이 크므로 여유를 둔 16GB를 선택했다.

**미검증 최소 사양:** 8GB 서버 운영 가능성은 있으나 **확인하지 않았다.** 동시 요청 부하 테스트, 8GB에서의 빌드·복원 동시 실행, 장시간 운영 시 페이지 캐시 영향은 측정하지 않았으므로 8GB를 최소 사양으로 기록하지 않는다.

## 2. 서버 폴더와 권한

| 경로 | 내용 | 권한 |
|---|---|---|
| `/opt/ssok/repo` | 저장소 clone(배포 커밋) | 배포 사용자 |
| `/opt/ssok/secrets/backend.env`, `django.env` | 비밀 env 파일([예시](../../deploy/backend/backend.env.example), [예시](../../deploy/backend/django.env.example)) | 폴더 700, 파일 600, 배포 사용자 |
| `/opt/ssok/deploy/compose.deploy.env` | Compose 변수(태그·env 경로, [예시](../../deploy/backend/compose.deploy.env.example)) | 644 |
| `/opt/ssok/deploy/react-dist` | React 빌드(A 담당) | Caddy `/srv/react:ro` |
| `/opt/ssok/deploy/ssr-static` | Django 정적 파일(내보내기 스크립트) | 폴더 755·파일 644, Caddy `/srv/ssr-static:ro` |

아래 명령의 공통 접두어:

```bash
cd /opt/ssok/repo
DC="docker compose -f deploy/backend/compose.deploy.yaml --env-file /opt/ssok/deploy/compose.deploy.env"
```

**금지:** 운영 env 파일을 지정한 채 `$DC config`(출력 모드)를 실행하지 않는다 — env_file 값이 화면에 펼쳐진다(2026-12-02 가짜 값으로 확인). 문법 확인은 `$DC config --quiet`만 쓴다.

## 3. 상태 구분 (무엇이 무엇을 보장하는가)

| 상태 | 확인 방법 | 의미 |
|---|---|---|
| 프로세스 생존 | `docker inspect -f '{{.State.Health.Status}}'` (이미지·compose healthcheck) | fastapi `/health` 200, django `/policies/` 404 안내 화면, ollama `ollama list` 응답 |
| DB 접근·데이터 | readiness `db` 단계 | Qdrant 검색 컬렉션 Point 수 = 색인 기대값(1,249), Neo4j 노드·관계 = 릴리스(1,147/2,702) |
| Ollama 모델 준비 | readiness `model`·`embed` 단계 | 모델 설치·digest = 기록값, 임베딩 1건 1024차원(모델 로딩 포함) |
| 검색 준비 | readiness `search` 단계 | Hybrid 검색 1회 성공(LLM 미호출) |
| 데이터 무결성 전체 | R3D 래퍼 `--verify-only` | 번들 기준 digest·Cross-DB 18,109건 등(ISSUE105 §5.7.8) |

- FastAPI `/health`의 `ready`는 실제 검색이 한 번 성공해야 `true`가 된다. 생존 판정에 쓰지 않는다.
- Ollama healthcheck 통과 ≠ 모델 준비. 모델은 readiness `model`·`embed`로만 판단한다.
- readiness 실행: `$DC exec -T fastapi python - < deploy/backend/readiness_check.py` (종료 코드 0 = 전체 PASS)
- 모델 digest 기록값 `ac6da0dfba84…`(R2 기록, ISSUE105 §5.9.5 검색 검증 모델)과 같은지 본다. **과거 B2 벡터를 만든 실행의 digest는 기록되지 않았다**(ISSUE105 §5.5.1). 일치해도 "기록값과 같은 모델"까지만 말한다.

### 3.1 네트워크 격리 점검 (이름 + IP 직접 연결)

| 출발 → 대상 | 기대 | 2026-12-02 로컬(Docker Desktop 29.6.2, iptables) 실측 |
|---|---|---|
| django → fastapi (이름·edge IP) | 연결 | 연결 |
| django·edge 클라이언트 → ollama (이름·IP), fastapi internal IP | 불가 | 불가(이름 해석 실패·IP 시간 초과) — `internal: true` 네트워크 |
| django·edge 클라이언트 → qdrant·neo4j **이름** | 불가 | 불가(이름 해석 실패) |
| django·edge 클라이언트 → qdrant·neo4j **IP** (`issue105-r3d-verify_default`, 일반 bridge) | 불가 | **연결됨** — 다른 bridge 네트워크의 IP로 기본 게이트웨이를 거쳐 닿았다 |
| fastapi → ollama·qdrant·neo4j·django | 연결 | 연결 |
| ollama → 외부·DB IP | 불가 | 불가 |

- DB는 인증(Qdrant API 키·Neo4j 비밀번호)으로 보호되지만, "edge에서 DB 직접 접근 불가"는 로컬에서 **성립하지 않았다**. AWS Ubuntu Docker Engine에서 같은 점검을 실행해 기록한다(작성 당시 Docker Desktop과의 차이는 미확인이었고, AWS 결과는 다음 줄).
- **AWS 결과 (2026-12-02):** 로컬 FAIL은 재현되지 않았다(최초 40/40, 회귀 7/7, 사용자 방화벽 규칙 추가 없음). 아래 제안 규칙은 적용하지 않았다. 세부는 [AWS 배포 검증 기록 §8](ISSUE213_AWS_DEPLOY_VALIDATION_20261202.md).
- 점검 방법: 각 대상의 네트워크별 IP를 `docker inspect -f '{{(index .NetworkSettings.Networks "<네트워크>").IPAddress}}' <컨테이너>`로 구하고, `ssok-edge` 전용 임시 컨테이너(`docker run --rm --network ssok-edge ssok-fastapi:<태그> python -c ...`)와 `docker exec ssok-backend-django-1 python -c ...`에서 이름·IP로 TCP 연결을 시도한다(시간 제한 3초).
- **제안(미적용, A 담당·승인 필요):** AWS에서도 IP로 닿으면 호스트 방화벽 `DOCKER-USER` 체인에 "`ssok-edge` 서브넷 → R3D 네트워크 서브넷 DROP" 규칙을 둔다. FastAPI의 DB 연결은 자기 R3D 네트워크 주소에서 나가므로 영향이 없다. R3D 네트워크를 `internal`로 바꾸는 것은 R3D compose 변경이라 하지 않는다.

## 4. 최초 배포 순서 (각 단계 별도 승인)

| # | 담당 | 작업 | 완료 조건 |
|---|---|---|---|
| 1 | A | Ubuntu·Docker 설치, 방화벽(22 관리 IP·80·443), `docker network create ssok-edge` | `docker info`에 containerd snapshotter, `docker network inspect ssok-edge` 성공(internal=false) |
| 2 | B | R3D 복원: [Ubuntu 복원 Runbook](ISSUE213_R3D_UBUNTU_RESTORE_RUNBOOK.md) (ISSUE105 §5.7·§5.10·§5.12 조건 그대로) preflight → `--apply` → `--verify-only` | 세 보고서 검사기 PASS, 보고서 SHA-256 기록 |
| 3 | B | 비밀 env 파일 작성(`/opt/ssok/secrets`, 600). DB 값 = R3D verify 값 | `stat -c '%a' /opt/ssok/secrets/*.env` = 600, 값 출력 금지 |
| 4 | B | 이미지 빌드 `$DC build fastapi django` | 빌드 중 자체 점검 OK 2건 |
| 5 | B | 모델 다운로드(5장) | `ollama list`에 `qwen3-embedding:0.6b`, digest 기록 |
| 6 | B | `$DC up -d` | 3개 서비스 healthy, `docker port`에 게시 포트 없음 |
| 7 | B | readiness 점검 | `READINESS: PASS` |
| 8 | B | 정적 파일 내보내기(6장) | 스크립트 `완료`, SHA-256 일치 |
| 9 | A+B | Caddy 기동·HTTPS 확인(8장) | `/api/policies` 249건, `/policies/<ID>/` 200, `/ssr-static/policies/detail.css` 200 |
| 10 | B | E2E `/api/ask` 1회 (LLM 비용 승인 후) | 200, 공식 출처 표시 |

## 5. Ollama 모델 준비 (기동과 분리)

```bash
$DC stop ollama 2>/dev/null || true                 # 같은 볼륨을 두 서버가 동시에 쓰지 않게(최초에는 아직 없음)
$DC --profile model-pull run --rm ollama-model-pull  # 외부 송신은 이 일회성 컨테이너만
$DC up -d ollama
$DC exec ollama ollama list                          # ID가 ac6da0dfba84로 시작하는지 기록
```

- 모델 파일은 named volume `ssok-backend_ollama_models`에 남는다(약 0.6GB). 재시작·재생성에도 다시 받지 않는다.
- 런타임 설정: `OLLAMA_KEEP_ALIVE=24h`(첫 로딩 반복 방지), `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`, `mem_limit 3g`, `cpus 2`, CPU 추론.

## 6. Django 정적 파일 내보내기

```bash
bash deploy/backend/export_ssr_static.sh ssok-django:<태그> /opt/ssok/deploy/ssr-static
```

- 이미지가 빌드 때 모은 파일을 새 임시 폴더로 내보내고 이미지 안 SHA-256 목록으로 검증한 뒤, **대상 폴더 안에서** 갱신한다(복사 + 없어진 파일 삭제). 검증 실패 시 대상은 그대로다.
- 대상 폴더를 이름 바꾸기로 교체하지 않는다: Linux bind mount는 Caddy 시작 때의 폴더를 계속 가리켜 재시작 전까지 옛 파일이 보인다(Linux에서 확인 필요 — Docker Desktop(Windows)에서는 경로 기준이라 재현되지 않았다).
- 직전 내용은 `/opt/ssok/deploy/.ssr-static.prev`에 1개 보관한다.
- 컨테이너를 현재 사용자 UID:GID로 실행해 파일 소유자가 배포 사용자가 된다(이미지 UID 10001과 무관).
- Django 이미지를 바꾸는 배포에서는 **정적 파일을 먼저 내보내고** 그 다음 `$DC up -d django`. 파일 이름이 버전 없이 고정이므로 브라우저 캐시 정책은 A 담당 Caddy 설정에서 정한다.
- 갱신 확인: `curl -s https://<도메인>/ssr-static/policies/detail.css | sha256sum` = 서버 파일 `sha256sum`.

## 7. 서버 재시작 복구

Docker는 `restart: unless-stopped` 컨테이너(ssok-backend 3개, Caddy)를 **순서 없이** 다시 띄운다. R3D DB는 `restart: "no"`라 꺼진 채로 남는다(정책을 바꾸지 않는다). `depends_on`은 다른 프로젝트와 재부팅 뒤 순서를 보장하지 않는다. 그래서 아래 순서로 확인한다.

```bash
# 1. Ubuntu·Docker
systemctl is-active docker && docker info --format '{{.ServerVersion}}'
# 2. R3D DB (설정을 바꾸지 않고 기존 컨테이너만 시작. compose up·down -v 금지)
docker start issue105-r3d-verify-qdrant-1 issue105-r3d-verify-neo4j-1
docker ps --filter label=com.docker.compose.project=issue105-r3d-verify --format '{{.Names}} {{.Status}} {{.Ports}}'
# 3~6. 백엔드 (이미 떠 있으면 변화 없음)
cd /opt/ssok/repo && $DC up -d
$DC ps                                                   # 3개 healthy
$DC exec -T fastapi python - < deploy/backend/readiness_check.py   # db·ollama·model·embed·search 모두 PASS
# 7. Caddy(A) → HTTPS 확인
curl -sS -o /dev/null -w '%{http_code}\n' https://<도메인>/api/policies?limit=1
```

- DB 데이터 상태는 readiness `db`(건수)로 매번 확인한다. 의심되면 R3D 래퍼 `--verify-only`를 **새 보고서 파일**로 실행한다(ISSUE105 §5.7.8, 쓰기 0). 재시작으로 fingerprint는 바뀌지만 verify-only에는 영향이 없다.
- 실패하면 원인 단계에서 멈추고 보고한다. DB 컨테이너·볼륨을 지우거나 다시 복원하지 않는다.
- DB가 강제 종료(exit 137)·OOM·전원 차단으로 멈췄다면 이 순서 대신 §7.1의 "백엔드 자동 기동 주의" 순서를 따른다(백엔드를 먼저 멈추고 DB 검증 후 연결).

### 7.1 계획된 중지 (R3D DB)

R3D compose·restart 정책은 바꾸지 않고, 중지 명령의 대기 시간만 늘린다. 백엔드를 먼저 멈춰 DB 연결을 끊는다.

```bash
cd /opt/ssok/repo && $DC stop                                  # fastapi·django·ollama (컨테이너 유지)
docker stop -t 60 issue105-r3d-verify-neo4j-1                  # 기본 10초는 Neo4j 종료에 부족했다(아래 기록)
docker stop -t 30 issue105-r3d-verify-qdrant-1
docker inspect -f '{{.Name}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}}' issue105-r3d-verify-neo4j-1 issue105-r3d-verify-qdrant-1
```

- 정상 종료 기대값: exit `0` 또는 `143`(SIGTERM 처리 후 종료). **exit `137`은 강제 종료(SIGKILL)** 다.
- **강제 종료(137)·전원 차단·OOM 뒤 다시 시작하면 `--verify-only`를 새 보고서 파일로 반드시 실행**하고 [보고서 검사기](../../deploy/backend/r3d_report_check.py)로 PASS를 확인한 뒤에 백엔드를 연결한다. readiness `db`(건수)만으로는 부족하다.
- **백엔드 자동 기동 주의:** 백엔드 3개는 `restart: unless-stopped`라 재부팅·Docker 재시작 뒤 DB 검증 전에 이미 떠 있을 수 있다. DB가 비정상 종료됐다면 DB를 시작하기 전에 `$DC ps`로 확인하고 실행 중이면 `$DC stop`으로 멈춘 뒤, DB 기동 → 새 Verify-only → 검사기 PASS → `$DC up -d` → readiness → HTTPS 순서로 진행한다(위 §7의 재시작 순서는 DB가 정상 종료된 경우다). 처리 절차 요약: [AWS 배포 검증 기록 §16](ISSUE213_AWS_DEPLOY_VALIDATION_20261202.md).
- 서버 재부팅(`sudo reboot`) 전에도 위 순서로 먼저 멈춘다. 재부팅 때 Docker 데몬이 컨테이너에 주는 종료 대기 시간(`shutdown-timeout`, 기본값 짧음 — AWS에서 `docker info`로 확인)이 60초보다 짧을 수 있다.

### 7.2 로컬 통합 검증 기록 (2026-12-02, 강의실 노트북·Docker Desktop)

- R3D DB를 `docker start`로 기동 → `--verify-only` PASS(fingerprint `d9b7b735…`, Cross-DB 18,109) → 백엔드 통합 테스트(읽기만) → `--verify-only` PASS(fingerprint 동일) → **그 뒤** `docker stop`(기본 10초)에서 Neo4j가 exit **137**(강제 종료, OOM 아님), Qdrant는 143으로 멈췄다.
- 따라서 위 두 무결성 PASS는 **강제 종료 직전**의 결과다. 테스트 동안 DB 쓰기는 없었다(fingerprint 동일).
- **후속 확인(같은 날, 6단계):** 강제 종료된 상태에서 `docker start` → Neo4j 로그에 WARN·ERROR 없음 → `--verify-only` PASS(검사기 20/20: 1,147/2,702, B2 1,249·B3 1,338, Cross-DB 18,109, digest·서버 상태·컨테이너 ID 모두 이전과 동일, fingerprint는 시작 시각만 바뀌어 `f698807f…`) → 백엔드 회귀 테스트 → `--verify-only` PASS(fingerprint 동일) → 7.1 절차로 중지: **Neo4j exit 0**(`docker stop -t 60` 11.4초, 로그 "shutdown initiated"→"Stopped." 약 11초 — 기본 10초를 넘으므로 137의 원인), Qdrant exit 143(0.4초), OOM 없음.

### 수동 복구와 systemd 자동 기동 비교

| | 수동 복구 (권장) | systemd oneshot 유닛 (대안) |
|---|---|---|
| 방식 | 위 명령을 담당자가 실행 | 부팅 시 `docker start`(R3D) → `$DC up -d` → readiness를 순서대로 실행하는 스크립트를 유닛으로 등록 |
| 장점 | DB 기동을 사람이 확인. 추가 파일·권한 없음 | 무인 재부팅에도 서비스 복구 |
| 단점 | 재부팅을 알아채야 한다 | R3D DB를 자동 기동 → 검증 환경 운영 방식 변경이라 팀 승인 필요. 스크립트·유닛 추가 관리 |
| 판단 | 3~4일 운영·재부팅 드묾 → 수동 + 시연 전 재부팅 리허설 1회 | 무인 운영 요구가 생기면 승인 후 도입 |

systemd 대안 예시(설치하지 않음, 승인 후 검토):

```ini
[Unit]
Description=SSOK backend recovery (R3D DB → ssok-backend → readiness)
Requires=docker.service
After=docker.service network-online.target

[Service]
Type=oneshot
User=<배포 사용자>
WorkingDirectory=/opt/ssok/repo
ExecStart=/opt/ssok/bin/ssok-recover.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

## 8. 금지 명령

- R3D: `docker compose -p issue105-r3d-verify down`·`down -v`, `docker volume rm issue105-r3d-verify_*`, R3D compose 수정·재생성, 복원 재실행
- 백엔드: `$DC down -v`(모델 볼륨 삭제), `docker system prune`, 운영 env 파일로 `$DC config` 출력
- 비밀값을 `echo`·`cat`·로그·채팅에 남기지 않는다

## 9. A 담당자 연결 규격

이 문서와 같은 내용을 PR·이슈에서 공유한다(보고서 "A 담당자 전달 사항" 절).

**웹 Compose 평가자 인증 변수 (#217)**

- [`compose.web.yaml`](../../compose.web.yaml)은 Caddy 평가자 basic_auth의 bcrypt 해시를 Compose 변수 `CADDY_EVALUATOR_PASSWORD_HASH`로 받는다. 값이 비어 있으면 Compose가 시작하지 않는다.
- bcrypt 해시에는 `$`가 들어 있어 `.env`에 따옴표 없이 쓰면 Compose가 `$` 뒤를 변수로 해석해 값이 바뀐다(경고만 출력하고 계속 진행. 2026-12-02 가짜 값으로 확인). 값은 **작은따옴표로 감싼다**: `CADDY_EVALUATOR_PASSWORD_HASH='<bcrypt 해시>'`
- 해시 확인에 `docker compose -f compose.web.yaml config`(출력 모드)를 쓰지 않는다 — 값이 화면에 나온다. 문법 확인은 `config --quiet`만 쓴다.
