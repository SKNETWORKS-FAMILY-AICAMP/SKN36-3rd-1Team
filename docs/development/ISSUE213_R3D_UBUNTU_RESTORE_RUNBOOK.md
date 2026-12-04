# Issue #213 R3D 번들 Ubuntu 복원 Runbook — 초안

> 상태 (2026-12-04 갱신): **2026-12-02 AWS(Ubuntu) 서버에서 실행해 R3D 복원·검증을 마쳤다.** Preflight 6/6, Apply 27/27,
> Verify-only 20/20(복원 직후·서비스 실행 후 2회), Cross-DB 18,109회 검사 PASS, 복원 직후와 배포 후 fingerprint 동일
> ([AWS 배포 검증 기록](ISSUE213_AWS_DEPLOY_VALIDATION_20261202.md) §6). 12/04 재배포(`fb90f16`) 뒤에도 DB 무결성 20/20·Cross-DB 18,109건을
> 다시 확인했다(배포 담당자 보고 기준).
>
> 12/02 작성 당시 상태(기록으로 남김): 초안, AWS에서 실행 전. 도구(압축 해제·사전 점검·보고서 검사)는 로컬 Linux 컨테이너와 이 PC에서
> 정상·음성 테스트를 마쳤고, 실제 Ubuntu 서버 복원(compose up·preflight·apply·verify-only)은 각 단계 별도 승인 후 실행하기로 했다.
>
> 이 문서는 [ISSUE105 R3 Runbook](ISSUE105_R3_RUNBOOK.md)(§5.7 Windows 절차, §5.10 Write Freeze, §5.10.14·§5.12 현재 값)의
> 조건을 **완화하지 않고** Linux 명령으로 옮긴 것이다. 복원 자체는 번들 안의 `scripts/restore_r3_isolated.py`(래퍼)와
> `restore_final_v140_r3.py`(본체)가 하며, 이 문서의 도구는 그 앞뒤의 Windows 전용 절차만 대신한다.

## 1. 고정값 (바꾸지 않는다)

| 항목 | 값 | 출처 |
|---|---|---|
| 번들 | `rag-final-v140-r3-57d90f23308a.zip`, SHA-256 `cfa1001de5c193e199ed3fc93e086e9589a020b94bd2c59b85fd949a281e0d1a` | ISSUE105 §5.12.1 (2026-12-02 로컬 원본 재계산 일치) |
| source commit · manifest | `57d90f23308a` · `b31307223f73…f3da` | 번들 `package.json` |
| 프로젝트 · 포트 | `issue105-r3d-verify` · Qdrant `127.0.0.1:56756`, Bolt `127.0.0.1:56787` | 번들 소스 `scripts/restore_profiles_v140.py` `R3_ENVIRONMENTS["verify"]` |
| 이미지 ID | Qdrant `sha256:241edb9d…5636`, Neo4j `sha256:42ef3ebf…7d2f` | 같은 파일 `QDRANT_IMAGE`·`NEO4J_IMAGE`, 번들 `compose.yaml` |
| 인증 변수 | `ISSUE105_R3D_VERIFY_QDRANT_API_KEY`, `ISSUE105_R3D_VERIFY_NEO4J_PASSWORD` | 같은 파일 |
| 기대 결과 | 249/273/672/1,147/2,702/211, B2 1,249·B3 1,338 Point, Cross-DB 18,109 PASS | 번들 `package.json`(검사기가 여기서 읽는다) |

도구는 위 값을 직접 적지 않고 번들(`package.json`·`compose.yaml`·소스 프로필)에서 읽는다. 번들 ZIP SHA-256만 이 문서에서 넘긴다.

## 2. Windows 절차 → Linux 대응표

