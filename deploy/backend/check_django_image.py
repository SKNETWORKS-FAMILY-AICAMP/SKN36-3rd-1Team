"""Django 운영 이미지 빌드 중 자체 점검 (Issue #213).

django.Dockerfile이 collectstatic 직후 이미지 안에서 한 번 실행한다. FastAPI·DB에 접속하지 않는다.
하나라도 실패하면 빌드를 멈춘다.

    python check_django_image.py /app/web_ssr

확인 항목
1. 비밀 파일(web_ssr/.env)이 이미지에 없다.
2. 운영 설정(DJANGO_DEBUG=false)으로 Django가 뜨고 manage.py check를 통과한다.
3. 앱 정적 파일(policies/static/) 전부가 STATIC_ROOT에 같은 내용으로 모였다(누락·변조 없음).
4. 정책 ID가 없는 주소(/policies/)에 404 안내 화면을 그리고, 그 화면이 /ssr-static/ 주소의 CSS를 가리킨다.

이 프로세스에만 빌드 전용 임시 SECRET_KEY를 만들어 넣는다. 값은 출력하지 않고 이미지에 남지 않는다.
"""

import hashlib
import os
import secrets
import sys
from pathlib import Path

CHECK_HOST = "testserver"            # Django 테스트 클라이언트의 기본 Host
PROBE_PATH = "/policies/"
EXPECTED_CSS = b"/ssr-static/policies/detail.css"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(app_dir: str) -> int:
    root = Path(app_dir).resolve()

    # 1. 비밀 파일: settings._load_local_env()가 읽는 web_ssr/.env가 없어야 한다.
    if (root / ".env").exists():
        print("FAIL: 이미지에 web_ssr/.env가 들어 있습니다 (비밀정보는 실행할 때 환경 변수로 넣는다)")
        return 1

    # 2. 운영 설정 그대로 읽는다. 키·호스트만 이 점검 프로세스 전용 값이다.
    os.environ["DJANGO_DEBUG"] = "false"
    os.environ["DJANGO_SECRET_KEY"] = secrets.token_urlsafe(50)
    os.environ["DJANGO_ALLOWED_HOSTS"] = CHECK_HOST
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    sys.path.insert(0, str(root))

    import django
    from django.conf import settings
    from django.core.management import call_command

    django.setup()
    if settings.DEBUG:
        print("FAIL: DEBUG가 꺼지지 않았습니다")
        return 1
    call_command("check")

    # 3. 정적 파일: 원본(policies/static) 파일마다 STATIC_ROOT의 같은 경로에 같은 내용이 있어야 한다.
    source_dir = root / "policies" / "static"
    static_root = Path(settings.STATIC_ROOT)
    sources = sorted(path.relative_to(source_dir) for path in source_dir.rglob("*") if path.is_file())
    collected = sorted(path.relative_to(static_root) for path in static_root.rglob("*") if path.is_file())
    broken = [str(rel) for rel in sources
              if not (static_root / rel).is_file() or sha256(static_root / rel) != sha256(source_dir / rel)]
    if not sources or broken:
        print(f"FAIL: 정적 파일 누락·불일치: {broken or '원본 없음'}")
        return 1

    # 4. 404 안내 화면 (FastAPI를 부르지 않는 주소)
    from django.test import Client

    response = Client().get(PROBE_PATH)
    if response.status_code != 404 or EXPECTED_CSS not in response.content:
        print(f"FAIL: {PROBE_PATH} 응답 {response.status_code}, CSS 주소 포함={EXPECTED_CSS in response.content}")
        return 1

    print(f"OK: DEBUG=false check 통과, 정적 파일 {len(collected)}개 수집({', '.join(map(str, collected))}), "
          f"{PROBE_PATH} 404 안내 화면")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("사용법: python check_django_image.py <web_ssr 경로>")
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
