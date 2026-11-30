"""#204: 공식 신청 주소가 있는 정책에서 본문의 다른 URL을 공식 신청 주소로 바꾼다. LLM·DB 호출 없음.

정책의 공식 신청 주소·출처 URL·근거 원문 URL은 그대로 둔다. 여러 정책을 함께 가리키는 절은 바꾸지 않는다.
정책 ID·이름·URL은 형식 확인용 가상 값(sample_only)이다.
"""

import pytest

from backend.rag.application_links import align_application_links

OFFICIAL = "https://www.bokjiro.go.kr/apply/sample_only"
SOURCE = "https://www.bokjiro.go.kr/detail/sample_only"
EVIDENCE = "https://www.gov.kr/evidence/sample_only"


def check(pid: str = "P_T", official: str | None = OFFICIAL) -> dict:
    return {"policy_id": pid, "policy_name": f"가상 정책 {pid}", "reception_status": "open",
            "official_apply_url": official, "source_url": SOURCE,
            "conditions": [{"field": "eligibility", "status": "needs_check"}]}


CONTEXTS = [{"source_id": 1, "policy_id": "P_T", "url": EVIDENCE, "text": "가상 원문 (sample_only)"}]


def align(text: str, checks=None, contexts=CONTEXTS) -> tuple[str, bool]:
    return align_application_links(text, contexts, checks or [check()])


@pytest.mark.parametrize("wrong", ["https://phish.example.com/apply", "http://evil.test/x",
                                   "https://www.unknown-site.test/apply?id=1"])
def test_unverified_url_is_replaced_with_official(wrong):
    fixed, changed = align(f"{wrong} 에서 신청할 수 있어요 [1].")
    assert changed
    assert fixed == f"{OFFICIAL} 에서 신청할 수 있어요 [1]."


def test_markdown_link_target_is_replaced_and_punctuation_kept():
    fixed, changed = align("[신청 페이지](https://phish.example.com/apply)에서 신청하세요 [1].")
    assert changed
    assert fixed == f"[신청 페이지]({OFFICIAL})에서 신청하세요 [1]."
    fixed, _ = align("신청 링크: https://phish.example.com/apply. [1]")
    assert fixed.startswith(f"신청 링크: {OFFICIAL}.")


@pytest.mark.parametrize("url", [OFFICIAL, OFFICIAL + "/", OFFICIAL.replace("https://www.", "http://"), SOURCE, EVIDENCE])
def test_official_source_and_evidence_urls_are_kept(url):
    text = f"{url} 에서 신청할 수 있어요 [1]."
    assert align(text) == (text, False)


def test_text_without_url_is_unchanged():
    text = "복지로 홈페이지에서 신청할 수 있어요 [1]."
    assert align(text) == (text, False)


def test_scheme_less_url_is_not_a_link_claim_yet():
    # 'https://' 없이 'www.'로만 쓴 주소는 기존 LINK_CLAIM이 신청 안내로 보지 않는다. 넓히면 공식 주소가 없는
    # 정책의 답변까지 바뀌어서 이번 범위(#204)에서는 그대로 둔다. 바뀌면 이 테스트를 갱신한다.
    text = "www.unknown-site.test 에서 신청할 수 있어요 [1]."
    assert align(text) == (text, False)


def test_clause_for_several_policies_is_unchanged():
    # 어느 정책의 주소로 바꿀지 정할 수 없으면 그대로 둔다(이번 범위 밖).
    checks = [check("P_A", "https://a.example.go.kr/apply"), check("P_B", "https://b.example.go.kr/apply")]
    contexts = [{"source_id": 1, "policy_id": "P_A", "url": EVIDENCE, "text": "가상"},
                {"source_id": 2, "policy_id": "P_B", "url": EVIDENCE, "text": "가상"}]
    text = "두 정책 모두 https://phish.example.com 에서 신청할 수 있어요 [1][2]."
    assert align(text, checks, contexts) == (text, False)