| # | ISSUE105 조건 (Windows) | Linux 대응 | 로컬 검증 |
|---|---|---|---|
| 1 | 번들 ZIP SHA-256 대조(§5.7.3 `Get-FileHash`) | `r3d_bundle_extract.py --expect-sha256` (불일치 시 폴더도 만들지 않음) | Linux 컨테이너 PASS, 오입력 거부 |
| 2 | 항목 검사: 절대 경로·드라이브·역슬래시·`..`·`.`·빈 조각·심볼릭 링크·중복(대소문자 무시)·번들 평평 구조 | 같은 검사 + 특수 파일·암호화 항목·압축 해제 총량 상한 추가 | 음성 16종 Linux에서 의도한 사유로 거부 |
| 3 | 새 폴더에만, 덮어쓰기 금지(`ExtractToFile $false`) | 배타적 `mkdir` + 파일 `open('xb')` | 같은 폴더 재실행 거부 확인 |
| 4 | `SHA256SUMS` 목록 = 실제 파일, 해시 일치 | `verify_sha256sums` | 목록 불일치·해시 불일치 거부 |
| 5 | 실패 시 폴더 보존·재실행 금지 | 같은 정책(도구가 지우지 않음, 새 폴더 이름으로 사람이 재시작) | 설계 |
| 6 | 압축을 푼 `repo`에서 래퍼 실행, `.venv` python | 같은 방식. venv는 Python **3.13.15** + `deploy/backend/requirements.fastapi.txt`(로컬 `.venv`와 같은 버전) | 래퍼 import·`--help` Linux 컨테이너 PASS, AWS venv 미검증 |
| 7 | 인증값 DPAPI 파일, hex 64자(`/` 금지), 서로 다름, 외부 값 재사용 금지 | `openssl rand -hex 32` → 파일 600·폴더 700·소유자 본인, 사전 점검이 형식 검사 | 가짜 값 정상 1·음성 8 PASS(Linux) |
| 8 | `Enter/Exit-R3VerifySecrets`(단계마다 설정, `finally` 삭제) | 단계마다 서브셸 `( set -a; . 파일; set +a; 명령 )` — 서브셸이 끝나면 변수가 사라진다 | 설계(AWS 실행 시 확인) |
| 9 | 충돌 검사(§5.7.5): 프로젝트 컨테이너·볼륨(라벨·이름)·네트워크, 포트 게시·수신 | `r3d_ubuntu_preflight.sh` + **정지된 컨테이너의 포트 예약**까지(Windows 절차의 `--filter publish`는 실행 중만 잡음) | 이 PC에서 기존 R3D 충돌 5건 FAIL로 검출 |
| 10 | `compose config --quiet`, 프로젝트 이름 확인 | 사전 점검이 번들 compose의 이름·포트·digest·restart 대조 + `config --quiet` | 정적 PASS |
| 11 | Docker 소유·이미지 digest·127.0.0.1·전용 볼륨·fingerprint·빈 서버 | **래퍼가 그대로 검사**(중복 구현 안 함). 이미지 ID 검사의 전제인 **containerd 이미지 저장소**를 사전 점검에서 확인 | 로컬 Docker Desktop PASS, Ubuntu 미검증 |
| 12 | preflight 보고서 조건(§5.7.6) | `r3d_report_check.py preflight` | 실제 보고서 양성, 음성 6종 |
| 13 | apply 1회, 직전 fingerprint만(§5.7.7) | 래퍼 그대로 + `r3d_report_check.py apply --preflight-report` | 실제 보고서 양성, 음성 9종 |
| 14 | verify-only + 새 번들 전용 확인 + payload 인덱스(§5.7.8) | `r3d_report_check.py verify-only --apply-report` | 실제 보고서 3건 양성, 음성 3종 |
| 15 | 실행 잠금 `%LOCALAPPDATA%\issue105-r3\locks\…` | `$XDG_STATE_HOME/issue105-r3/locks/issue105-r3d-verify-56756.lock`(fcntl). **`XDG_STATE_HOME`을 고정**하지 않으면 사용자·sudo에 따라 경로가 달라져 잠금이 무력화된다 → 사전 점검이 FAIL 처리 | 경로 계산 Linux 확인, 실제 잠금 동작 미검증 |
| 16 | Write Freeze 기록(§5.10.4) | 같은 내용을 `$R3D/reports/write-freeze-record.md`에 기록 | 수동 |
| 17 | 금지: `down -v`, `volume rm`, `system prune`, DB 삭제, 자동 재시도 | 동일 | — |

## 3. 서버 폴더·사용자

- 실행 사용자: docker 그룹의 일반 사용자(이하 배포 사용자). **root·sudo로 실행하지 않는다**(HOME·잠금 경로가 바뀐다).
- 폴더(배포 사용자 소유):

