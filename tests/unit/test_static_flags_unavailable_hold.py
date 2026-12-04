"""정적 품질 목록을 적용하지 못하면(stale·missing) 정책마다 자동 판정을 보류하는지 확인한다 (#197).

목록을 못 쓰면 flags_by_policy가 비어 정책별 보류 신호(연령 표기 오류 등)가 사라진다.
최상위 warnings 문자열은 Checker·Pipeline이 보지 않으므로, 정책별 data_quality에 보류가 남아야 한다.
DB·실제 목록 파일을 쓰지 않는다 (sample_only).
"""

from unittest import mock

import pytest

from backend.eligibility.checker import check_eligibility
from database import hybrid_search as hs
from database.unknown_group_scope import scoped_income_quality_attributes


def _age_tree() -> dict:
    return {"condition_tree": [{"group_id": "GRP_T_ROOT", "logic": "AND", "groups": [],
                                "conditions": [{"condition_id": "COND_AGE_19_34", "type": "AGE",
                                                "operator": "BETWEEN", "value": "19~34"}]}],
            "unknown_logic_groups": [], "structure_issues": []}


def _income_unknown_tree() -> dict:
    tree = _age_tree()
    tree["condition_tree"][0]["groups"] = [{"group_id": "GRP_T_INC", "logic": "UNKNOWN", "groups": [],
                                            "conditions": [{"type": "INCOME", "value": "pending"}]}]
    tree["unknown_logic_groups"] = ["GRP_T_INC"]
    return tree


def _combine(status: str, eligibility: dict) -> dict:
    context = {"policy_id": "POL_T", "policy": {"policy_id": "POL_T"}, "regions": [],
               "documents": [{"document_id": "DOC_T"}], "eligibility": eligibility}
    search = {"query": "sample_only", "hits": [{"rank": 1, "score": 0.9, "chunk_id": "CHK_T", "policy_id": "POL_T",
                                                "document_id": "DOC_T", "policy_name": "가상 정책 sample_only"}]}
    loaded = {"status": status, "file": "sample_only.json", "flags_by_policy": {}}
    with mock.patch.object(hs.dqf, "load_flags", return_value=loaded):
        return hs.combine_policy_evidence(search, {"policies": {"POL_T": context}})


def _codes(entry: dict) -> list[str]:
    return [warning["code"] for warning in entry["data_quality"]["warnings"]]


@pytest.mark.parametrize("status", ["stale", "missing"])
def test_unavailable_flags_hold_every_policy(status):
    combined = _combine(status, _age_tree())
    entry = combined["policies"][0]
    assert hs.QUALITY_STATIC_FLAGS_UNAVAILABLE in _codes(entry)
    quality = entry["data_quality"]
    assert quality["hold_auto_eligibility"] is True
    assert hs.QUALITY_STATIC_FLAGS_UNAVAILABLE in quality["hold_reasons"]
    assert "all" in quality["affected_attributes"]
    assert combined["data_quality_summary"][hs.QUALITY_STATIC_FLAGS_UNAVAILABLE] == 1
    assert any(status in warning for warning in combined["warnings"])      # 기존 최상위 경고도 그대로


@pytest.mark.parametrize("status", ["applied", "not_applicable"])
def test_applied_or_not_applicable_flags_do_not_add_hold(status):
    entry = _combine(status, _age_tree())["policies"][0]
    assert hs.QUALITY_STATIC_FLAGS_UNAVAILABLE not in _codes(entry)
    assert entry["data_quality"]["hold_auto_eligibility"] is False


def test_checker_holds_age_when_flags_are_stale():
    applied = _combine("applied", _age_tree())["policies"][0]
    stale = _combine("stale", _age_tree())["policies"][0]
    age_ok = [row for row in check_eligibility({"age": 26}, applied)["conditions"] if row["field"] == "age"]
    age_held = [row for row in check_eligibility({"age": 26}, stale)["conditions"] if row["field"] == "age"]
    assert age_ok[0]["status"] == "eligible"
    assert age_held[0]["status"] == "needs_check"


def test_income_only_unknown_is_not_narrowed_when_flags_are_stale():
    # 소득만 UNKNOWN인 정책은 원래 소득만 보류하도록 범위를 좁힌다. 목록 미적용 경고가 있으면 좁히지 않는다.
    eligibility = _income_unknown_tree()
    applied = _combine("applied", eligibility)["policies"][0]["data_quality"]
    stale = _combine("stale", eligibility)["policies"][0]["data_quality"]
    assert scoped_income_quality_attributes(eligibility, applied) == {"income"}
    assert scoped_income_quality_attributes(eligibility, stale) is None
