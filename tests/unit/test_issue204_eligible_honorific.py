"""#204: 높임말로 사용자를 가리키는 자격 단정도 Checker 판정 문구로 바꾼다. LLM·DB 호출 없음.

정책 대상을 일반적으로 설명하는 문장('청소년이 지원대상입니다')과 혜택 설명('신청하시면 지원받으실 수 있습니다')은
단정으로 보지 않고 그대로 둔다(오탐·누락 양쪽 확인, CODING_STYLE §3).
정책 ID·이름은 형식 확인용 가상 값(sample_only)이다.
"""

import pytest

from backend.rag.pipeline import INELIGIBLE_NOTICE, _align_answer_with_checks, _claims

CONTEXTS = [{"source_id": 1, "policy_id": "P_T"}]


def align(text: str, eligibility: str) -> tuple[str, bool]:
    checks = [{"policy_id": "P_T", "policy_name": "가상 정책 sample_only", "reception_status": "open",
               "conditions": [{"field": "eligibility", "label": "자격 요건", "reason": "가상 판정", "status": eligibility}]}]
    return _align_answer_with_checks(text, CONTEXTS, checks)


@pytest.mark.parametrize("text", [
    "입력하신 조건이면 지원 대상이세요 [1].",
    "회원님은 이 정책의 신청 대상이십니다 [1].",
    "말씀하신 조건이면 해당되세요 [1].",
    "26세라면 대상에 해당하십니다 [1].",
    "신청 자격이 되십니다 [1].",
])
def test_honorific_eligible_claim_is_corrected_for_ineligible_policy(text):
    fixed, changed = align(text, "ineligible")
    assert changed
    assert INELIGIBLE_NOTICE.split(".")[0] in fixed


@pytest.mark.parametrize("clause", [
    "취약계층 청소년이 지원대상입니다 [1].",
    "만 19~34세 청년이 지원 대상이에요 [1].",
    "신청하시면 월 20만 원을 지원받으실 수 있습니다 [1].",
    "지원 대상이신지 공고에서 확인해 주세요 [1].",
    "해당 정책은 주거 지원 정책입니다 [1].",
])
def test_general_descriptions_are_not_claims(clause):
    assert "eligible" not in _claims(clause)


def test_general_description_is_kept_for_ineligible_policy():
    text = "취약계층 청소년이 지원대상입니다 [1]."
    assert align(text, "ineligible") == (text, False)