| 경로 | 용도 | 권한 |
|---|---|---|
| `/opt/ssok/r3d/incoming/` | A 담당자가 전송한 ZIP(+ `.zip.sha256`) | 755 / 파일 644 |
| `/opt/ssok/r3d/run-57d90f23308a-01/` | 압축 해제(실행마다 새 이름, 덮어쓰기 금지) | 도구가 생성 |
| `/opt/ssok/r3d/secrets/r3d-verify.env` | 복원 인증값(운영 env와 분리) | 폴더 700 / 파일 600 |
| `/opt/ssok/r3d/state/` | `XDG_STATE_HOME`(실행 잠금 파일) | 700 |
| `/opt/ssok/r3d/reports/` | 래퍼 보고서·SHA-256 | 755 / 완료 후 444 |
| `/opt/ssok/r3d/venv/` | 복원 전용 Python 3.13.15 venv | — |

## 4. 단계별 명령과 PASS 기준

모든 단계는 같은 셸에서 아래 변수를 쓴다. 인증 변수는 셸에 export하지 않는다(단계마다 서브셸에서만 읽음).

```bash
export R3D=/opt/ssok/r3d
export XDG_STATE_HOME=$R3D/state
TOOLS=/opt/ssok/repo/deploy/backend
ZIP=$R3D/incoming/rag-final-v140-r3-57d90f23308a.zip
ZIP_SHA=cfa1001de5c193e199ed3fc93e086e9589a020b94bd2c59b85fd949a281e0d1a
RUN=$R3D/run-57d90f23308a-01          # 실패 뒤 다시 할 때는 -02 등 새 이름
BUNDLE=$RUN/bundle; SRC=$RUN/source
VENV_PY=$R3D/venv/bin/python
SECRETS=$R3D/secrets/r3d-verify.env
REP=$R3D/reports
```

### 단계 0. 준비 (승인: 패키지 설치)

```bash
mkdir -p $R3D/incoming $R3D/reports && mkdir -m 700 -p $R3D/secrets $R3D/state
# Python 3.13.15 venv (검증 환경과 같은 패치 버전). uv 설치는 승인 후. 대안: deadsnakes python3.13(패치 버전 다를 수 있음)
uv python install 3.13.15 && uv venv --seed --python 3.13.15 $R3D/venv
$VENV_PY -m pip install --no-deps --only-binary=:all: -r $TOOLS/requirements.fastapi.txt && $VENV_PY -m pip check
```
PASS: `pip check` 무오류, `$VENV_PY --version` = 3.13.15.

### 단계 1. 번들 파일 확인

```bash
sha256sum "$ZIP"                                   # = ZIP_SHA
[ -f "$ZIP.sha256" ] && cat "$ZIP.sha256"          # 전송된 기록 파일이 있으면 같은 값인지 사람이 대조
```
PASS: 출력 해시 = `ZIP_SHA`. 다르면 중단(전송 재요청, A 담당).

### 단계 2·3. 안전한 압축 해제 + 내부 무결성

```bash
python3 -I $TOOLS/r3d_bundle_extract.py --zip "$ZIP" --expect-sha256 "$ZIP_SHA" --dest "$RUN" | tee $REP/00-extract.json
```
PASS: `"status": "PASS"`, `bundle_files` 7, `sha256sums_entries` 6, `source_archive` `source-57d90f23308a.zip`, `source_files` 1012(2026-12-02 로컬 값).
FAIL: 출력의 `reason` 기록, `$RUN`은 지우지 않고 새 이름으로 다시 시작(원인 해결 후).

### 단계 4. 인증값 생성과 고정 이미지·Docker 환경 검증

```bash
( umask 077; [ -e "$SECRETS" ] && { echo "이미 있음 → 중단(덮어쓰지 않음)"; exit 1; }
  { echo "ISSUE105_R3D_VERIFY_QDRANT_API_KEY=$(openssl rand -hex 32)"
    echo "ISSUE105_R3D_VERIFY_NEO4J_PASSWORD=$(openssl rand -hex 32)"; } > "$SECRETS" )
bash $TOOLS/r3d_ubuntu_preflight.sh --source $SRC --bundle $BUNDLE --python $VENV_PY --secrets-file $SECRETS
# 이미지 받기(승인) 후 이미지 ID까지 필수로 확인
docker pull "qdrant/qdrant:v1.12.4@sha256:241edb9d7778327516ef218f8c74e1bd61b5ea42cd4f193cb8d0896199705636"
docker pull "neo4j:5.26-community@sha256:42ef3ebfd671ebd01fdebb6dcbe80cf7b45eef2aa3d346ef4132f7ef31e67d2f"
bash $TOOLS/r3d_ubuntu_preflight.sh --source $SRC --bundle $BUNDLE --python $VENV_PY --secrets-file $SECRETS --require-images | tee $REP/00-ubuntu-preflight.txt
```
PASS: 마지막 줄 `RESULT PASS`(WARN은 내용 확인 후 진행 가능, FAIL 0). 특히 `containerd 이미지 저장소`·`이미지 ID 일치` 2건·`XDG_STATE_HOME`·충돌 없음.
- 이미지 ID 불일치·containerd 아님 → **중단.** 래퍼 검사를 우회하거나 코드·고정값을 바꾸지 않는다. Docker 설정(containerd snapshotter) 문제로 A 담당자와 해결한다.
- 값은 화면에 출력하지 않는다(`cat $SECRETS` 금지).

