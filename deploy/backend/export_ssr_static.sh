#!/usr/bin/env bash
# Django 정적 파일을 이미지에서 호스트 폴더로 내보낸다 (Issue #213).
#
#   deploy/backend/export_ssr_static.sh <django 이미지> [대상 폴더]
#   예: deploy/backend/export_ssr_static.sh ssok-django:213-local /opt/ssok/deploy/ssr-static
#
# 설계
# - 이미지가 빌드 때 모은 /app/web_ssr/staticfiles를 정본으로 쓴다(코드와 같은 버전).
# - 대상 폴더(STATIC_ROOT 아님) 대신 같은 부모 아래 새 임시 폴더에 먼저 내보내고, 이미지 안에서 만든 SHA-256 목록으로
#   검증한다. 검증이 실패하면 대상 폴더는 건드리지 않는다(기존 정적 파일 보존).
# - 대상 폴더를 이름 바꾸기로 교체하지 않는다. Caddy 컨테이너의 bind mount는 시작할 때의 폴더를 계속 가리키므로,
#   교체하면 Caddy를 재시작할 때까지 옛 파일이 보인다. 그래서 같은 폴더 안의 내용을 갱신(복사 + 없어진 파일 삭제)한다.
# - 갱신 직전 내용을 <부모>/.ssr-static.prev 에 복사해 둔다(직전 1개만 보관).
# - 컨테이너는 현재 사용자 UID:GID(--user)로 실행해 호스트 파일 소유자가 배포 사용자가 되게 한다.
#   이미지 UID 10001과 호스트 폴더 권한을 맞출 필요가 없다. 파일 644·폴더 755로 둬 Caddy(ro 마운트)가 읽는다.
# - 네트워크 없이 실행한다(--network none). 비밀값이 필요 없다(collectstatic은 빌드 때 끝났다).
set -euo pipefail

IMAGE="${1:?사용법: export_ssr_static.sh <django 이미지> [대상 폴더]}"
TARGET="${2:-/opt/ssok/deploy/ssr-static}"
IMAGE_STATIC_ROOT="/app/web_ssr/staticfiles"

TARGET="${TARGET%/}"
PARENT="$(dirname "$TARGET")"
BACKUP="$PARENT/.ssr-static.prev"

[ -d "$PARENT" ] || { echo "부모 폴더가 없습니다: $PARENT" >&2; exit 1; }
mkdir -p "$TARGET"

STAGING="$(mktemp -d "$PARENT/.ssr-static.next.XXXXXX")"
MANIFEST="$(mktemp "$PARENT/.ssr-static.manifest.XXXXXX")"
TARGET_LIST="$(mktemp)"
STAGING_LIST="$(mktemp)"
KEEP_STAGING=0   # 검증 실패 때만 1: 원인 확인용으로 임시 폴더·목록을 남긴다
cleanup() {
  rm -f "$TARGET_LIST" "$STAGING_LIST"
  if [ "$KEEP_STAGING" = 0 ]; then rm -rf "$STAGING" "$MANIFEST"; fi
}
trap cleanup EXIT

echo "1) 이미지에서 SHA-256 목록 만들기: $IMAGE"
docker run --rm --network none --entrypoint sh "$IMAGE" -c \
  "cd '$IMAGE_STATIC_ROOT' && find . -type f -print0 | sort -z | xargs -0 sha256sum" > "$MANIFEST"
EXPECTED_COUNT="$(wc -l < "$MANIFEST" | tr -d ' ')"
[ "$EXPECTED_COUNT" -gt 0 ] || { echo "이미지에 정적 파일이 없습니다 → 중단 (대상 유지)" >&2; exit 1; }

echo "2) 임시 폴더로 내보내기: $STAGING"
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$STAGING:/export" --entrypoint sh "$IMAGE" -c \
  "cp -R '$IMAGE_STATIC_ROOT'/. /export/"

echo "3) 임시 폴더 검증 ($EXPECTED_COUNT개)"
ACTUAL_COUNT="$(find "$STAGING" -type f | wc -l | tr -d ' ')"
if [ "$ACTUAL_COUNT" != "$EXPECTED_COUNT" ] || ! (cd "$STAGING" && sha256sum --check --quiet "$MANIFEST"); then
  KEEP_STAGING=1
  echo "검증 실패(파일 $ACTUAL_COUNT/$EXPECTED_COUNT) → 대상 폴더는 바꾸지 않았습니다. 확인용으로 남김: $STAGING" >&2
  exit 1
fi

echo "4) 직전 내용 보관: $BACKUP"
rm -rf "$BACKUP"
cp -a "$TARGET" "$BACKUP"

echo "5) 대상 폴더 안에서 갱신 (폴더 자체는 교체하지 않음): $TARGET"
cp -R "$STAGING"/. "$TARGET"/
(cd "$TARGET" && find . -type f | sort) > "$TARGET_LIST"
(cd "$STAGING" && find . -type f | sort) > "$STAGING_LIST"
comm -23 "$TARGET_LIST" "$STAGING_LIST" | while IFS= read -r stale; do
  echo "   없어진 파일 삭제: $stale"
  rm -f "$TARGET/$stale"
done
find "$TARGET" -mindepth 1 -type d -empty -delete
chmod -R u=rwX,go=rX "$TARGET"

echo "6) 대상 폴더 최종 검증"
FINAL_COUNT="$(find "$TARGET" -type f | wc -l | tr -d ' ')"
if [ "$FINAL_COUNT" != "$EXPECTED_COUNT" ] || ! (cd "$TARGET" && sha256sum --check --quiet "$MANIFEST"); then
  KEEP_STAGING=1
  echo "최종 검증 실패(파일 $FINAL_COUNT/$EXPECTED_COUNT). 직전 내용: $BACKUP, 새 내용: $STAGING" >&2
  exit 1
fi

echo "완료: $TARGET ($FINAL_COUNT개, 이미지 $IMAGE 와 SHA-256 일치)"
