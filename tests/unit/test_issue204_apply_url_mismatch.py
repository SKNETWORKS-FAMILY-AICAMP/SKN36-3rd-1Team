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


def test_scheme_less_url_without_link_claim_is_unchanged():
    # 'https://' 없이 'www.'로만 쓰고 '신청 링크·주소' 같은 말도 없으면 LINK_CLAIM이 신청 안내로 보지 않는다.
    text = "www.unknown-site.test 에서 신청할 수 있어요 [1]."
    assert align(text) == (text, False)


@pytest.mark.parametrize("text", ["신청 링크는 www.phish.test 입니다 [1].", "신청 주소: www.phish.test/apply [1]"])
def test_scheme_less_url_in_link_claim_is_replaced(text):
    # '신청 링크·주소' 절은 스킴 없는 www. 주소도 신청 안내로 보고 바꾼다(#210, 계약 v1.20 §7 11번).
    fixed, changed = align(text)
    assert changed
    assert "phish" not in fixed and OFFICIAL in fixed


# #210: URL 바로 뒤의 조사·서술어·굵게 표시·'#' 조각을 지우지 않는다.
@pytest.mark.parametrize("text", [
    f"{OFFICIAL}에서 신청할 수 있어요 [1].",
    f"신청 주소는 {OFFICIAL}입니다 [1].",
    f"신청 페이지: {OFFICIAL}로 가세요 [1].",
    f"신청은 **{OFFICIAL}** 에서 하세요 [1].",
    f"신청은 **{OFFICIAL}**에서 하세요 [1].",
    f"신청은 {OFFICIAL}#apply 에서 하세요 [1].",
    f"신청은 [{OFFICIAL}]({OFFICIAL}) 에서 [1].",
    f"신청은 '{OFFICIAL}'에서 하세요 [1].",
    f"{SOURCE}에서 신청할 수 있어요 [1].",
])
def test_official_url_with_attached_text_is_kept(text):
    assert align(text) == (text, False)


@pytest.mark.parametrize(("text", "expected"), [
    ("https://phish.example.com/apply에서 신청할 수 있어요 [1].", f"{OFFICIAL}에서 신청할 수 있어요 [1]."),
    ("신청 주소는 https://phish.example.com/apply입니다 [1].", f"신청 주소는 {OFFICIAL}입니다 [1]."),
    ("신청 링크: **https://phish.example.com/apply** [1]", f"신청 링크: **{OFFICIAL}** [1]"),
    (f"신청은 {OFFICIAL}_fake 에서 하세요 [1].", f"신청은 {OFFICIAL} 에서 하세요 [1]."),
    (f"신청은 {OFFICIAL}.html 에서 하세요 [1].", f"신청은 {OFFICIAL} 에서 하세요 [1]."),
    (f"신청은 {OFFICIAL}/other 에서 하세요 [1].", f"신청은 {OFFICIAL} 에서 하세요 [1]."),
])
def test_unverified_url_with_attached_text_is_replaced_and_text_kept(text, expected):
    assert align(text) == (expected, True)


@pytest.mark.parametrize(("text", "expected"), [
    # 한글 경로의 다른 주소는 경로까지 통째로 바꾼다(뒷부분이 남아 '…sample_only법령/…'이 되지 않게).
    ("신청 근거는 https://www.law.go.kr/법령/가상법 에서 확인하세요 [1].", f"신청 근거는 {OFFICIAL} 에서 확인하세요 [1]."),
    ("신청 근거: **https://www.law.go.kr/법령/가상법** [1]", f"신청 근거: **{OFFICIAL}** [1]"),
    # '/' 바로 뒤 한글이라도 그 뒤에 '/'가 없으면 조사로 보고 남긴다.
    ("신청 링크는 https://www.gov.kr/에서 신청하세요 [1].", f"신청 링크는 {OFFICIAL}에서 신청하세요 [1]."),
    ("신청 링크는 https://evil.test/apply/입니다. [1]", f"신청 링크는 {OFFICIAL}입니다. [1]"),
    # 경로 대소문자가 다르면 다른 주소다(호스트 대소문자만 무시).
    (f"신청은 {OFFICIAL.replace('/apply/', '/APPLY/')} 에서 하세요 [1].", f"신청은 {OFFICIAL} 에서 하세요 [1]."),
])
def test_other_urls_are_replaced_whole(text, expected):
    assert align(text) == (expected, True)


@pytest.mark.parametrize("text", [
    f"신청은 {OFFICIAL}#step:2 에서 하세요 [1].",
    f"신청은 {OFFICIAL.replace('www.bokjiro', 'WWW.BOKJIRO')}에서 하세요 [1].",
])
def test_fragment_and_host_case_are_same_url(text):
    assert align(text) == (text, False)


@pytest.mark.parametrize(("data_url", "written"), [
    ("https://www.law.go.kr/법령/가상법/제1조", "https://www.law.go.kr/%EB%B2%95%EB%A0%B9/%EA%B0%80%EC%83%81%EB%B2%95/%EC%A0%9C1%EC%A1%B0"),
    ("https://www.law.go.kr/%EB%B2%95%EB%A0%B9/%EA%B0%80%EC%83%81%EB%B2%95/%EC%A0%9C1%EC%A1%B0", "https://www.law.go.kr/법령/가상법/제1조"),
])
def test_percent_encoding_and_hangul_are_same_url(data_url, written):
    contexts = CONTEXTS + [{"source_id": 2, "policy_id": "P_T", "url": data_url, "text": "가상 (sample_only)"}]
    text = f"신청 기준은 {written} 에서 확인하고 신청 링크로 신청하세요 [2]."
    assert align(text, contexts=contexts) == (text, False)


def test_korean_path_evidence_url_is_kept():
    # 법령 원문처럼 경로에 한글이 든 근거 URL도 끊지 않고 같은 정책 근거로 본다.
    law = "https://www.law.go.kr/법령/가상법/제1조"
    contexts = CONTEXTS + [{"source_id": 2, "policy_id": "P_T", "url": law, "text": "가상 (sample_only)"}]
    text = f"신청 기준은 {law}에서 확인하고 신청 링크로 신청하세요 [2]."
    assert align(text, contexts=contexts) == (text, False)


def test_clause_for_several_policies_is_unchanged():
    # 어느 정책의 주소로 바꿀지 정할 수 없으면 그대로 둔다(이번 범위 밖).
    checks = [check("P_A", "https://a.example.go.kr/apply"), check("P_B", "https://b.example.go.kr/apply")]
    contexts = [{"source_id": 1, "policy_id": "P_A", "url": EVIDENCE, "text": "가상"},
                {"source_id": 2, "policy_id": "P_B", "url": EVIDENCE, "text": "가상"}]
    text = "두 정책 모두 https://phish.example.com 에서 신청할 수 있어요 [1][2]."
    assert align(text, checks, contexts) == (text, False)
