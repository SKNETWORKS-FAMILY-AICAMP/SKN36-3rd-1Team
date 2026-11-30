"""#204 → #210: 높임말 문장은 자격 단정으로 보지 않는다. LLM·DB 호출 없음.

#204에서 '대상이세요·해당되세요·자격이 되세요'를 단정으로 잡았지만, 제3자를 높인 설명('어르신이 지원 대상이십니다')과
사용자에게 묻는 질문('대상이세요?')까지 판정 문구로 바꿨다. 실제 답변 기록 330건에는 높임말 단정이 한 번도 없어서
#210에서 되돌렸다. 기존 단정 표현('신청 자격을 충족했어요' 등)은 계속 잡는다.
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
    "이 사업은 만 65세 이상 어르신이 지원 대상이십니다 [1].",
    "장애인 가구가 우선 대상이십니다 [1].",
    "혹시 기초생활수급 대상이세요? [1]",
    "다음 중 어디에 해당하세요? [1]",
    "부모님이 대상이시면 함께 신청하세요 [1].",
])
@pytest.mark.parametrize("eligibility", ["ineligible", "needs_check"])
def test_honorific_descriptions_and_questions_are_kept(text, eligibility):
    assert "eligible" not in _claims(text)
    assert align(text, eligibility) == (text, False)


@pytest.mark.parametrize("clause", [
    "취약계층 청소년이 지원대상입니다 [1].",
    "만 19~34세 청년이 지원 대상이에요 [1].",
    "신청하시면 월 20만 원을 지원받으실 수 있습니다 [1].",
    "지원 대상이신지 공고에서 확인해 주세요 [1].",
    "해당 정책은 주거 지원 정책입니다 [1].",
])
def test_general_descriptions_are_not_claims(clause):
    assert "eligible" not in _claims(clause)


@pytest.mark.parametrize("text", [
    "신청 자격을 모두 충족했어요 [1].",
    "입력하신 조건이면 신청 대상에 해당해요 [1].",
])
def test_existing_claims_are_still_corrected_for_ineligible_policy(text):
    fixed, changed = align(text, "ineligible")
    assert changed
    assert INELIGIBLE_NOTICE.split(".")[0] in fixed


@pytest.mark.parametrize("clause", ["혹시 신청 대상에 해당하세요? [1]", "고객님은 지원 자격이 있으십니다 [1]."])
def test_existing_expressions_are_claims_even_in_honorific_or_question(clause):
    # 기존 표현('신청 대상에 해당'·'지원 자격이 있')은 높임말·질문이어도 단정으로 본다(계약 v1.20 §7 8번).
    assert "eligible" in _claims(clause)
