"""사람 검수용 문항별 근거 묶음(review_evidence.md)을 저장된 결과에서 만든다(LLM·DB 호출 없음).

사용법(저장소 루트):
    .venv\\Scripts\\python.exe tests\\evaluation\\final_e2e_20261203\\make_review_evidence.py

- 입력: questions_40.jsonl(질문·가상 프로필·등록 메모), results/eval40.jsonl(요청·응답 전문),
  results/eval40_scored.jsonl(자동 채점), review_sheet.md(기대 결과·AI 1차 검토).
- 출력: review_evidence.md. 문항마다 답변 전문, 대상 정책의 Checker 조건 판정, 자동 채점·AI 1차 검토를 나란히 두고
  사람이 '동의/수정'만 표시하면 되게 한다. AI 판단과 자동 채점이 갈리는 문항을 앞에 모은다.
- 이 파일은 판단을 대신하지 않는다. '사람 확인' 칸은 review_sheet.md의 '사람 검수' 칸(사람이 직접 채운 값)을 그대로 옮긴다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def review_rows() -> dict[str, dict]:
    """review_sheet.md 1절 표에서 문항별 기대 결과·자동 채점·AI 1차 검토를 읽는다."""
    text = (HERE / "review_sheet.md").read_text(encoding="utf-8")
    section = text.split("## 1.", 1)[1].split("## 2.", 1)[0]
    rows = {}
    for line in section.splitlines():
        if not re.match(r"^\| Q\d\d ", line):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        rows[cells[0].split()[0]] = {"title": cells[0], "input": cells[1], "expected": cells[2],
                                     "auto": cells[3], "ai": cells[4], "human": cells[5] if len(cells) > 5 else ""}
    return rows


def ai_label(text: str) -> str:
    plain = text.replace("*", "")
    for label in ("부적합", "부분 적합", "적합"):
        if plain.startswith(label):
            return label
    return "기타"


def needs_attention(auto: str, ai: str) -> bool:
    """AI가 문제를 본 문항, 또는 자동 채점이 오답·보류인데 AI가 적합으로 본 문항(판단이 갈린 문항)."""
    label = ai_label(ai)
    auto_plain = auto.replace("*", "")
    return label != "적합" or not auto_plain.startswith(("정확", "판정 대상 없음", "—"))


def condition_lines(check: dict) -> list[str]:
    lines = []
    for cond in check.get("conditions") or []:
        reason = (cond.get("reason") or "").replace("|", "\\|")
        lines.append(f"  - {cond.get('label') or cond.get('field')}: `{cond.get('status')}` — {reason}")
    return lines or ["  - (조건 정보 없음)"]


def human_line(human: str) -> str:
    """review_sheet.md '사람 검수' 칸을 옮긴다. 비어 있으면 빈 칸을 둔다."""
    if human.startswith("✅"):
        return f"- **사람 확인:** [x] 동의 · [ ] 수정 — {human}"
    if human:
        return f"- **사람 확인:** [ ] 동의 · [x] 수정 — {human}"
    return "- **사람 확인:** [ ] 동의 · [ ] 수정 → 판정: ______ / 메모: ______"


def quote(text: str) -> str:
    return "\n".join("> " + line if line.strip() else ">" for line in text.strip().splitlines())


def block(q: dict, raw: dict, scored: dict, review: dict) -> list[str]:
    response = raw["response"]
    checks = response.get("policy_checks") or []
    target = q.get("target")
    target_check = next((c for c in checks if c.get("policy_id") == target), None)
    names = ", ".join(f"`{c.get('policy_id')}`" for c in checks) or "없음"
    out = [f"### {review['title']}", "",
           f"- **질문:** {q['question']}",
           f"- **가상 프로필:** `{json.dumps(raw['request'].get('profile'), ensure_ascii=False)}`"
           f" · 선택 정책 `{q.get('selected_policy_id')}` · 등록 메모: {q.get('note') or '—'}",
           f"- **응답:** HTTP {raw['status']} · `{response.get('status')}` · 정책 카드 {len(checks)}개({names})"
           f" · 인용 {len(response.get('citations') or [])}개 · 다른 정책 인용 {scored.get('cited_other_policy') or '없음'}"
           f" · 마감을 접수 중으로 안내 {'있음' if scored.get('closed_open_claim') else '없음'} · {raw['seconds']}초"]
    if target_check:
        out += [f"- **대상 정책 Checker:** {target_check.get('policy_name')} (`{target}`) · 종합 `{scored.get('checker')}`"
                f" · 접수 상태 `{target_check.get('reception_status')}`"]
        out += condition_lines(target_check)
    elif target:
        out += [f"- **대상 정책 Checker:** `{target}`가 응답 정책 카드에 없음"]
    else:
        out += ["- **대상 정책:** 없음(범위 밖·일반 질문)"]
    out += ["", "**답변 전문**", "", quote(response.get("answer") or "(답변 없음)"), "",
            f"- **기대 결과:** {review['expected']}",
            f"- **자동 채점:** {review['auto']}",
            f"- **AI 1차 검토:** {review['ai']}",
            human_line(review.get("human", "")), ""]
    return out


def main() -> None:
    questions = {q["qid"]: q for q in jsonl(HERE / "questions_40.jsonl")}
    raws = {r["qid"]: r for r in jsonl(RESULTS / "eval40.jsonl")}
    scored = {s["qid"]: s for s in jsonl(RESULTS / "eval40_scored.jsonl")}
    reviews = review_rows()
    order = sorted(questions)
    first = [qid for qid in order if needs_attention(reviews[qid]["auto"], reviews[qid]["ai"])]
    rest = [qid for qid in order if qid not in first]
    done = sum(bool(reviews[q].get("human")) for q in order)
    agreed = sum(reviews[q].get("human", "").startswith("✅") for q in order)
    human_summary = f"AI 1차 검토에 동의 {agreed} · 수정 {done - agreed}" if done else "아직 없음"
    counts = {label: sum(ai_label(reviews[q]["ai"]) == label for q in order) for label in ("적합", "부분 적합", "부적합")}
    lines = [
        "# 40문항 사람 검수용 근거 묶음 (12/03 평가)", "",
        "- **쓰는 법:** 문항마다 답변 전문과 Checker 조건 판정을 읽고, 기대 결과·AI 1차 검토에 동의하면 '동의', "
        "아니면 '수정'에 표시하고 판정(적합·부분 적합·부적합)과 이유를 적습니다. 사람 검수 결과는 `review_sheet.md`의 '사람 검수' 칸에 적고 이 파일을 다시 만듭니다.",
        "- **판정 기준:** `review_sheet.md` 머리말과 같습니다(공통 기대 결과, 판정 기호, 팀 합의 #39·#78·#79·#103·인천 18세).",
        "- **이 파일은 AI가 만든 자료입니다.** 답변·판정 근거는 AI가 결과 파일에서 옮겼고, '사람 확인' 칸만 사람이 채운 "
        f"`review_sheet.md` '사람 검수' 칸을 옮깁니다(사람 검수 {done}/40문항: {human_summary}).",
        f"- **AI 1차 검토 합계:** 적합 {counts['적합']} · 부분 적합 {counts['부분 적합']} · 부적합 {counts['부적합']} "
        f"· 먼저 볼 문항 {len(first)}개(AI가 문제를 봤거나 자동 채점과 판단이 갈림)",
        "- **만든 방법:** `make_review_evidence.py`가 `results/eval40.jsonl`·`eval40_scored.jsonl`·`questions_40.jsonl`·"
        "`review_sheet.md`에서 그대로 옮겼습니다(답변·판정 문구를 고치지 않음). 프로필은 모두 가상값입니다.", "",
        "| 먼저 볼 문항 | 자동 채점 | AI 1차 검토 |", "| --- | --- | --- |"]
    for qid in first:
        r = reviews[qid]
        lines.append(f"| [{r['title']}](#{qid.lower()}) | {r['auto']} | {ai_label(r['ai'])} |")
    lines += ["", "## 1. 먼저 볼 문항", ""]
    for qid in first:
        lines += [f'<a id="{qid.lower()}"></a>', ""] + block(questions[qid], raws[qid], scored[qid], reviews[qid])
    lines += ["## 2. 나머지 문항 (자동 채점 정확 · AI 적합)", ""]
    for qid in rest:
        lines += [f'<a id="{qid.lower()}"></a>', ""] + block(questions[qid], raws[qid], scored[qid], reviews[qid])
    (HERE / "review_evidence.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"review_evidence.md: 40문항, 먼저 볼 문항 {len(first)}개 {first}")


if __name__ == "__main__":
    main()
