#!/usr/bin/env bash
# R3D 복원 Ubuntu 사전 점검 (Issue #213) — 읽기 전용. 컨테이너·볼륨·네트워크·DB를 만들거나 바꾸지 않는다.
#
#   bash r3d_ubuntu_preflight.sh --source <소스 트리> --bundle <번들 폴더> --python <복원 venv python> \
#        [--secrets-file <r3d-verify.env>] [--require-images]
#   bash r3d_ubuntu_preflight.sh --secrets-only --source <소스 트리> --secrets-file <r3d-verify.env>
#
# 확인하는 것 (ISSUE105 R3 Runbook §5.7.4·§5.7.5를 Linux로 옮김 + Linux 고유 조건)
#   - Ubuntu·Docker Engine·Compose, containerd 이미지 저장소(고정 이미지 ID 검사의 전제)
#   - root가 아닌 docker 그룹 사용자, XDG_STATE_HOME 고정(실행 잠금 파일 경로가 실행마다 같아야 잠금이 동작)
#   - 번들 compose.yaml이 고정 프로젝트·포트·이미지 digest를 그대로 갖는지
#   - 같은 프로젝트의 컨테이너·볼륨·네트워크가 아직 없고 고정 포트가 비어 있는지(복원은 새 빈 DB에만 한다)
#   - 외부·공유 DB 인증 변수가 현재 셸에 없는지(래퍼가 재사용을 거부한다)
#   - 비밀 파일: 소유자·권한(600, 폴더 700), 변수 이름 2개만, hex 64자, 서로 다름 — 값은 출력하지 않는다
#   - 복원 venv: Python 3.13, 의존성 import·pip check
#   - (선택) 고정 이미지를 이미 받았다면 이미지 ID = 프로필 값
# 고정값은 이 파일에 적지 않고 번들 소스의 scripts/restore_profiles_v140.py(표준 라이브러리만 사용)에서 읽는다.
# Docker 소유·fingerprint·빈 서버·번들 체크섬은 복원 래퍼(restore_r3_isolated.py)가 따로 확인한다(여기서 중복하지 않음).
set -uo pipefail

SOURCE="" BUNDLE="" VENV_PY="" SECRETS="" REQUIRE_IMAGES=0 SECRETS_ONLY=0
PYTHON3="${PYTHON3:-python3}"          # 시스템 Python(프로필 읽기용). 복원 실행용 venv와 다르다
MIN_DOCKER_DISK_GB=20
MIN_AVAILABLE_MEM_GB=4

while [ $# -gt 0 ]; do
  case "$1" in
    --source) SOURCE="$2"; shift 2 ;;
    --bundle) BUNDLE="$2"; shift 2 ;;
    --python) VENV_PY="$2"; shift 2 ;;
    --secrets-file) SECRETS="$2"; shift 2 ;;
    --require-images) REQUIRE_IMAGES=1; shift ;;
    --secrets-only) SECRETS_ONLY=1; shift ;;
    *) echo "알 수 없는 인자: $1" >&2; exit 2 ;;
  esac
done

FAILS=0
ok()   { echo "PASS  $*"; }
bad()  { echo "FAIL  $*"; FAILS=$((FAILS + 1)); }
note() { echo "WARN  $*"; }

[ -n "$SOURCE" ] && [ -f "$SOURCE/scripts/restore_profiles_v140.py" ] || { echo "--source에 번들 소스 트리를 지정하세요" >&2; exit 2; }

# --- 고정값: 번들 소스의 프로필에서 읽는다 -------------------------------------------------------------
PROFILE="$("$PYTHON3" -I -B - "$SOURCE" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from scripts import restore_profiles_v140 as p
e = p.R3_ENVIRONMENTS["verify"]
print(e["project"], e["qdrant_port"], e["bolt_port"], e["qdrant_key_env"], e["neo4j_password_env"],
      p.QDRANT_IMAGE, p.NEO4J_IMAGE, p.R3_PIN_STAGE)