### 단계 5. Write Freeze 기록 → R3D 전용 DB 기동 (승인: 컨테이너 생성)

```bash
printf '# Write Freeze %s\n- 대상: issue105-r3d-verify 56756/56787\n- 시작: %s\n' "57d90f23308a" "$(date -Is)" > $REP/write-freeze-record.md
( set -a; . "$SECRETS"; set +a
  docker compose -f "$BUNDLE/compose.yaml" config --quiet && docker compose -f "$BUNDLE/compose.yaml" up -d )
docker ps --filter label=com.docker.compose.project=issue105-r3d-verify --format '{{.Names}} {{.Status}} {{.Ports}}'
```
PASS: 컨테이너 2개 `Up`, 포트는 `127.0.0.1:56756->6333`, `127.0.0.1:56787->7687`만. Neo4j 로그에 `Started.`.
- `config`를 출력 모드로 실행하지 않는다(인증값이 펼쳐진다). Neo4j 비밀번호에 `/`가 있으면 로그에 원문이 남는다 → 단계 4 형식 검사로 예방.

### 단계 6·7·8. 빈 DB 확인(preflight)과 fingerprint

```bash
( set -a; . "$SECRETS"; set +a; cd /tmp
  "$VENV_PY" -B "$SRC/scripts/restore_r3_isolated.py" --repo "$SRC" --bundle "$BUNDLE" --report "$REP/01-preflight.json" ); echo "preflight exit=$?"
python3 -I $TOOLS/r3d_report_check.py preflight --report $REP/01-preflight.json --bundle $BUNDLE --source $SRC
```
PASS: 래퍼 exit 0 + 검사기 `RESULT PASS`(빈 DB `servers.state=empty`, `PREFLIGHT_PASS_NO_WRITES`, 건수·snapshot SHA = package). 출력의 `FINGERPRINT`를 기록하고 **승인자에게 전달**한다.

### 단계 9. 승인 후 apply 1회

```bash
FP=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["fingerprint"])' $REP/01-preflight.json)
[ -e $REP/02-apply.json ] && { echo "이미 있음 → 재실행 금지"; exit 1; }
( set -a; . "$SECRETS"; set +a; cd /tmp
  "$VENV_PY" -B "$SRC/scripts/restore_r3_isolated.py" --repo "$SRC" --bundle "$BUNDLE" --apply --confirm-write \
     --expect-fingerprint "$FP" --report "$REP/02-apply.json" ); echo "apply exit=$?"
python3 -I $TOOLS/r3d_report_check.py apply --report $REP/02-apply.json --bundle $BUNDLE --source $SRC --preflight-report $REP/01-preflight.json
```
PASS: apply exit 0 + 검사기 `RESULT PASS`(임베딩 0, 부분 공개 아님, 인덱스 8개×3시점, Cross-DB 18,109, `run_lock`, fingerprint = preflight). 잠금 파일 `$XDG_STATE_HOME/issue105-r3/locks/issue105-r3d-verify-56756.lock`이 생긴다(지우지 않는다).

### 단계 10. 별도 verify-only

```bash
( set -a; . "$SECRETS"; set +a; cd /tmp
  "$VENV_PY" -B "$SRC/scripts/restore_r3_isolated.py" --repo "$SRC" --bundle "$BUNDLE" --verify-only --report "$REP/03-verify-only.json" ); echo "verify-only exit=$?"
python3 -I $TOOLS/r3d_report_check.py verify-only --report $REP/03-verify-only.json --bundle $BUNDLE --source $SRC --apply-report $REP/02-apply.json
```
PASS: exit 0 + 검사기 `RESULT PASS`(`db_writes=0`, `complete`·`published`, alias 2개 = apply 임시 컬렉션, Cross-DB 18,109).

