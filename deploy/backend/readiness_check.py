"""SSOK 백엔드 검색 준비(readiness) 점검 (Issue #213). LLM은 호출하지 않는다.

FastAPI 컨테이너 안에서 표준입력으로 실행한다(이미지를 바꾸지 않고, 실제 운영 설정·네트워크 그대로 확인):

    docker compose -f deploy/backend/compose.deploy.yaml --env-file <compose.deploy.env> \
        exec -T fastapi python - < deploy/backend/readiness_check.py

이미지 healthcheck(/health 200)는 "프로세스 생존"만 본다. /health의 ready는 실제 검색이 한 번 성공해야 true가
되므로 생존 판정에 쓰지 않는다. 이 스크립트는 그 다음 단계를 따로 확인한다.

    1. db       Qdrant 검색 컬렉션 Point 수 = 색인 기대값, Neo4j 노드·관계 수 = 릴리스 파일 (읽기만)
    2. ollama   Ollama 서버 응답
    3. model    검색 프로필의 임베딩 모델이 설치돼 있고 digest가 기록값과 같다
    4. embed    질의 1건 임베딩(모델 로딩 포함), 차원 = 프로필 차원
    5. search   Hybrid 검색 1회(Qdrant + Neo4j + 임베딩)가 정책 1건 이상을 돌려준다 → 이후 /health ready와 별개

모든 단계가 PASS면 종료 코드 0, 하나라도 FAIL이면 1. 비밀값(키·비밀번호)은 출력하지 않는다.
모델 digest 기록값 출처: docs/development/ISSUE91_R2_RESTORE_VALIDATION_20261119.md (R2 기록), ISSUE105 R3 Runbook §5.9.5.
과거 B2 벡터를 만든 실행의 모델 digest는 기록되지 않았다(ISSUE105 R3 Runbook §5.5.1). 일치해도 "기록값과 같은 모델"까지만 말할 수 있다.
"""

import json
import sys
import time
import urllib.request

APP_ROOT = "/app"
sys.path.insert(0, APP_ROOT)

from database import embedding as em  # noqa: E402
from database import full_index as fi  # noqa: E402
from database import hybrid_search as hs  # noqa: E402
from database.neo4j import load_graph as lg  # noqa: E402

RECORDED_MODEL_DIGEST = "ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d"
SMOKE_QUERY = "청년 월세 지원"          # 정책 사실을 단정하지 않는 일반 검색어. 결과가 1건 이상인지만 본다
SMOKE_K = 3
EMBED_PROBE_TEXT = "검색 준비 확인"
OLLAMA_TIMEOUT_SECONDS = 10
SAFE_MESSAGE_TYPES = (hs.HybridSearchBackendError, hs.SearchProfileError, em.EmbeddingError, AssertionError)

results: list[tuple[str, str, str]] = []