print(" ".join(sorted(p.FOREIGN_SECRET_ENVS)))
PY
)" || { echo "프로필을 읽지 못했습니다(--source 확인)" >&2; exit 2; }
read -r PROJECT QPORT BPORT QKEY_ENV NPW_ENV QIMAGE NIMAGE PIN_STAGE <<<"$(sed -n 1p <<<"$PROFILE")"
FOREIGN_ENVS="$(sed -n 2p <<<"$PROFILE")"
echo "프로필: project=$PROJECT qdrant=127.0.0.1:$QPORT bolt=127.0.0.1:$BPORT pin_stage=$PIN_STAGE"
[ "$PIN_STAGE" = "stage2" ] && ok "R3_PINS 단계 stage2(최종 확정)" || bad "R3_PINS 단계가 stage2가 아님: $PIN_STAGE"

check_secrets() {
  local file="$1" dir mode owner names values
  dir="$(dirname "$file")"
  [ -f "$file" ] || { bad "비밀 파일 없음: $file"; return; }
  mode="$(stat -c '%a' "$file")"; owner="$(stat -c '%u' "$file")"
  [ "$mode" = "600" ] && ok "비밀 파일 권한 600" || bad "비밀 파일 권한이 600이 아님: $mode"
  [ "$owner" = "$(id -u)" ] && ok "비밀 파일 소유자 = 현재 사용자" || bad "비밀 파일 소유자가 현재 사용자가 아님"
  [ "$(stat -c '%a' "$dir")" = "700" ] && ok "비밀 폴더 권한 700" || bad "비밀 폴더 권한이 700이 아님: $(stat -c '%a' "$dir")"
  names="$(grep -v -E '^[[:space:]]*(#|$)' "$file" | cut -d= -f1 | sort | tr '\n' ' ')"
  [ "$names" = "$(printf '%s\n' "$NPW_ENV" "$QKEY_ENV" | sort | tr '\n' ' ')" ] \
    && ok "비밀 파일 변수 = $QKEY_ENV, $NPW_ENV (2개만)" || bad "비밀 파일 변수 이름이 다름: $names"
  values="$(grep -v -E '^[[:space:]]*(#|$)' "$file" | cut -d= -f2-)"
  if [ "$(grep -c -E '^[0-9a-f]{64}$' <<<"$values")" = 2 ] && [ "$(sort -u <<<"$values" | wc -l)" = 2 ]; then
    ok "비밀 값 형식: 소문자 hex 64자 2개, 서로 다름('/'·공백 없음 — Neo4j NEO4J_AUTH 조건)"
  else
    bad "비밀 값 형식 오류(hex 64자 2개·서로 달라야 함). 값은 출력하지 않는다"
  fi
}

if [ "$SECRETS_ONLY" = 1 ]; then
  [ -n "$SECRETS" ] || { echo "--secrets-file이 필요합니다" >&2; exit 2; }
  check_secrets "$SECRETS"
  echo "RESULT $([ "$FAILS" = 0 ] && echo PASS || echo "FAIL ($FAILS)")"; [ "$FAILS" = 0 ]; exit $?
fi
[ -n "$BUNDLE" ] && [ -f "$BUNDLE/compose.yaml" ] || { echo "--bundle에 압축을 푼 번들 폴더를 지정하세요" >&2; exit 2; }
[ -n "$VENV_PY" ] || { echo "--python에 복원 venv의 python을 지정하세요" >&2; exit 2; }

# --- OS·사용자·잠금 경로 ------------------------------------------------------------------------------
if [ -r /etc/os-release ] && . /etc/os-release && [ "${ID:-}" = ubuntu ] && [ "${VERSION_ID:-}" = "24.04" ]; then
  ok "OS Ubuntu 24.04"
else
  note "OS가 Ubuntu 24.04로 확인되지 않음(${PRETTY_NAME:-알 수 없음})"
fi
[ "$(id -u)" != 0 ] && ok "root가 아닌 사용자($(id -un))" || bad "root로 실행하지 않는다(sudo 사용 시 HOME·잠금 경로가 바뀐다)"
if [ -n "${XDG_STATE_HOME:-}" ] && [ "${XDG_STATE_HOME#/}" != "$XDG_STATE_HOME" ]; then
  if [ -d "$XDG_STATE_HOME" ] && [ -w "$XDG_STATE_HOME" ]; then ok "XDG_STATE_HOME=$XDG_STATE_HOME (쓰기 가능)"
  else bad "XDG_STATE_HOME 폴더가 없거나 쓰기 불가: $XDG_STATE_HOME"; fi
