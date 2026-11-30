"""#210: 저장소에 기록된 실제 LLM 답변으로 답변 보정 정규식의 오탐을 확인한다. LLM·DB 호출 없음.

#204에서 상상한 입력만으로 정규식을 넓혔다가 일반 설명·질문(제3자 높임)과 URL 뒤 조사를 망가뜨렸다.
보정 정규식을 바꿀 때 이 테스트가 실패하면, 새로 잡힌 실제 문장이 정말 단정인지 먼저 확인한다.
기록 파일은 `docs/reports/`·`tests/evaluation/`·`tests/fixtures/`의 JSON·JSONL에 남은 `answer` 문자열이다.
한계: 기록 답변 중 URL이 있는 답변은 12건뿐이고 조사가 붙은 URL은 없어서, #210 URL 버그 자체는 이 테스트로
재현되지 않는다(그 회귀는 `test_issue204_apply_url_mismatch.py`가 맡는다). 이 테스트는 기록된 답변이 보정으로
바뀌지 않는지만 본다.
"""

import json
import re
from pathlib import Path

import pytest

from backend.rag.application_links import URL_TOKEN, URL_TRAILING, _replace_unverified_urls
from backend.rag.pipeline import ELIGIBLE_CLAIM, HEDGED_CLAIM

ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIRS = ("docs/reports", "tests/evaluation", "tests/fixtures")
MIN_ANSWER_LENGTH = 30
# 2026-11-30 기준 중복 제외 330건. 기록 파일이 줄어 검사가 비지 않게 하한을 둔다.
MIN_ANSWERS = 300
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n")


def _answers(node, found: set[str]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "answer" and isinstance(value, str) and len(value) > MIN_ANSWER_LENGTH:
                found.add(value)
            else:
                _answers(value, found)
    elif isinstance(node, list):
        for value in node:
            _answers(value, found)


def _load_corpus() -> list[str]:
    found: set[str] = set()
    for folder in CORPUS_DIRS:
        for path in sorted((ROOT / folder).rglob("*.json*")):
            if path.suffix not in (".json", ".jsonl"):
                continue
            text = path.read_text(encoding="utf-8")
            try:
                nodes = ([json.loads(line) for line in text.splitlines() if line.strip()]
                         if path.suffix == ".jsonl" else [json.loads(text)])
            except json.JSONDecodeError:
                continue
            for node in nodes:
                _answers(node, found)
    return sorted(found)


@pytest.fixture(scope="module")
def corpus() -> list[str]:
    answers = _load_corpus()
    assert len(answers) >= MIN_ANSWERS, f"기록된 답변이 {len(answers)}건뿐이다"
    return answers


def test_recorded_answers_have_no_unhedged_eligibility_claim(corpus):
    # 기록된 실제 답변의 자격 단정 패턴 적중은 모두 부정·유보 문장이다('신청 대상에 해당하지 않습니다').
    # 새 패턴이 실제 일반 설명을 잡기 시작하면 여기서 드러난다.
    hits = [sentence.strip() for answer in corpus for sentence in SENTENCE.split(answer)
            if ELIGIBLE_CLAIM.search(sentence) and not HEDGED_CLAIM.search(sentence)]
    assert hits == []


def test_recorded_answer_urls_are_kept_when_they_are_the_policy_urls(corpus):
    # 답변에 적힌 URL을 모두 그 정책의 공식·근거 주소로 두면 URL 교체는 답변을 한 글자도 바꾸지 않아야 한다
    # (URL 뒤 조사·굵게 표시·괄호가 그대로 남는지).
    checked = 0
    for answer in corpus:
        urls = [match.group(0).rstrip(URL_TRAILING) for match in URL_TOKEN.finditer(answer)]
        if not urls:
            continue
        check = {"policy_id": "P_T", "official_apply_url": urls[0], "source_url": None}
        contexts = [{"policy_id": "P_T", "url": url} for url in urls]
        assert _replace_unverified_urls(answer, "P_T", check, contexts) == answer
        checked += 1
    assert checked > 0