def record(stage: str, ok: bool, detail: str) -> bool:
    results.append((stage, "PASS" if ok else "FAIL", detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {stage}: {detail}", flush=True)
    return ok


def failure_detail(error: BaseException) -> str:
    # 프로젝트 예외는 비밀값을 넣지 않도록 만들어져 있다. 그 밖의 예외는 종류 이름만 남긴다.
    if isinstance(error, SAFE_MESSAGE_TYPES):
        return f"{type(error).__name__}: {str(error)[:300]}"
    return type(error).__name__


def ollama_get(base_url: str, path: str) -> dict:
    with urllib.request.urlopen(f"{base_url}{path}", timeout=OLLAMA_TIMEOUT_SECONDS) as response:
        return json.load(response)


def check_db(session: hs.HybridSearchSession) -> bool:
    try:
        expected_points = fi.FULL_INDEX_CONFIGS[session.settings["index_config"]]["expected_chunks"]
        points = session.client.count(session.collection, exact=True).count
        assert points == expected_points, f"{session.collection} Point {points} ≠ 기대 {expected_points}"
        graph = lg.read_graph_input()
        expected_nodes = sum(len(rows) for rows in graph.nodes_by_label.values())
        expected_relationships = len(graph.relationships)
        totals = session.runner.read_rows(lg.QUERY_TOTAL_COUNTS)[0]
        assert (totals["nodes"], totals["relationships"]) == (expected_nodes, expected_relationships), (
            f"Neo4j {totals['nodes']}/{totals['relationships']} ≠ 릴리스 {expected_nodes}/{expected_relationships}")
        return record("db", True, f"Qdrant {session.collection} {points} Point, "
                                  f"Neo4j {totals['nodes']}노드/{totals['relationships']}관계 (릴리스와 일치)")
    except Exception as error:  # 단계 실패를 기록하고 다음 단계도 확인한다
        return record("db", False, failure_detail(error))


def check_ollama(base_url: str) -> bool:
    try:
        version = ollama_get(base_url, "/api/version").get("version")
        return record("ollama", True, f"서버 응답, 버전 {version}")
    except Exception as error:
        return record("ollama", False, failure_detail(error))


def check_model(base_url: str, model: str) -> bool:
    try:
        models = ollama_get(base_url, "/api/tags").get("models", [])
        found = next((item for item in models if item.get("name") == model), None)
        assert found is not None, f"모델 {model} 없음 (설치된 모델 {len(models)}개). 모델 준비 절차를 실행한다"
        digest = found.get("digest", "")
        assert digest == RECORDED_MODEL_DIGEST, (
            f"{model} digest {digest[:12]}… ≠ 기록값 {RECORDED_MODEL_DIGEST[:12]}… (다른 모델 빌드, 팀 확인 필요)")
        return record("model", True, f"{model} 설치됨, digest {digest[:12]}… = 기록값 "
                                     f"(과거 B2 벡터 생성 시 digest는 미기록)")
    except Exception as error:
        return record("model", False, failure_detail(error))


def check_embed(model: str, dim: int) -> bool:
    try:
        embed = em.make_ollama_embedder(model=model, expected_dim=dim, batch_size=1)
        started = time.monotonic()
        vectors = embed([EMBED_PROBE_TEXT])        # 차원·유한값 검증은 embedding.validate_vectors가 한다
        elapsed = time.monotonic() - started
        return record("embed", True, f"{len(vectors[0])}차원, {elapsed:.1f}초 (첫 호출이면 모델 로딩 포함)")
    except Exception as error:
        return record("embed", False, failure_detail(error))


def check_search(session: hs.HybridSearchSession) -> bool:
    try:
        started = time.monotonic()
        result = session.search_policy_context(SMOKE_QUERY, k=SMOKE_K)
        elapsed = time.monotonic() - started
        policies = result["policies"]
        assert policies, f"검색 결과 정책 0건 ('{SMOKE_QUERY}')"
        return record("search", True, f"프로필 {session.profile}, 정책 {len(policies)}건, {elapsed:.2f}초")
    except Exception as error:
        return record("search", False, failure_detail(error))


def main() -> int:
    base_url = em.resolve_ollama_base_url()
    session = hs.HybridSearchSession()
    try:
        model, dim = session.settings["embedding_model"], session.settings["embedding_dim"]
        print(f"검색 프로필 {session.profile} · 컬렉션 {session.collection} · 모델 {model} ({dim}차원) · Ollama {base_url}")
        # db와 ollama는 서로 독립이라 둘 다 확인한다. 뒤 단계는 앞 단계가 PASS일 때만 실행한다.
        db_ok = check_db(session)
        ollama_ok = check_ollama(base_url)
        model_ok = check_model(base_url, model) if ollama_ok else record("model", False, "ollama 실패로 건너뜀")
        embed_ok = check_embed(model, dim) if model_ok else record("embed", False, "model 실패로 건너뜀")
        if db_ok and embed_ok:
            check_search(session)
        else:
            record("search", False, "앞 단계 실패로 건너뜀")
    finally:
        session.close()
    failed = [stage for stage, status, _ in results if status == "FAIL"]
    print("READINESS:", "PASS" if not failed else f"FAIL ({', '.join(dict.fromkeys(failed))})")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
