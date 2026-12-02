# syntax=docker/dockerfile:1
#
# SSOK FastAPI 운영 이미지 (Issue #213)
#
# 빌드 (저장소 루트에서, BuildKit 필요 — Docker Engine 23 이상 기본값):
#   docker build -f deploy/backend/fastapi.Dockerfile -t ssok-fastapi:<태그> .
#
# - 빌드 컨텍스트는 저장소 루트(.)다. 이미지에 들어갈 파일은 이 Dockerfile 전용 ignore 파일
#   (deploy/backend/fastapi.Dockerfile.dockerignore)이 허용 목록 방식으로 정한다. 루트 .dockerignore는 쓰지 않는다.
# - 비밀정보(.env, API 키, DB 비밀번호)는 이미지에 넣지 않는다. 실행할 때 compose env_file 등으로 주입한다.
# - DB·Ollama·LLM 주소는 환경 변수(QDRANT_URL, NEO4J_URI, OLLAMA_BASE_URL, OPENAI_API_KEY 등)로만 정한다.

# 베이스 이미지: 로컬 검증 환경과 같은 Python 3.13.15, Debian trixie slim.
# digest는 2026-12-02 레지스트리 조회 값(docker buildx imagetools inspect, PYTHON_VERSION=3.13.15 확인)이다.
# 태그만 쓰면 다시 받을 때 내용이 바뀔 수 있어 digest로 고정한다.
ARG PYTHON_IMAGE=python:3.13.15-slim-trixie@sha256:7c61056e61ac89e852de05f3dc6fa51a6dd2181797bceed46aa725dd7cb2cd3b

# ---------------------------------------------------------------------------
# 1단계(builder): 의존성만 가상환경(/opt/venv)에 설치한다. pip 작업 흔적은 실행 이미지로 가져가지 않는다.
# ---------------------------------------------------------------------------
FROM ${PYTHON_IMAGE} AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv

# 고정 목록만 설치한다.
# --no-deps        : 목록에 적은 버전 외의 패키지를 자동으로 끌어오지 않는다.
# --only-binary    : 미리 빌드된 wheel만 받는다(컴파일러 불필요, 소스 빌드로 결과가 달라지는 일 방지).
# pip check        : 목록에 빠진 하위 의존성이나 버전 충돌이 있으면 여기서 빌드를 멈춘다.
# requirements 파일은 bind mount로만 읽어 이미지 층에 남기지 않는다.
RUN --mount=type=bind,source=deploy/backend/requirements.fastapi.txt,target=/tmp/requirements.fastapi.txt \
    /opt/venv/bin/pip install --no-deps --only-binary=:all: -r /tmp/requirements.fastapi.txt \
    && /opt/venv/bin/pip check

# ---------------------------------------------------------------------------
# 2단계(runtime): 실행에 필요한 코드·데이터와 1단계의 가상환경만 담는다.
# ---------------------------------------------------------------------------
FROM ${PYTHON_IMAGE} AS runtime

# PYTHONDONTWRITEBYTECODE: 읽기 전용 앱 폴더에 .pyc를 쓰려 하지 않게 한다.
# PYTHONUNBUFFERED       : 로그를 버퍼 없이 바로 출력해 docker logs에서 즉시 보이게 한다.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}"

# 일반 사용자(UID 10001)로 실행한다. 로그인 셸·홈 폴더는 만들지 않는다.
RUN groupadd --system --gid 10001 ssok \
    && useradd --system --uid 10001 --gid ssok --no-create-home --home-dir /nonexistent \
       --shell /usr/sbin/nologin ssok

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv

# 실행 중 실제로 읽는 코드·데이터만 복사한다(2026-12-02 import·파일 열기 추적 결과).
# - backend/, ai/          : API·RAG·LLM 코드, 시스템 프롬프트
# - database/              : 검색·임베딩 코드 + data_quality/ 정적 품질 플래그(neo4j_semantic_flags_v1_4_0.json)
# - data/releases/v1.4.0-candidate/ : 서비스 기준 릴리스(정책 목록·검색 보조 데이터, manifest 해시 검증 대상)
# 파일 소유자는 root로 두어 앱(ssok 사용자)이 코드·데이터를 고칠 수 없게 한다(읽기만 가능).
COPY backend/ /app/backend/
COPY database/ /app/database/
COPY ai/ /app/ai/
COPY data/releases/v1.4.0-candidate/ /app/data/releases/v1.4.0-candidate/

USER ssok

# 빌드 중 자체 점검: .env 없음, 앱 import, 품질 플래그 적용, 정책 목록 manifest 검증.
# 네트워크·DB·LLM에 접속하지 않는다. 점검 스크립트는 bind mount로만 읽어 이미지에 남기지 않는다.
RUN --mount=type=bind,source=deploy/backend/check_fastapi_image.py,target=/tmp/check_fastapi_image.py \
    python /tmp/check_fastapi_image.py /app

EXPOSE 8000

# 프로세스 생존 확인용. /health의 ready 값은 첫 검색이 성공해야 true가 되므로 여기서는 HTTP 200만 본다.
# 실제 검색 준비 여부(readiness)는 배포 후 별도 점검으로 확인한다. compose에서 다시 정의하면 그 값이 우선한다.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status == 200 else 1)"]

# worker 1개: 검색 세션·정책 목록 캐시·검색 잠금이 프로세스마다 따로 생기므로, 하나로 두어 상태를 일관되게 한다.
# 0.0.0.0: 컨테이너 밖(같은 Docker 네트워크의 Caddy·Django)에서 접속할 수 있게 한다. 호스트 포트 게시는 compose가 정한다.
CMD ["uvicorn", "backend.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
