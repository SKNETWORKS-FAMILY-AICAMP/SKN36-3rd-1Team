# syntax=docker/dockerfile:1
#
# SSOK Django(정책 상세 SSR) 운영 이미지 (Issue #213)
#
# 빌드 (저장소 루트에서, BuildKit 필요):
#   docker build -f deploy/backend/django.Dockerfile -t ssok-django:<태그> .
#
# - FastAPI 이미지(deploy/backend/fastapi.Dockerfile)와 같은 구조다: 같은 베이스 이미지 digest, 2단계 빌드,
#   고정 목록 설치(--no-deps + pip check), 일반 사용자 실행, Dockerfile 전용 ignore 파일(허용 목록).
# - 비밀정보(DJANGO_SECRET_KEY 등)는 이미지에 넣지 않는다. 실행할 때 환경 변수로 주입한다.
#   운영 필수 값: DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS, SSR_FASTAPI_BASE_URL(예: http://fastapi:8000),
#   SSR_REACT_BASE_URL, DJANGO_SECURE_HTTPS(HTTPS 배포에서 true). DJANGO_DEBUG를 비우면 false다.
# - 정적 파일은 빌드할 때 이미지 안(/app/web_ssr/staticfiles)에 모아 둔다. 호스트 폴더로 내보내는 방법은
#   아래 "정적 파일" 주석을 본다.

# 베이스 이미지: FastAPI 이미지와 같은 Python 3.13.15 slim(trixie). digest는 2026-12-02 레지스트리 조회 값이다.
ARG PYTHON_IMAGE=python:3.13.15-slim-trixie@sha256:7c61056e61ac89e852de05f3dc6fa51a6dd2181797bceed46aa725dd7cb2cd3b

# ---------------------------------------------------------------------------
# 1단계(builder): 의존성만 가상환경(/opt/venv)에 설치한다.
# ---------------------------------------------------------------------------
FROM ${PYTHON_IMAGE} AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv

# 고정 목록만 설치하고(--no-deps), wheel만 받고(--only-binary), 빠진 의존성이 있으면 멈춘다(pip check).
RUN --mount=type=bind,source=deploy/backend/requirements.django.txt,target=/tmp/requirements.django.txt \
    /opt/venv/bin/pip install --no-deps --only-binary=:all: -r /tmp/requirements.django.txt \
    && /opt/venv/bin/pip check

# ---------------------------------------------------------------------------
# 2단계(runtime): Django 코드·템플릿·정적 파일과 1단계의 가상환경만 담는다.
# ---------------------------------------------------------------------------
FROM ${PYTHON_IMAGE} AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}" \
    DJANGO_SETTINGS_MODULE=config.settings

# FastAPI 이미지와 같은 UID/GID(10001)의 일반 사용자. 호스트 폴더 권한을 맞출 때 기준이 된다.
RUN groupadd --system --gid 10001 ssok \
    && useradd --system --uid 10001 --gid ssok --no-create-home --home-dir /nonexistent \
       --shell /usr/sbin/nologin ssok

COPY --from=builder /opt/venv /opt/venv

# Django 실행에 필요한 것만 복사한다: manage.py, config/(settings·urls·wsgi), policies/(views·services·
# templates·static). 테스트(policies/tests, config/settings_test.py)와 web_ssr/.env는 ignore 파일이 뺀다.
WORKDIR /app/web_ssr
COPY web_ssr/manage.py /app/web_ssr/manage.py
COPY web_ssr/config/ /app/web_ssr/config/
COPY web_ssr/policies/ /app/web_ssr/policies/

