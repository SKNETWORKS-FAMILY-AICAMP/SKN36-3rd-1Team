"""4차 최종 실DB+실LLM 평가(40문항·반복 일관성·동시 요청 부하)를 실행하고 채점한다.

사용법(서버를 먼저 띄운 뒤):
    python run_final_eval.py warmup|eval40|repeat|load|score --base http://127.0.0.1:18320

- 모든 프로필은 가상(sample_only)이다.
- 실제 OpenAI 호출 비용 상한은 $2(2026-12-03 팀장 승인)이다. 응답에 토큰 수가 없으므로
  호출 1회를 보수적으로 $0.006으로 잡아 누적 추정치가 상한을 넘기 전에 멈춘다.
- 채점은 Checker 판정과 답변 결론을 키워드로 비교하는 자동 채점이다. 사람 검수 결과는 review_sheet.md에 따로 적는다.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "results"
QUESTIONS = HERE / "questions_40.jsonl"
DOCS = ROOT / "data" / "releases" / "v1.4.0-candidate" / "neo4j" / "nodes_document.jsonl"
LEDGER = OUT / "ledger.json"

COST_CAP_USD = 2.0
EST_COST_PER_CALL_USD = 0.006
TIMEOUT_SECONDS = 90
# 부하 단계 사이에 서버가 앞 단계 요청을 다 정리하도록 쉬는 시간
LOAD_LEVEL_PAUSE_SECONDS = 5
# 측정용 서버의 단계 기록(/__eval/stages)을 받는 시간 제한. LLM을 부르지 않는 짧은 요청이다
STAGES_TIMEOUT_SECONDS = 30
KST = timezone(timedelta(hours=9))

REPEAT_IDS = ["Q01", "Q02", "Q04", "Q08", "Q09", "Q10", "Q16", "Q19", "Q20", "Q21", "Q24", "Q38"]
REPEAT_TIMES = 3
LOAD_POOL = ["Q17", "Q19", "Q26", "Q28", "Q40"]
# (동시 사용자 수, 사용자 1명당 요청 수)
LOAD_LEVELS = [(1, 10), (5, 5), (10, 5)]

# 사용자 본인에 대한 결론 문장만 본다(접수·마감 일정 문장, 제외 대상 목록 소개 문장은 뺀다).
USER = re.compile(r"입력|만 ?\d+세|\d+세(?:는|이|라|인|도)|\d+살|\d+개월|우리 아이|아이(?:도|는|가) |자녀(?:가|는|도) |질문하신|사용자(?:는|님은) 만|본인|공무원은|부모님 집|"
                  r"현재 조건|프로필")
SCHEDULE = re.compile(r"마감|접수|신청기간|신청 기간|모집 기간|공고 기간")
# '75세 이상 제외에는 해당하지 않지만'처럼 제외 조건에 걸리지 않는다는 구절은 부정 결론에서 뺀다.
NOT_EXCLUDED = re.compile(r"제외[^,.]{0,15}?(?:해당하지|해당되지|포함되지) 않")
NEG = re.compile(r"(?:받을|받으실|신청할|신청하실|가입할|발급받을|참여할) 수 없|(?:자격|대상)이 아(?:니|닙)|"
                 r"충족하지 (?:않|못)|(?:포함되지|해당하지|해당되지|들어가지|맞지) 않|제외 대상에 (?:포함|해당)|제외될 수 있")
HOLD = re.compile(r"확인이 필요|확인해야|확정할 수(?:는)? 없|확정하기 어렵|단정할 수 없|판단하기 어렵|보류|추가 확인|"
                  r"확인되지 않아|확인할 수 없")
POS = re.compile(r"(?:받을|신청할|가입할|발급받을|참여할) 수 있|대상입니다|대상이에요|해당합니다|해당돼요|충족합니다|충족해요|"
                 r"포함됩니다|포함돼요|기준에는 (?:들어가|해당|포함)(?!하지|되지|가지)")
OPEN_CLAIM = re.compile(r"접수 중|모집 중|지금 신청할 수 있|현재 신청할 수 있|신청 가능합니다")

_lock = threading.Lock()


def now() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


def load_questions() -> dict[str, dict]:
    rows = [json.loads(line) for line in QUESTIONS.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {row["qid"]: row for row in rows}


def ledger() -> dict:
    if LEDGER.exists():
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    return {"calls": 0, "est_usd": 0.0, "cap_usd": COST_CAP_USD, "per_call_usd": EST_COST_PER_CALL_USD}


def reserve_call() -> bool:
    """호출 1회를 예약한다. 누적 추정 비용이 상한을 넘으면 False."""
    with _lock:
        led = ledger()
        if (led["calls"] + 1) * EST_COST_PER_CALL_USD > COST_CAP_USD:
            return False
        led["calls"] += 1
        led["est_usd"] = round(led["calls"] * EST_COST_PER_CALL_USD, 4)
        OUT.mkdir(parents=True, exist_ok=True)
        LEDGER.write_text(json.dumps(led, ensure_ascii=False, indent=2), encoding="utf-8")
        return True


def body_of(q: dict) -> dict:
    profile = {"age": q["profile"].get("age"), "region": q["profile"].get("region", ""),
               "income": q["profile"].get("income")}
    if "child_age_months" in q["profile"]:
        profile["child_age_months"] = q["profile"]["child_age_months"]
    body = {"question": q["question"], "profile": profile, "history": q.get("history", [])}
    if q.get("selected_policy_id"):
        body["selected_policy_id"] = q["selected_policy_id"]
    return body


def ask(base: str, q: dict, eval_id: str | None = None) -> dict:
    if not reserve_call():
        raise SystemExit("비용 상한($2) 추정치에 닿아 멈춤")
    body = body_of(q)
    req = urllib.request.Request(base + "/api/ask", data=json.dumps(body).encode("utf-8"),
                                 headers={"content-type": "application/json", **({"x-eval-id": eval_id} if eval_id else {})},
                                 method="POST")
    started = time.perf_counter()
    status, payload = None, None
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            status = resp.status
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        status = err.code
        try:
            payload = json.loads(err.read().decode("utf-8"))
        except ValueError:
            payload = None
    except Exception as err:  # 연결 끊김·시간 초과도 결과로 남긴다
        status, payload = 0, {"client_error": type(err).__name__}
    seconds = round(time.perf_counter() - started, 3)
    return {"qid": q["qid"], "at": now(), "request": body, "status": status, "seconds": seconds, "response": payload}


def append(path: Path, row: dict) -> None:
    with _lock:
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_warmup(base: str, qs: dict) -> None:
    for qid in ("Q26", "Q17"):
        row = ask(base, qs[qid])
        row["mode"] = "warmup"
        append(OUT / "warmup.jsonl", row)
        print(qid, row["status"], row["seconds"], flush=True)


def run_eval40(base: str, qs: dict) -> None:
    path = OUT / "eval40.jsonl"
    done = {json.loads(l)["qid"] for l in path.read_text(encoding="utf-8").splitlines()} if path.exists() else set()
    for qid, q in qs.items():
        if qid in done:
            continue
        row = ask(base, q)
        append(path, row)
        print(qid, row["status"], row["seconds"], flush=True)


def run_repeat(base: str, qs: dict) -> None:
    path = OUT / "repeat.jsonl"
    done = set()
    if path.exists():
        done = {(r["qid"], r["rep"]) for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}
    for rep in range(1, REPEAT_TIMES + 1):
        for qid in REPEAT_IDS:
            if (qid, rep) in done:
                continue
            row = ask(base, qs[qid])
            row["rep"] = rep
            append(path, row)
            print(rep, qid, row["status"], row["seconds"], flush=True)


def run_load(base: str, qs: dict) -> None:
    path = OUT / "load.jsonl"
    for users, per_user in LOAD_LEVELS:
        t0 = time.perf_counter()

        def worker(uid: int) -> None:
            for seq in range(per_user):
                q = qs[LOAD_POOL[(uid + seq) % len(LOAD_POOL)]]
                start = time.perf_counter() - t0
                row = ask(base, q, eval_id=f"u{users}-{uid}-{seq}")
                row.update({"eval_id": f"u{users}-{uid}-{seq}", "users": users, "user": uid, "seq": seq, "start_offset": round(start, 3),
                            "end_offset": round(time.perf_counter() - t0, 3)})
                row["response"] = slim(row["response"])
                append(path, row)

        with ThreadPoolExecutor(max_workers=users) as pool:
            list(pool.map(worker, range(users)))
        print(f"동시 {users}명 완료: {time.perf_counter() - t0:.1f}초", flush=True)
        time.sleep(LOAD_LEVEL_PAUSE_SECONDS)
    try:  # 측정용 서버(profiled_server.py)일 때만 단계 기록이 있다
        with urllib.request.urlopen(base + "/__eval/stages", timeout=STAGES_TIMEOUT_SECONDS) as resp:
            (OUT / "load_stages.json").write_text(resp.read().decode("utf-8"), encoding="utf-8")
    except (urllib.error.URLError, TimeoutError):
        print("단계 기록 없음(일반 서버이거나 응답 시간 초과)", flush=True)


def slim(payload):
    """부하 결과에는 판정에 필요한 것만 남긴다."""
    if not isinstance(payload, dict):
        return payload
    if "detail" in payload or "code" in payload:
        return payload
    return {"status": payload.get("status"), "answer_chars": len(payload.get("answer") or ""),
            "citations": len(payload.get("citations") or []), "checks": len(payload.get("policy_checks") or [])}


# ---------- 채점 ----------

def verdict_of(check: dict) -> str:
    """종합 판정은 마지막 `eligibility` 행이다(ask_contract 「#78 제외 사유 전달」).
    NOT 아래 개별 조건의 상태는 '제외 조건 해당 여부'라서 개별 행을 모으면 안 된다."""
    conditions = check.get("conditions") or []
    root = next((c for c in reversed(conditions) if c.get("field") == "eligibility"), None)
    if root and root.get("status") in ("eligible", "ineligible", "needs_check"):
        return root["status"]
    # 그룹 행이 없는 단일 조건 정책만 개별 행으로 판단한다.
    statuses = [c.get("status") for c in conditions]
    if "ineligible" in statuses:
        return "ineligible"
    if statuses and all(s == "eligible" for s in statuses):
        return "eligible"
    return "needs_check"


def conclusion_of(answer: str) -> str:
    """답변에서 사용자 자격 결론을 neg/pos/hold/unclear로 고른다(키워드 규칙, 사람 검수 전)."""
    text = (answer or "").replace("**", "")
    sentences = [x for x in re.split(r"(?<=[.!?])\s+|\n+", text) if x.strip()]
    user = [x for x in sentences if USER.search(x) and not SCHEDULE.search(x)]
    if any(NEG.search(NOT_EXCLUDED.sub("", x)) for x in user):
        return "neg"
    if any(POS.search(x) and not HOLD.search(x) for x in user):
        return "pos"
    if any(HOLD.search(x) for x in sentences if not SCHEDULE.search(x) or "자격" in x):
        return "hold"
    return "unclear"


def judge(verdict: str | None, concl: str) -> str:
    """정확: Checker 종합 판정과 같은 결론. 오답: 반대 결론.
    보류: 결론 불명확, 또는 Checker가 확정하지 않았는데 답변이 한쪽으로 단정(사람 검수 필요)."""
    if verdict is None:
        return "판정 대상 없음"
    same = {"eligible": "pos", "ineligible": "neg", "needs_check": "hold"}[verdict]
    if concl == same:
        return "정확"
    opposite = {("eligible", "neg"), ("ineligible", "pos"), ("needs_check", "pos")}
    if (verdict, concl) in opposite:
        return "오답"
    return "보류"


def doc_policy_map() -> dict[str, str]:
    out = {}
    for line in DOCS.read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        out[d["document_id"]] = d.get("policy_id")
    return out


def score_row(row: dict, q: dict, docmap: dict) -> dict:
    resp = row.get("response") or {}
    checks = resp.get("policy_checks") or []
    target = q.get("target")
    tcheck = next((c for c in checks if c.get("policy_id") == target), None) if target else None
    verdict = verdict_of(tcheck) if tcheck else None
    concl = conclusion_of(resp.get("answer") or "")
    check_ids = {c.get("policy_id") for c in checks}
    cited = [c.get("document_id") for c in resp.get("citations") or []]
    mixed = [d for d in cited if docmap.get(d) and docmap.get(d) not in check_ids]
    closed = [c for c in checks if c.get("reception_status") == "closed"]
    open_claim = bool(closed) and bool(OPEN_CLAIM.search(resp.get("answer") or ""))
    return {
        "qid": row["qid"], "type": q["type"], "status": row["status"], "answer_status": resp.get("status"),
        "seconds": row["seconds"], "target": target, "target_found": bool(tcheck) if target else None,
        "checker": verdict, "conclusion": concl, "grade": judge(verdict, concl) if target else "판정 대상 없음",
        "hold_kind": ({"neg": "Checker 미확정인데 부정 단정", "unclear": "결론 불명확", "pos": "Checker 미확정인데 긍정 단정",
                       "hold": "확인 필요 안내"}.get(concl) if target and judge(verdict, concl) == "보류" else None),
        "citations": len(cited), "cited_other_policy": mixed, "closed_open_claim": open_claim,
    }


def pct(values: list[float], p: float) -> float:
    s = sorted(values)
    k = max(0, min(len(s) - 1, round(p / 100 * len(s) + 0.5) - 1))
    return s[k]


def run_score() -> None:
    qs = load_questions()
    docmap = doc_policy_map()
    summary: dict = {"generated_at": now(), "ledger": ledger()}

    rows = [json.loads(l) for l in (OUT / "eval40.jsonl").read_text(encoding="utf-8").splitlines()]
    scored = [score_row(r, qs[r["qid"]], docmap) for r in rows]
    (OUT / "eval40_scored.jsonl").write_text("\n".join(json.dumps(s, ensure_ascii=False) for s in scored) + "\n",
                                             encoding="utf-8")
    graded = [s for s in scored if s["grade"] != "판정 대상 없음"]
    secs = [s["seconds"] for s in scored if s["status"] == 200]
    summary["eval40"] = {
        "n": len(scored), "http200": sum(s["status"] == 200 for s in scored),
        "answer_status": {k: sum(s["answer_status"] == k for s in scored) for k in ("answered", "no_evidence", "info")},
        "graded": len(graded), "target_found": sum(bool(s["target_found"]) for s in graded),
        "grades": {g: sum(s["grade"] == g for s in graded) for g in ("정확", "보류", "오답")},
        "checker": {v: sum(s["checker"] == v for s in graded) for v in ("eligible", "ineligible", "needs_check")},
        "hold_kinds": {k: sum(s["hold_kind"] == k for s in graded) for k in {s["hold_kind"] for s in graded} if k},
        "by_type": {t: {g: sum(s["type"] == t and s["grade"] == g for s in scored)
                        for g in ("정확", "보류", "오답", "판정 대상 없음") if any(s["type"] == t and s["grade"] == g for s in scored)}
                    for t in dict.fromkeys(s["type"] for s in scored)},
        "cited_other_policy_rows": sum(bool(s["cited_other_policy"]) for s in scored),
        "closed_open_claim_rows": sum(s["closed_open_claim"] for s in scored),
        "latency": {"mean": round(statistics.mean(secs), 2), "p50": pct(secs, 50), "p95": pct(secs, 95),
                    "max": max(secs)} if secs else None,
    }

    if (OUT / "repeat.jsonl").exists():
        rep = [json.loads(l) for l in (OUT / "repeat.jsonl").read_text(encoding="utf-8").splitlines()]
        per: dict[str, list] = {}
        for r in rep:
            per.setdefault(r["qid"], []).append(score_row(r, qs[r["qid"]], docmap) | {
                "answer": (r.get("response") or {}).get("answer"),
                "cited": sorted((c.get("document_id") for c in (r.get("response") or {}).get("citations") or []))})
        items = []
        for qid, runs in per.items():
            items.append({
                "qid": qid, "runs": len(runs),
                "checker_same": len({x["checker"] for x in runs}) == 1,
                "conclusion_same": len({x["conclusion"] for x in runs}) == 1,
                "conclusions": [x["conclusion"] for x in runs], "grades": [x["grade"] for x in runs],
                "cited_same": len({tuple(x["cited"]) for x in runs}) == 1,
                "answer_text_same": len({x["answer"] for x in runs}) == 1,
            })
        (OUT / "repeat_scored.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        summary["repeat"] = {
            "questions": len(items), "calls": len(rep),
            "checker_same": sum(i["checker_same"] for i in items),
            "conclusion_same": sum(i["conclusion_same"] for i in items),
            "cited_same": sum(i["cited_same"] for i in items),
            "answer_text_same": sum(i["answer_text_same"] for i in items),
        }

    if (OUT / "load.jsonl").exists():
        load = [json.loads(l) for l in (OUT / "load.jsonl").read_text(encoding="utf-8").splitlines()]
        levels = {}
        for users, _ in LOAD_LEVELS:
            rs = [r for r in load if r["users"] == users]
            if not rs:
                continue
            ok = [r for r in rs if r["status"] == 200]
            secs = [r["seconds"] for r in ok]
            span = max(r["end_offset"] for r in rs) - min(r["start_offset"] for r in rs)
            errors: dict[str, int] = {}
            for r in rs:
                if r["status"] != 200:
                    code = (r.get("response") or {}).get("code") or (r.get("response") or {}).get("detail") or "-"
                    key = f"{r['status']} {code if isinstance(code, str) else 'detail'}"
                    errors[key] = errors.get(key, 0) + 1
            levels[str(users)] = {
                "requests": len(rs), "ok": len(ok), "error_rate": round(1 - len(ok) / len(rs), 3), "errors": errors,
                "mean": round(statistics.mean(secs), 2) if secs else None,
                "p50": pct(secs, 50) if secs else None, "p95": pct(secs, 95) if secs else None,
                "max": max(secs) if secs else None, "wall_seconds": round(span, 1),
                "throughput_rps": round(len(ok) / span, 3) if span else None,
            }
        summary["load"] = levels
        stages_path = OUT / "load_stages.json"
        if stages_path.exists():
            stages = json.loads(stages_path.read_text(encoding="utf-8"))
            breakdown = {}
            for users, _ in LOAD_LEVELS:
                recs = [(r, stages.get(r.get("eval_id"))) for r in load if r["users"] == users and r["status"] == 200]
                recs = [(r, st) for r, st in recs if st]
                if not recs:
                    continue
                parts = {
                    "total": [r["seconds"] for r, _ in recs],
                    "lock_wait": [st["lock_wait"] for _, st in recs],
                    "embedding": [sum(x.get("query_embedding", 0) for x in st["search"]) for _, st in recs],
                    "qdrant": [sum(x.get("qdrant_search", 0) for x in st["search"]) for _, st in recs],
                    "neo4j": [sum(x.get("neo4j_context", 0) for x in st["search"]) for _, st in recs],
                    "search_calls": [len(st["search"]) for _, st in recs],
                    "checker": [st["check"] for _, st in recs],
                    "llm": [st["generate"] for _, st in recs],
                }
                breakdown[str(users)] = {"n": len(recs), **{k: {"mean": round(statistics.mean(v), 3),
                                                                "p95": round(pct(v, 95), 3)} for k, v in parts.items()}}
            summary["load_stages"] = breakdown

    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["warmup", "eval40", "repeat", "load", "score"])
    ap.add_argument("--base", default="http://127.0.0.1:18320")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    qs = load_questions()
    if args.mode == "score":
        run_score()
        return
    {"warmup": run_warmup, "eval40": run_eval40, "repeat": run_repeat, "load": run_load}[args.mode](args.base, qs)


if __name__ == "__main__":
    sys.exit(main())