### 단계 11. 보고서·SHA-256 보관, Write Freeze 해제

```bash
( cd $REP && sha256sum 00-extract.json 00-ubuntu-preflight.txt 01-preflight.json 02-apply.json 03-verify-only.json > reports.sha256 && chmod 444 *.json *.txt reports.sha256 )
printf -- '- 해제: %s (verify-only PASS)\n' "$(date -Is)" >> $REP/write-freeze-record.md
( set -a; . "$SECRETS"; set +a
  for f in $REP/*.json; do grep -qF "$ISSUE105_R3D_VERIFY_QDRANT_API_KEY" "$f" && echo "인증값 포함: $f"; grep -qF "$ISSUE105_R3D_VERIFY_NEO4J_PASSWORD" "$f" && echo "인증값 포함: $f"; done; true )
```
PASS: `reports.sha256` 생성, "인증값 포함" 출력 없음. 보고서의 서버 밖 보관 위치는 팀 결정 사항.

### 단계 12. 백엔드 external network 연결

```bash
docker network inspect issue105-r3d-verify_default --format '{{.Name}} internal={{.Internal}}'
# backend.env의 DB 값 = 복원 인증값(값을 화면에 내지 않고 파일로만 옮긴다. 같은 키가 이미 있으면 먼저 사람이 정리)
( set -a; . "$SECRETS"; set +a; umask 077
  { echo "NEO4J_USER=neo4j"; echo "NEO4J_PASSWORD=$ISSUE105_R3D_VERIFY_NEO4J_PASSWORD"; echo "QDRANT_API_KEY=$ISSUE105_R3D_VERIFY_QDRANT_API_KEY"; } >> /opt/ssok/secrets/backend.env )
cd /opt/ssok/repo
DC="docker compose -f deploy/backend/compose.deploy.yaml --env-file /opt/ssok/deploy/compose.deploy.env"   # 배포 Runbook §2와 같은 값
$DC config --quiet && $DC up -d && $DC ps
```
PASS: 네트워크 존재, 3개 서비스 healthy. FastAPI만 `issue105-r3d-verify_default`에 연결(`docker network inspect`).
- 복원 래퍼 실행 셸과 운영 env는 분리한다: 래퍼는 `QDRANT_API_KEY`·`NEO4J_PASSWORD`가 셸에 있으면 재사용으로 거부한다.

### 단계 13. 실제 검색 검증

