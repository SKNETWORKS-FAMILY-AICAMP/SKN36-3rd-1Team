"""v1.18 조건 사유 코드가 Pipeline·화면 요약·Generator 입력·HTTP 응답에서 빠지거나 검증에 걸리지 않는지 확인한다.

DB·LLM 호출 없음. 정책·조건 트리는 모두 가상 데이터(sample_only)다.
"""

import copy
from importlib.util import find_spec
import unittest
from unittest.mock import Mock

from test_rag_pipeline import answer, policy

from backend.api.schemas import AskRequest, UserProfile
from backend.eligibility.checker import check_eligibility, summarize_conditions_for_display
from backend.rag.pipeline import AskError, _is_display_row, run_ask_pipeline

HAS_API_DEPS = find_spec("fastapi") is not None and find_spec("httpx") is not None
if HAS_API_DEPS:
    from fastapi.testclient import TestClient

    from backend.api.main import create_app

AGE = {"type": "AGE", "operator": "BETWEEN", "value": "19~34", "name": "가상 나이"}


def age_policy(pid="POL_RC", quality=None):
    tree = {"group_id": f"{pid}_ROOT", "logic": "AND", "conditions": [AGE], "groups": []}
    return policy(pid, 1, policy_name="가상 사유 코드 정책", data_quality=quality or {},
                  graph={"policy": {"application_period": "상시신청"},
                         "eligibility": {"condition_tree": [tree], "unknown_logic_groups": [], "structure_issues": []}})


def unknown_policy(pid="POL_RC_UNKNOWN"):
    tree = {"group_id": f"{pid}_ROOT", "logic": "UNKNOWN", "conditions": [AGE], "groups": []}
    return policy(pid, 1, policy_name="가상 미확인 결합 정책",
                  data_quality={"hold_auto_eligibility": True, "affected_attributes": ["all"]},
                  graph={"policy": {"application_period": "상시신청"},
                         "eligibility": {"condition_tree": [tree], "unknown_logic_groups": [f"{pid}_ROOT"],
                                         "structure_issues": []}})


class PipelineReasonCodeTests(unittest.TestCase):
    def ask(self, item, age_value, **kwargs):
        self.generate = Mock(return_value=answer("가상 답변 [1]"))
        search = Mock(side_effect=lambda *a, **k: {"policies": [copy.deepcopy(item)]})
        request = AskRequest(question="가상 정책 신청할 수 있나요?",
                             profile=UserProfile(age=age_value, region="서울", income=None), history=[])
        return run_ask_pipeline(request, search_fn=search, check_fn=check_eligibility,
                                generate_fn=self.generate, **kwargs)

    def test_checker_code_reaches_response_but_not_generator_input(self):
        response = self.ask(age_policy(), None)
        rows = response.policy_checks[0].conditions
        self.assertEqual([(row.field, row.reason_code) for row in rows], [("age", "missing_age"), ("eligibility", None)])
        # LLM에는 사람이 읽는 사유 문장만 넘긴다. 내부 코드(missing_age 등)가 답변에 옮겨지지 않게 한다.
        generator_rows = self.generate.call_args.args[2][0]["conditions"]
        self.assertTrue(all("reason_code" not in row for row in generator_rows))
        self.assertEqual([row["reason"] for row in generator_rows], [row.reason for row in rows])

    def test_unknown_group_code_survives_pipeline_hold(self):
        rows = self.ask(unknown_policy(), 25).policy_checks[0].conditions
        self.assertEqual(rows[0].reason_code, "unknown_group")
        self.assertEqual(rows[0].status, "needs_check")

    def test_display_summary_keeps_codes(self):
        rows = self.ask(age_policy(), None, display_fn=summarize_conditions_for_display).policy_checks[0].conditions
        self.assertEqual(rows[0].reason_code, "missing_age")

    def test_display_fn_cannot_invent_or_change_codes(self):
        def relabel(conditions):
            return [{**row, "reason_code": "quality_hold"} if row["field"] == "age" else row for row in conditions]

        with self.assertRaises(AskError) as caught:
            self.ask(age_policy(), None, display_fn=relabel)
        self.assertEqual(caught.exception.code, "ELIGIBILITY_OUTPUT_INVALID")


class DisplayRowReasonCodeTests(unittest.TestCase):
    def row(self, reason, code=None):
        return {"field": "housing", "label": "가구·주거 조건", "status": "needs_check", "reason": reason, "reason_code": code}

    def test_merged_row_code_must_match_joined_rows(self):
        same = [self.row("가상 A", "quality_hold"), self.row("가상 B", "quality_hold")]
        mixed = [self.row("가상 A", "quality_hold"), self.row("가상 B")]
        merged = {**self.row("가상 A / 가상 B")}
        self.assertTrue(_is_display_row({**merged, "reason_code": "quality_hold"}, same))
        self.assertFalse(_is_display_row({**merged, "reason_code": None}, same))
        self.assertTrue(_is_display_row({**merged, "reason_code": None}, mixed))
        self.assertFalse(_is_display_row({**merged, "reason_code": "quality_hold"}, mixed))

    def test_rows_without_reason_code_key_are_still_accepted(self):
        original = [self.row("가상 A"), self.row("가상 B")]
        merged = {key: value for key, value in self.row("가상 A / 가상 B").items() if key != "reason_code"}
        self.assertTrue(_is_display_row(merged, original))
        self.assertFalse(_is_display_row({**merged, "followup": "x"}, original))


@unittest.skipUnless(HAS_API_DEPS, "fastapi/httpx 미설치")
class HttpReasonCodeTests(unittest.TestCase):
    def test_response_json_carries_reason_code(self):
        session = Mock()
        session.search_policy_context.return_value = {"policies": [age_policy()]}
        app = create_app(session_factory=Mock(return_value=session), check_fn=check_eligibility,
                         generate_fn=Mock(return_value=answer("가상 답변 [1]")))
        with TestClient(app) as client:
            body = client.post("/api/ask", json={"question": "가상 정책 신청할 수 있나요?",
                                                 "profile": {"age": None, "region": "서울", "income": None},
                                                 "history": []}).json()
        rows = body["policy_checks"][0]["conditions"]
        self.assertEqual([row["reason_code"] for row in rows], ["missing_age", None])
        self.assertTrue(all("reason_code" in row for row in rows))


if __name__ == "__main__":
    unittest.main(verbosity=2)
