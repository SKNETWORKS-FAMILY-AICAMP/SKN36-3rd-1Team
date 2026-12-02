"""Django 컨테이너 Health Check (Issue #213). 이미지 HEALTHCHECK가 30초마다 실행한다.

판정: 컨테이너 안에서 http://127.0.0.1:8001/policies/ 를 요청해 **404**가 오면 정상(종료 코드 0)이다.
- /policies/ 는 정책 ID가 없는 주소라 URL 단계에서 Django의 404 안내 화면(policies/error.html)을 그린다.
  FastAPI를 부르지 않으므로 FastAPI가 꺼져 있어도 Django 자체의 생존만 본다.
- 404 화면이 그려졌다는 것은 Gunicorn → Django 설정 → URL → 템플릿까지 정상이라는 뜻이다.

오판 방지
- ALLOWED_HOSTS: Host 헤더를 DJANGO_ALLOWED_HOSTS의 첫 번째 값으로 보낸다. 허용되지 않은 Host면 Django가
  400을 돌려주므로 "설정은 틀렸는데 healthy"가 되지 않는다.
- HTTPS 리다이렉트: DJANGO_SECURE_HTTPS=true면 Django는 http 요청을 301로 돌려보낸다. 운영에서는 Caddy가
  TLS를 끝내고 X-Forwarded-Proto: https를 붙이므로, 여기서도 같은 헤더를 보내 운영과 같은 경로로 확인한다.
  (DJANGO_SECURE_HTTPS=false면 Django가 이 헤더를 무시한다.)
"""

import http.client
import os
import sys

PORT = 8001
PROBE_PATH = "/policies/"
EXPECTED_STATUS = 404
TIMEOUT_SECONDS = 3
# web_ssr/config/settings.py의 DJANGO_ALLOWED_HOSTS 기본값과 같다.
DEFAULT_ALLOWED_HOSTS = "127.0.0.1,localhost"


def probe_host() -> str:
    """DJANGO_ALLOWED_HOSTS의 첫 번째 구체적인 호스트. '.example.com'은 'example.com', '*'만 있으면 localhost."""
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", DEFAULT_ALLOWED_HOSTS).split(","):
        host = host.strip().lstrip(".")
        if host and host != "*":
            return host
    return "localhost"


def main() -> int:
    connection = http.client.HTTPConnection("127.0.0.1", PORT, timeout=TIMEOUT_SECONDS)
    try:
        connection.request("GET", PROBE_PATH, headers={"Host": probe_host(), "X-Forwarded-Proto": "https"})
        status = connection.getresponse().status
    except OSError as error:
        print(f"unhealthy: 연결 실패 ({type(error).__name__})")
        return 1
    finally:
        connection.close()
    if status != EXPECTED_STATUS:
        print(f"unhealthy: {PROBE_PATH} 응답 {status} (기대 {EXPECTED_STATUS})")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