else
  bad "XDG_STATE_HOME을 절대 경로로 고정한다(예: /opt/ssok/r3d/state). 실행마다 같은 잠금 파일을 써야 한다"
fi

# --- Docker ---------------------------------------------------------------------------------------------
if SERVER="$(docker version --format '{{.Server.Version}}' 2>/dev/null)"; then ok "Docker Engine $SERVER (현재 사용자 접근 가능)"
else bad "docker 명령 실패(데몬·docker 그룹 확인)"; fi
COMPOSE="$(docker compose version --short 2>/dev/null)" && ok "Docker Compose $COMPOSE" || bad "docker compose 플러그인 없음"
if docker info --format '{{json .DriverStatus}}' 2>/dev/null | grep -q 'io.containerd.snapshotter.v1'; then
  ok "containerd 이미지 저장소(고정 이미지 ID = digest 비교의 전제)"
else
  bad "containerd 이미지 저장소가 아님 → 래퍼의 이미지 ID 검사가 실패한다. 코드 수정이 아니라 Docker 설정으로 해결(A 담당 협의)"
fi

# --- 번들 compose.yaml 고정값 -----------------------------------------------------------------------------
CF="$BUNDLE/compose.yaml"
grep -q -E "^name: $PROJECT\$" "$CF" && ok "compose 프로젝트 이름 $PROJECT" || bad "compose 프로젝트 이름이 $PROJECT 가 아님"
grep -q "\"127.0.0.1:$QPORT:6333\"" "$CF" && grep -q "\"127.0.0.1:$BPORT:7687\"" "$CF" \
  && ok "compose 포트 127.0.0.1:$QPORT·$BPORT (루프백만)" || bad "compose 포트가 고정값과 다름"
grep -q "@${QIMAGE}" "$CF" && grep -q "@${NIMAGE}" "$CF" && ok "compose 이미지 digest = 프로필 이미지 ID" || bad "compose 이미지 digest가 프로필과 다름"
grep -q 'restart: "no"' "$CF" && ok "compose restart: \"no\" (변경 없음)" || bad "compose restart 정책이 다름"

# --- 충돌: 새 빈 환경이어야 한다 --------------------------------------------------------------------------
[ -z "$(docker ps -a -q --filter "label=com.docker.compose.project=$PROJECT")" ] && ok "프로젝트 컨테이너 없음" || bad "$PROJECT 컨테이너가 이미 있음 → 정리하지 말고 멈춘다"
[ -z "$(docker volume ls -q --filter "label=com.docker.compose.project=$PROJECT")" ] && [ -z "$(docker volume ls -q | grep "^${PROJECT}_" || true)" ] \
  && ok "프로젝트 볼륨 없음" || bad "$PROJECT 볼륨이 이미 있음 → 정리하지 말고 멈춘다"
[ -z "$(docker network ls --format '{{.Name}}' | grep "^${PROJECT}" || true)" ] && ok "프로젝트 네트워크 없음" || bad "$PROJECT 네트워크가 이미 있음"
# `docker ps --filter publish`는 실행 중인 컨테이너만 잡는다(2026-12-02 확인). 정지된 컨테이너의 포트 예약(HostConfig)도 본다.
ALL_BINDINGS="$(docker ps -a -q | xargs -r docker inspect --format '{{.Name}} {{json .HostConfig.PortBindings}}' 2>/dev/null)"
for port in "$QPORT" "$BPORT"; do
  [ -z "$(docker ps -a -q --filter "publish=$port")" ] && ok "포트 $port 게시 중인 실행 컨테이너 없음" || bad "포트 $port 를 게시한 실행 컨테이너가 있음"
  holders="$(grep -E "\"HostPort\":\"$port\"" <<<"$ALL_BINDINGS" | cut -d' ' -f1 | tr '\n' ' ')"
  [ -z "$holders" ] && ok "포트 $port 예약한 컨테이너 없음(정지 포함)" || bad "포트 $port 를 예약한 컨테이너(정지 포함): $holders"
  if command -v ss >/dev/null 2>&1; then
    ss -ltnH "sport = :$port" | grep -q . && bad "포트 $port 가 이미 열려 있음" || ok "포트 $port 열려 있지 않음"
  else note "ss 없음: 포트 $port 수신 여부 미확인"; fi
