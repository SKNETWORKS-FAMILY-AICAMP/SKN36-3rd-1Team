import re
from datetime import date, timedelta

from django.test import SimpleTestCase
from django.urls import reverse

from policies.tests.fixtures import (
    CONNECTION_ERROR, TIMEOUT, make_item, make_page, patch_get, response, today,
)
from policies.views import schedule_view


def _visible_text(html: str) -> str:
    """script·style을 뺀 HTML 본문(JS 실행 전 사용자가 보는 내용)."""
    html = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", html)
    return html


class PolicyDetailViewTests(SimpleTestCase):
    def get(self, policy_id: str, *replies):
        with patch_get(*replies):
            return self.client.get(f"/policies/{policy_id}/")

    def test_ok_renders_policy_in_server_html(self):
        res = self.get("POL_TEST_001", response(make_page([make_item()])))
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, "policies/detail.html")
        html = _visible_text(res.content.decode())
        for text in ("가상 정책 POL_TEST_001", "가상 기관 담당과", "접수 중", "상시 접수",
                     "가상 지원대상 원문 15세~69세", "(필수) 가상 신청서", "전국", "가상 분야"):
            self.assertIn(text, html)
        self.assertIn("<title>가상 정책 POL_TEST_001 · SSOK 정책 상세</title>", html)
        self.assertIn('name="ssok-render" content="django-ssr"', html)

    def test_screen_names_match_react_tabs(self):
        # React 첫 화면 탭 이름(#168 '맞춤 정책 찾기', 목록 제목 '전체 정책')과 같은 이름을 쓴다
        html = _visible_text(self.get("POL_TEST_001", response(make_page([make_item()]))).content.decode())
        self.assertIn('#/">맞춤 정책 찾기</a>', html)
        self.assertIn("전체 정책 <span", html)
        self.assertIn("맞춤 정책 찾기로</a>", html)
        for old in ("상담하기", "정책 둘러보기", "상담 화면"):
            self.assertNotIn(old, html)

    def test_reverse_url_and_trailing_slash(self):
        self.assertEqual(reverse("policies:detail", args=["POL_010"]), "/policies/POL_010/")

    def test_content_is_readable_without_javascript(self):
        html = self.get("POL_TEST_001", response(make_page([make_item()]))).content.decode()
        # 서류 영역은 서버 HTML에서 접힌 상태가 아니며, 접기 버튼만 JS 전까지 숨겨 둔다.
        self.assertIn('<div class="docs-body" id="docs-body" data-docs-body>', html)
        self.assertNotIn("is-collapsed", html)
        self.assertRegex(html, r"<button[^>]*data-docs-toggle[^>]*aria-controls=\"docs-body\"[^>]*hidden")
        self.assertLess(html.index("(필수) 가상 신청서"), html.index("<script"))

    def test_external_links_are_safe(self):
        item = make_item(official_apply_url="https://apply.example.org/POL_TEST_001")
        html = self.get("POL_TEST_001", response(make_page([item]))).content.decode()
        for href in ("https://apply.example.org/POL_TEST_001", "https://example.org/notice/POL_TEST_001"):
            self.assertRegex(html, rf'href="{re.escape(href)}" target="_blank" rel="noopener noreferrer"')
        self.assertIn('href="http://127.0.0.1:5173/#/map?policy=POL_TEST_001"', html)
        self.assertIn('href="http://127.0.0.1:5173/#/"', html)

    def test_policy_text_is_html_escaped(self):
        item = make_item(policy_name="<script>alert(1)</script>정책", agency="<b>기관</b>")
        html = self.get("POL_TEST_001", response(make_page([item]))).content.decode()
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;정책", html)
        self.assertIn("&lt;b&gt;기관&lt;/b&gt;", html)

    def test_internal_document_ids_are_not_shown_as_text(self):
        # 원문 발췌·서류 아래 내부 document_id(DOC_…)가 글자로 보이면 안 된다(CODING_STYLE §3, React 카드도 보여 주지 않음).
        # 근거 추적용 식별자는 data 속성으로만 남긴다.
        html = self.get("POL_TEST_001", response(make_page([make_item()]))).content.decode()
        text = re.sub(r"<[^>]+>", " ", _visible_text(html))
        self.assertNotIn("DOC_POL_TEST_001", text)
        self.assertIn("공식 원문 발췌", text)
        self.assertIn("서류 원문 발췌", text)
        self.assertIn('data-document-id="DOC_POL_TEST_001" data-chunk-id="DOC_POL_TEST_001_C01"', html)
        self.assertEqual(html.count('data-document-id="DOC_POL_TEST_001"'), 2)  # 합친 자격 발췌 1개 + 서류 1개

    def test_internal_policy_id_is_not_shown_in_footer(self):
        # 바닥글에 내부 policy_id(POL_…)를 글자로 보여 주지 않는다(CODING_STYLE §3). 주소에는 이미 있고, 추적용 값은 data 속성으로만 남긴다.
        # 기본 픽스처 정책명에는 ID가 들어 있어(가상 정책 POL_TEST_001) 이름을 따로 준다.
        item = make_item(policy_name="가상 정책")
        html = self.get("POL_TEST_001", response(make_page([item]))).content.decode()
        text = re.sub(r"<[^>]+>", " ", _visible_text(html))
        self.assertNotIn("POL_TEST_001", text)
        self.assertIn("배포 데이터", text)
        self.assertIn('data-policy-id="POL_TEST_001"', html)

    def test_html_entities_are_shown_as_characters(self):
        item = make_item()
        item["required_documents"][0]["text"] = "&#9312; 가상 신청서"
        html = _visible_text(self.get("POL_TEST_001", response(make_page([item]))).content.decode())
        self.assertIn("① 가상 신청서", html)
        self.assertNotIn("&amp;#9312;", html)

    def test_missing_optional_data_is_not_invented(self):
        item = make_item(agency="", source_url=None, application_schedule=None, required_documents=None,
                         requirement_excerpts=None, reception_status="unknown")
        res = self.get("POL_TEST_001", response(make_page([item])))
        html = res.content.decode()
        self.assertEqual(res.status_code, 200)
        self.assertIn("담당 기관은 공식 원문에서 확인해 주세요.", html)
        self.assertIn("확인된 서류 목록이 제공되지 않았어요", html)
        self.assertIn("확인된 지원 자격 원문 발췌가 없어요", html)
        self.assertIn("일정 확인 필요", html)
        self.assertNotIn("공식 신청 페이지", html)
        self.assertNotIn("data-docs-toggle", html)

    def test_source_link_without_excerpt_uses_common_name(self):
        # 자격 원문 발췌가 없을 때의 원문 링크도 다른 화면과 같은 이름(공식 원문 보기 ↗)을 쓴다
        item = make_item(requirement_excerpts=None)
        html = self.get("POL_TEST_001", response(make_page([item]))).content.decode()
        empty = html[html.index("확인된 지원 자격 원문 발췌가 없어요"):]
        self.assertIn(">공식 원문 보기 ↗</a></p>", empty[:400])
        self.assertNotIn("공식 원문에서 확인 ↗", html)

    def test_names_match_react_card(self):
        # 화면설계서 §6 기준 표기: React 정책 카드와 같은 제목·이름(공식 자격기준·필요 서류·정책 상세보기·신청하기 ↗)
        item = make_item(official_apply_url="https://apply.example.org/POL_TEST_001")
        html = _visible_text(self.get("POL_TEST_001", response(make_page([item]))).content.decode())
        for text in ('id="req-title">공식 자격기준</h2>', 'id="docs-title">필요 서류</h2>', '</span> 정책 상세보기</p>', ">신청하기 ↗</a>"):
            self.assertIn(text, html)
        for old in ("지원 자격 원문", "제출서류 원문", "정책 상세정보", "공식 신청 페이지", "공식 공고에서"):
            self.assertNotIn(old, html)

    def test_apply_button_follows_react_rule(self):
        # React '신청하기 ↗'와 같은 조건: 출처와 다른 신청 주소 + 일정이 확인된 접수 중일 때만 보이고, 그때 원문 버튼은 테두리 버튼
        apply = "https://apply.example.org/POL_TEST_001"
        cases = {
            "open": (make_item(official_apply_url=apply), True),
            "closed": (make_item(official_apply_url=apply, reception_status="closed",
                                 application_schedule={"evaluated_on": today(), "start_date": None, "end_date": "2000-01-01",
                                                       "is_ongoing": False, "days_to_start": None, "days_to_end": -1}), False),
            "unknown": (make_item(official_apply_url=apply, reception_status="unknown", application_schedule=None), False),
            "same as source": (make_item(official_apply_url="https://example.org/notice/POL_TEST_001"), False),
        }
        for name, (item, shown) in cases.items():
            with self.subTest(name):
                html = self.get("POL_TEST_001", response(make_page([item]))).content.decode()
                self.assertEqual(">신청하기 ↗</a>" in html, shown)
                source_class = "btn-o" if shown else "btn-p"
                self.assertRegex(html, rf'<a class="btn {source_class}" href="https://example.org/notice/POL_TEST_001"')
                if not shown and name != "same as source":
                    self.assertIn("접수 중인 일정이 확인되지 않아 신청 버튼 대신 공식 원문으로 안내해요.", html)

    def test_theme_button_and_narrow_menu(self):
        # React 상단처럼 테마 버튼을 두고(주소의 ?theme=로 바꿈), 좁은 화면에서는 '정책'을 줄인 '관계 지도'로 보인다
        light = self.get("POL_TEST_001", response(make_page([make_item()]))).content.decode()
        self.assertIn('href="?theme=dark" aria-label="화면 테마 바꾸기"', light)
        self.assertIn('<span class="long">정책&nbsp;</span>관계 지도</a>', light)
        with patch_get(response(make_page([make_item()]))):
            dark = self.client.get("/policies/POL_TEST_001/?theme=dark").content.decode()
        self.assertIn('href="?theme=light" aria-label="화면 테마 바꾸기"', dark)

    def test_not_found_policy_is_404(self):
        res = self.get("POL_NOT_EXIST", response(make_page([make_item()])))
        self.assertEqual(res.status_code, 404)
        self.assertContains(res, "정책을 찾을 수 없어요", status_code=404)

    def test_malformed_ids_are_404_without_calling_api(self):
        for path in ("/policies/pol_010/", "/policies/POL-010/", "/policies/abc/", "/policies/POL_010",
                     "/policies/" + "POL_" + "A" * 200 + "/", "/policies/POL_%3Cx%3E/"):
            with self.subTest(path), patch_get() as get:
                res = self.client.get(path)
                self.assertEqual(res.status_code, 404 if path != "/policies/POL_010" else 301)
                get.assert_not_called()

    def test_backend_failures_are_503_without_internal_details(self):
        cases = {
            "timeout": TIMEOUT,
            "connection": CONNECTION_ERROR,
            "http 500": response(None, status=500),
            "invalid json": response(invalid_json=True),
            "missing fields": response(make_page([make_item(policy_name=None)])),
        }
        for name, reply in cases.items():
            with self.subTest(name), self.assertLogs("policies.views", "WARNING"):
                res = self.get("POL_TEST_001", reply)
                self.assertEqual(res.status_code, 503)
                body = res.content.decode()
                self.assertIn("정책 정보를 잠시 불러올 수 없어요", body)
                self.assertNotIn("fastapi.internal.test", body)
                self.assertNotIn("Traceback", body)

    def test_theme_follows_react_link_and_defaults_to_light(self):
        """React 상세 링크의 ?theme=dark만 다크로 받고, 나머지 값은 기본 라이트로 둔다(#122)."""
        cases = {"": "light", "?theme=dark": "dark", "?theme=light": "light",
                 "?theme=DARK": "light", "?theme=%22%3E%3Cscript%3E": "light"}
        for query, theme in cases.items():
            with self.subTest(query), patch_get(response(make_page([make_item()]))):
                res = self.client.get(f"/policies/POL_TEST_001/{query}")
                self.assertEqual(res.status_code, 200)
                body = res.content.decode()
                self.assertIn(f'<html lang="ko" data-theme="{theme}">', body)
                self.assertNotIn("<script>", body.split("</head>")[0])

    def test_error_pages_keep_dark_theme(self):
        with patch_get(response(make_page([make_item()]))):
            res = self.client.get("/policies/POL_NOT_EXIST/?theme=dark")
        self.assertContains(res, 'data-theme="dark"', status_code=404)
        with self.assertLogs("policies.views", "WARNING"), patch_get(TIMEOUT):
            res = self.client.get("/policies/POL_TEST_001/?theme=dark")
        self.assertContains(res, 'data-theme="dark"', status_code=503)

    def test_only_get_is_allowed(self):
        with patch_get() as get:
            self.assertEqual(self.client.post("/policies/POL_TEST_001/").status_code, 405)
            self.assertEqual(self.client.put("/policies/POL_TEST_001/").status_code, 405)
        get.assert_not_called()