```bash
cd /opt/ssok/repo && $DC exec -T fastapi python - < deploy/backend/readiness_check.py      # READINESS: PASS (db·ollama·model·embed·search)
# 네트워크 격리(IP 직접 연결 포함) — 배포 Runbook §3.1의 점검을 이 서버에서 실행해 결과를 기록한다
docker run --rm --network ssok-edge ssok-fastapi:<태그> python -c "import json,urllib.request as u; print(json.load(u.urlopen('http://fastapi:8000/api/policies?limit=500'))['total'])"   # 249
```
PASS: readiness 5단계 PASS, 정책 249. `/api/ask` E2E는 LLM 비용 승인 후(배포 Runbook §4 10).
복원·검색이 PASS여도 **외부 공개는 [배포 Runbook §0](ISSUE213_BACKEND_DEPLOY_RUNBOOK.md#0-외부-공개-전-필수-조건)의 조건(특히 G1 네트워크 격리)을 충족한 뒤**에만 한다.

## 5. 실패 대응

| 단계 | 실패 시 |
|---|---|
| 1~4 (DB 쓰기 전) | 원인 기록 → 원인 해결 → 새 폴더 이름으로 처음부터. 만든 폴더·파일은 지우지 않는다 |
| 5 (기동) | `docker compose ... logs` 확인. 컨테이너·볼륨을 지우지 않는다. 같은 프로젝트로 다시 `up`하지 않고 보고 |
| 6~8 (preflight FAIL) | 쓰기 0. 보고서 보존, 원인(인증·포트·이미지·빈 서버 아님) 보고. fingerprint를 다시 받아 자동 진행하지 않는다 |
| 9 (apply FAIL) | **재실행 금지**(래퍼도 빈 서버가 아니면 거부). FAILED 보고서의 `failed_stage`·`partial_publish`·`aliases`·`unavailable`을 기록(ISSUE105 §5.10.8), 읽기 전용 alias 비교(§5.10.9를 `curl`로), 승인자 보고. alias·컬렉션·Neo4j 데이터를 지우거나 되돌리지 않는다 |
| 10 (verify-only FAIL) | 쓰기 0. 보고서 보존·보고. 백엔드를 연결하지 않는다 |
| 12~13 | 백엔드 쪽 문제로 보고 DB는 건드리지 않는다(`$DC logs`, readiness 단계별 결과) |

- 래퍼는 빈 서버(같은 프로젝트·포트·이미지·전용 볼륨)에만 쓴다. 쓰기가 시작된 뒤 실패한 환경에서 다시 복원하는 길은 아래처럼 나뉘며, **어느 것도 자동으로 하지 않고 팀 승인 후에만** 한다.

| 대안 | 내용 | 기존 복원 계약 | 필요한 승인 |
|---|---|---|---|
| A. 새 서버(새 Docker 호스트) | 실패한 서버는 증거로 두고, 새 Ubuntu 서버에서 **같은 번들·같은 프로젝트 이름·같은 포트**로 이 Runbook을 처음부터 실행 | 그대로 재사용(코드·번들 변경 없음) | 서버 추가 생성(AWS 비용), 번들 재전송 |
| B. 같은 서버, 증거 보존 뒤 정리 | FAILED 보고서·로그·(가능하면) 볼륨 백업을 보존한 뒤, 실패한 `issue105-r3d-verify` 컨테이너·볼륨을 사람이 정리하고 같은 번들로 처음부터 | 그대로 재사용 | **삭제 승인**(ISSUE105 §5.10.10은 절차 안의 자동 삭제를 금지하므로 별도 결정) |
| C. 같은 서버, 새 프로젝트 이름 | 새 verify 프로필(프로젝트·포트·인증 변수)로 복원 | 프로필 파일이 번들 소스와 달라져 래퍼가 거부 → **새 번들 필요** | 코드·번들 변경 승인 |

  권장 순서는 A → B → C다(A가 기존 계약을 가장 덜 건드린다). 원인이 서버 환경(이미지 저장소·디스크·메모리)이면 같은 서버에서 다시 해도 같은 실패가 날 수 있으니 원인 확인이 먼저다.
- 금지: `docker compose down -v`, `docker volume rm issue105-r3d-verify_*`, `docker system prune`, Neo4j `DELETE`/`DROP`, Qdrant 컬렉션·alias 삭제, 같은 보고서 경로 재사용.

## 6. A 담당자 선행 조건

- Ubuntu 24.04, Docker Engine + compose plugin, **containerd 이미지 저장소 활성**(`docker info`의 DriverStatus에 `io.containerd.snapshotter.v1`)
- 배포 사용자 docker 그룹 등록, `/opt/ssok/r3d/incoming`에 번들 ZIP 전송(+ `.zip.sha256`), 전송 후 `sha256sum` 공유
- 방화벽: 56756·56787을 열지 않는다(루프백 전용). `python3`(Ubuntu 기본)·`openssl` 존재
- 재부팅·자동 업데이트 재부팅은 복원(단계 5~11) 동안 하지 않는다

## 7. 실행 전 승인 체크포인트

1. 단계 0: `uv`(또는 deadsnakes) 설치와 Python 패키지 설치
2. 단계 4: 이미지 pull
3. 단계 5: R3D 컨테이너·볼륨 생성(Write Freeze 시작)
4. 단계 9: preflight fingerprint 확인 뒤 apply 1회
5. 단계 12: 운영 env 작성과 백엔드 연결
6. 단계 13의 `/api/ask` E2E(LLM 비용)

## 8. 미검증 (실제 Ubuntu에서 확인)

- containerd 이미지 저장소에서 `docker image inspect` ID = 고정 digest (로컬 Docker Desktop만 확인)
- 래퍼의 실제 Linux 실행: Docker 소유 검사(`docker inspect` 출력 형식), fcntl 실행 잠금, preflight·apply·verify-only 전 과정
- `uv`로 만든 3.13.15 venv와 `requirements.fastapi.txt` 설치(이미지에서는 같은 목록이 Linux에서 설치·동작함)
- 서브셸 인증값 주입이 끝난 뒤 셸에 남지 않는지, 보고서에 인증값이 없는지
- `ss` 포트 검사, 디스크·메모리 기준값, Neo4j `docker stop -t 60` 종료 시간