done

# --- 인증 변수: 현재 셸에는 없어야 한다(값은 출력하지 않음) -------------------------------------------------
leaked=""
for name in $FOREIGN_ENVS "$QKEY_ENV" "$NPW_ENV"; do [ -n "${!name:-}" ] && leaked="$leaked $name"; done
[ -z "$leaked" ] && ok "외부·공유·복원 인증 변수가 현재 셸에 없음(복원 단계마다 서브셸에서만 읽는다)" || bad "현재 셸에 인증 변수가 있음(이름만):$leaked"
[ -n "$SECRETS" ] && check_secrets "$SECRETS"

# --- 복원 venv -----------------------------------------------------------------------------------------
if VER="$("$VENV_PY" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 2>/dev/null)"; then
  case "$VER" in 3.13.*) ok "복원 venv Python $VER (검증 환경 3.13.15)" ;; *) bad "복원 venv Python이 3.13이 아님: $VER" ;; esac
  "$VENV_PY" -I -B -c 'import qdrant_client, neo4j, requests' 2>/dev/null && ok "복원 의존성 import(qdrant_client·neo4j·requests)" || bad "복원 의존성 import 실패"
  "$VENV_PY" -m pip check >/dev/null 2>&1 && ok "pip check" || bad "pip check 실패"
  LOCK="$(XDG_STATE_HOME="${XDG_STATE_HOME:-}" "$VENV_PY" -I -B - "$SOURCE" <<'PY' 2>/dev/null
import os, sys
sys.path.insert(0, sys.argv[1]); os.environ["LIFEPOLICY_DATASET_DIR"] = sys.argv[1] + "/data/releases/v1.4.0-candidate"
from scripts import restore_r3_isolated as w
print(w.default_lock_path())
PY
)" && ok "실행 잠금 파일 경로: $LOCK" || bad "래퍼 import 실패(잠금 경로 확인 불가)"
else
  bad "복원 venv python 실행 불가: $VENV_PY"
fi

# --- 고정 이미지(받았다면) -----------------------------------------------------------------------------
for pair in "qdrant/qdrant:v1.12.4@$QIMAGE $QIMAGE" "neo4j:5.26-community@$NIMAGE $NIMAGE"; do
  set -- $pair
  if id_now="$(docker image inspect --format '{{.Id}}' "$1" 2>/dev/null)"; then
    [ "$id_now" = "$2" ] && ok "이미지 ID 일치: ${1%%@*}" || bad "이미지 ID 불일치: ${1%%@*} ($id_now) → containerd 저장소 확인"
  elif [ "$REQUIRE_IMAGES" = 1 ]; then bad "고정 이미지가 아직 없음: ${1%%@*} (docker pull 후 다시 실행)"
  else note "고정 이미지 미수신: ${1%%@*} (pull 후 --require-images로 다시 확인)"; fi
done

# --- 자원 -----------------------------------------------------------------------------------------------
root_dir="$(docker info --format '{{.DockerRootDir}}' 2>/dev/null || echo /var/lib/docker)"
free_gb="$(df -BG --output=avail "$root_dir" 2>/dev/null | tail -1 | tr -dc '0-9')"
[ -n "$free_gb" ] && [ "$free_gb" -ge "$MIN_DOCKER_DISK_GB" ] && ok "Docker 디스크 여유 ${free_gb}GB" || note "Docker 디스크 여유 확인 필요(${free_gb:-?}GB < ${MIN_DOCKER_DISK_GB}GB?)"
mem_gb="$(awk '/MemAvailable/ {printf "%d", $2/1048576}' /proc/meminfo 2>/dev/null)"
[ -n "$mem_gb" ] && [ "$mem_gb" -ge "$MIN_AVAILABLE_MEM_GB" ] && ok "가용 메모리 ${mem_gb}GB" || note "가용 메모리 확인 필요(${mem_gb:-?}GB)"

echo "RESULT $([ "$FAILS" = 0 ] && echo PASS || echo "FAIL ($FAILS)")"
[ "$FAILS" = 0 ]