class ScheduleViewTests(SimpleTestCase):
    def schedule(self, **values):
        base = {"evaluated_on": today(), "start_date": None, "end_date": None, "is_ongoing": False,
                "days_to_start": None, "days_to_end": None}
        base.update(values)
        return base

    def test_open_with_deadline(self):
        end = (date.fromisoformat(today()) + timedelta(days=5)).isoformat()
        view = schedule_view("open", self.schedule(end_date=end, days_to_end=5), today())
        self.assertEqual((view["label"], view["badge"]), ("접수 중", "마감 D-5"))
        self.assertIn(end, view["period"])

    def test_stale_or_inconsistent_schedule_is_not_asserted(self):
        stale = schedule_view("open", self.schedule(evaluated_on="2000-01-01", is_ongoing=True), today())
        self.assertEqual((stale["status"], stale["label"]), ("unknown", "일정 재확인 필요"))
        # React(frontend/src/lib/applicationSchedule.ts STALE_SCHEDULE_PERIOD)와 같은 문구다.
        self.assertEqual(stale["period"], "이전 기준의 접수 안내예요. 공식 원문에서 현재 일정을 확인해 주세요.")
        wrong = schedule_view("closed", self.schedule(is_ongoing=True), today())
        self.assertEqual((wrong["status"], wrong["label"]), ("unknown", "일정 확인 필요"))
        self.assertEqual(wrong["period"], "접수 상태와 일정이 일치하지 않아 공식 원문 확인이 필요해요.")

    def test_no_schedule_keeps_reception_without_dates(self):
        view = schedule_view("before", None, today())
        self.assertEqual((view["label"], view["badge"]), ("접수 예정", ""))
        self.assertEqual(view["period"], "공식 원문에서 확인해 주세요.")
