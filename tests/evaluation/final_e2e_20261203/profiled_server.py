"""부하 측정용: 백엔드 코드를 바꾸지 않고 단계별 시간을 기록하는 /api/ask 서버.

backend.api.main.create_app에 시간을 재는 래퍼(검색 Lock·검색 세션·Checker·Generator)를 넘긴다.
요청 헤더 X-Eval-Id로 요청과 단계 기록을 짝짓고, GET /__eval/stages로 기록을 돌려준다.
평가 전용이며 서비스 코드에 포함하지 않는다.

    python profiled_server.py --port 18322   (저장소 루트에서, .env 사용)
"""
from __future__ import annotations

import argparse
import contextvars
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import uvicorn  # noqa: E402
from database import embedding  # noqa: E402

embedding.load_env_file()

import backend.api.main as main  # noqa: E402

EVAL_ID: contextvars.ContextVar[str | None] = contextvars.ContextVar("eval_id", default=None)
STAGES: dict[str, dict] = {}
_guard = threading.Lock()


def record() -> dict | None:
    key = EVAL_ID.get()
    if key is None:
        return None
    with _guard:
        return STAGES.setdefault(key, {"lock_wait": 0.0, "search": [], "check": 0.0, "generate": 0.0,
                                       "check_calls": 0, "generate_calls": 0})


class TimedLock:
    """create_app 안의 검색 Lock 대기 시간을 잰다."""

    def __init__(self):
        self._lock = threading.Lock()

    def __enter__(self):
        started = time.perf_counter()
        self._lock.acquire()
        rec = record()
        if rec is not None:
            rec["lock_wait"] += time.perf_counter() - started
        return self

    def __exit__(self, *exc):
        self._lock.release()
        return False


class TimedSession:
    def __init__(self, inner):
        self._inner = inner

    def search_policy_context(self, query, filters=None, k=10):
        started = time.perf_counter()
        result = self._inner.search_policy_context(query, filters=filters, k=k)
        rec = record()
        if rec is not None:
            lat = dict(result.get("latency_seconds") or {})
            lat["total"] = round(time.perf_counter() - started, 4)
            rec["search"].append(lat)
        return result

    def close(self):
        self._inner.close()

    def __getattr__(self, name):
        return getattr(self._inner, name)


def timed(fn, stage):
    def wrapper(*args, **kwargs):
        started = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            rec = record()
            if rec is not None:
                rec[stage] += time.perf_counter() - started
                rec[stage + "_calls"] += 1
    return wrapper


def build_app():
    main.Lock = TimedLock  # create_app 안에서 만드는 search_lock에만 쓰인다
    app = main.create_app(session_factory=lambda: TimedSession(main._new_search_session()),
                          check_fn=timed(main._check_eligibility, "check"),
                          generate_fn=timed(main._generate_answer, "generate"))

    @app.middleware("http")
    async def tag(request, call_next):
        token = EVAL_ID.set(request.headers.get("x-eval-id"))
        try:
            return await call_next(request)
        finally:
            EVAL_ID.reset(token)

    @app.get("/__eval/stages")
    def stages() -> dict:
        with _guard:
            return {k: {**v, "lock_wait": round(v["lock_wait"], 4), "check": round(v["check"], 4),
                        "generate": round(v["generate"], 4)} for k, v in STAGES.items()}

    return app


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=18322)
    args = ap.parse_args()
    uvicorn.run(build_app(), host="127.0.0.1", port=args.port, log_level="warning")
