"""#197: 유보 글자가 낱말 속에 들어 있다는 이유로 접수·자격 단정 보정을 건너뛰지 않는다. LLM·DB 호출 없음.

"제한 없이"·"상관없이"·"추가 서류 없이"(조건 없음), "수도권"은 유보가 아니다.
"~하지만"처럼 붙여 쓴 접속은 절을 나눠, 앞 절의 유보어가 뒤 절의 단정을 덮지 않게 한다.
진짜 유보("신청할 수 없어요", "~할 수도 있어요", "확인이 필요해요")는 지금처럼 그대로 둔다.
정책 ID·이름은 형식 확인용 가상 값(sample_only)이다.
"""

import pytest

from backend.rag.pipeline import (
    INELIGIBLE_NOTICE,
    RECEPTION_NOTICE,
    _align_answer_with_checks,
    _claims,
)

CONTEXTS = [{"source_id": 1, "policy_id": "P_T"}]


def check(reception: str, eligibility: str = "needs_check") -> list[dict]:
    return [{"policy_id": "P_T", "policy_name": "가상 정책 sample_only", "reception_status": reception,
             "conditions": [{"field": "eligibility", "label": "자격 요건", "reason": "가상 판정", "status": eligibility}]}]


def align(text: str, reception: str, eligibility: str = "needs_check") -> tuple[str, bool]:
    return _align_answer_with_checks(text, CONTEXTS, check(reception, eligibility))


@pytest.mark.parametrize("text", [
    "소득 제한 없이 지금 바로 신청할 수 있어요 [1].",
    "수도권 청년이라면 지금 바로 신청할 수 있어요 [1].",
    "서류 확인이 필요하지만 지금 바로 신청할 수 있어요 [1].",
    "별도 서류 없이 상시 신청이 가능합니다 [1].",
])
def test_closed_policy_open_claim_is_corrected(text):
    fixed, changed = align(text, "closed")
    assert changed
    assert RECEPTION_NOTICE["closed"] in fixed
    assert "신청할 수 있어요" not in fixed and "상시 신청이 가능" not in fixed


def test_unknown_policy_always_open_claim_is_corrected():
    # #103 상시 신청 추정 금지: 접수 미확인 정책의 "연중 상시 신청" 단정은 남기지 않는다.
    fixed, changed = align("나이 상관없이 연중 상시 신청이 가능합니다 [1].", "unknown")
    assert changed
    assert "상시 신청이 가능" not in fixed
    assert RECEPTION_NOTICE["unknown"] in fixed


@pytest.mark.parametrize("text", [
    "소득 제한 없이 신청 대상에 해당합니다 [1].",
    "추가 서류 없이 신청 자격을 모두 충족합니다 [1].",
])
def test_ineligible_policy_eligible_claim_is_corrected(text):
    fixed, changed = align(text, "open", "ineligible")
    assert changed
    assert INELIGIBLE_NOTICE.split(".")[0] in fixed


@pytest.mark.parametrize("clause", [
    "지금은 신청할 수 없어요 [1].",
    "지금 바로 신청할 수도 있어요 [1].",
    "신청 자격은 추가 확인이 필요해요 [1].",
    "아직 접수 여부를 알 수 없어요 [1].",
])
def test_real_hedges_are_still_hedges(clause):
    assert _claims(clause) == []


def test_lookalike_words_do_not_hide_claims():
    assert _claims("소득 제한 없이 지금 바로 신청할 수 있어요") == ["open"]
    assert _claims("수도권 청년은 지금 바로 신청할 수 있어요") == ["open"]


def test_open_policy_claim_is_kept():
    text = "소득 제한 없이 지금 바로 신청할 수 있어요 [1]."
    assert align(text, "open") == (text, False)