# 정적 파일 (빌드할 때 수집)
# - STATIC_ROOT(/app/web_ssr/staticfiles)에 모은다. 이미지 안의 코드와 정적 파일 버전이 항상 같다.
# - collectstatic은 settings를 읽으므로 SECRET_KEY가 필요하다(DEBUG=false). 운영 키가 아니라 이 RUN 안에서만
#   만드는 임시 값을 쓴다. 값은 출력·저장되지 않고 이미지 기록(history)에는 명령 문자열만 남는다.
# - root로 실행해 파일 소유자를 root로 둔다(앱 사용자는 읽기만 가능).
# - 호스트(/opt/ssok/deploy/ssr-static)로 내보낼 때는 이 폴더 위에 bind mount를 겹치지 말고(겹치면 이미지의
#   파일이 가려진다) 별도 경로에 마운트해 복사한다. 예:
#     docker run --rm --network none --user "$(id -u):$(id -g)" \
#       -v /opt/ssok/deploy/ssr-static:/export ssok-django:<태그> \
#       sh -c 'cp -R /app/web_ssr/staticfiles/. /export/'
RUN DJANGO_DEBUG=false \
    DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')" \
    python manage.py collectstatic --noinput

# Health Check 스크립트 (실행 시 필요하므로 이미지에 넣는다. 읽기 전용)
COPY deploy/backend/django_healthcheck.py /usr/local/share/ssok/django_healthcheck.py

USER ssok

# 빌드 중 자체 점검: .env 없음, DEBUG=false check, 정적 파일 누락·불일치 없음, 404 안내 화면.
# FastAPI·DB에 접속하지 않는다. 점검 스크립트는 bind mount로만 읽어 이미지에 남기지 않는다.
RUN --mount=type=bind,source=deploy/backend/check_django_image.py,target=/tmp/check_django_image.py \
    python /tmp/check_django_image.py /app/web_ssr

EXPOSE 8001

# /policies/(정책 ID 없음)가 404 안내 화면이면 정상. FastAPI를 부르지 않는다.
# Host·X-Forwarded-Proto 처리 이유는 django_healthcheck.py 주석을 본다. compose에서 다시 정의하면 그 값이 우선한다.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "/usr/local/share/ssok/django_healthcheck.py"]

# Gunicorn (기존 WSGI 진입점 config.wsgi:application)
# - gthread worker 2개 × 스레드 4개 = 동시 요청 8개. 상세 페이지는 FastAPI 응답을 기다리는 시간이 대부분이라
#   스레드로 대기를 겹치고, worker를 2개 두어 한 worker가 재시작돼도 다른 worker가 응답한다.
# - --timeout 30: worker가 master에 생존 신호를 30초 동안 보내지 못하면 재시작한다(멈춘 worker 감지).
#   gthread는 요청을 별도 스레드에서 처리하고 메인 루프가 약 1초마다 신호를 보내므로, 이 값은 요청 하나의 제한
#   시간이 아니다. 요청 시간 상한은 Django의 FastAPI 호출 제한(연결 3초·읽기 10초, settings)과 Caddy가 정한다.
# - --keep-alive 5: 프록시(Caddy)와의 유휴 연결 유지 시간. Caddy 설정과 함께 맞춘다.
# - --worker-tmp-dir /dev/shm: worker 생존 신호 파일을 메모리에 둔다(컨테이너 디스크 쓰기 지연으로 인한 오판 방지).
# - --no-control-socket: Gunicorn 25+의 제어 소켓(gunicornc용, 기본 경로 ~/.gunicorn/gunicorn.ctl)을 끈다.
#   이 인터페이스는 쓰지 않고, 실행 사용자 홈(/nonexistent)에 만들 수 없어 매번 ERROR 로그가 남았다(2026-12-02 확인).
# - 로그는 stdout/stderr("-")로 내보내 docker logs로 본다.
# - 설정 변경: 아래 CMD에 적은 인자는 GUNICORN_CMD_ARGS보다 우선한다(Gunicorn이 명령줄 인자를 마지막에 적용,
#   gunicorn/app/base.py 확인). 그래서 GUNICORN_CMD_ARGS로는 CMD에 없는 설정만 추가할 수 있고, worker·thread 수 등
#   CMD에 있는 값을 바꾸려면 compose의 command로 CMD 전체를 다시 지정한다. 프록시 신뢰 범위는 FORWARDED_ALLOW_IPS.
CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8001", \
     "--worker-class", "gthread", "--workers", "2", "--threads", "4", \
     "--timeout", "30", "--graceful-timeout", "20", "--keep-alive", "5", \
     "--worker-tmp-dir", "/dev/shm", "--no-control-socket", \
     "--access-logfile", "-", "--error-logfile", "-"]
