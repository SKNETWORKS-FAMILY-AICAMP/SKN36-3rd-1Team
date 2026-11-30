"""#204: 필수 조건(REQUIRES_CONDITION) 일부가 조건 트리에 없으면 자동 판정을 보류한다. DB 접속 없음.

트리만 평가하면 빠진 조건 없이 판정되므로(관계 일부만 적재된 DB 등) 전체 보류한다.
트리 쪽에만 조건이 더 있는 반대 방향(실데이터 POL_005)은 판정을 빠뜨리지 않으므로 보류하지 않는다.
정책·조건 ID는 형식 확인용 가상 값(sample_only)이다.
"""

from backend.eligibility.checker import check_eligibility
from database import hybrid_search as hs


def context(requires: list[str], tree_ids: list[str]) -> dict:
    tree = {"group_id": "GRP_T_ROOT", "logic": "AND", "groups": [], "relationship": {},
            "conditions": [{"condition_id": "COND_AGE_19_34", "type": "AGE", "operator": "BETWEEN", "value": "19~34",
                            "relationship": {}}]}
    return {"policy_id": "POL_T", "policy": {}, "documents": [],
            "eligibility": {"evaluated": False, "condition_tree": [tree], "unknown_logic_groups": [],
                            "structure_issues": [], "requires_condition_ids": requires,
                            "tree_condition_ids": tree_ids,
                            "tree_matches_requires_condition": set(requires) == set(tree_ids)}}


def codes(quality: dict) -> list[str]:
    return [warning["code"] for warning in quality["warnings"]]


def test_required_condition_missing_from_tree_holds_everything():
    quality = hs.assess_policy_data_quality(context(["COND_AGE_19_34", "COND_INCOME_SAMPLE"], ["COND_AGE_19_34"]))
    assert hs.QUALITY_TREE_MISSING_REQUIRED in codes(quality)
    warning = next(w for w in quality["warnings"] if w["code"] == hs.QUALITY_TREE_MISSING_REQUIRED)
    assert warning["condition_ids"] == ["COND_INCOME_SAMPLE"]
    assert quality["hold_auto_eligibility"] is True
    assert "all" in quality["affected_attributes"]


def test_extra_conditions_only_in_tree_are_not_held():
    # 실데이터 POL_005처럼 REQUIRES_CONDITION 0개, 트리에만 조건이 있는 경우
    quality = hs.assess_policy_data_quality(context([], ["COND_AGE_19_34"]))
    assert hs.QUALITY_TREE_MISSING_REQUIRED not in codes(quality)
    assert quality["hold_auto_eligibility"] is False


def test_matching_tree_is_not_held():
    quality = hs.assess_policy_data_quality(context(["COND_AGE_19_34"], ["COND_AGE_19_34"]))
    assert quality["warnings"] == []


def test_checker_does_not_judge_when_required_condition_is_missing():
    ok = context(["COND_AGE_19_34"], ["COND_AGE_19_34"])
    broken = context(["COND_AGE_19_34", "COND_INCOME_SAMPLE"], ["COND_AGE_19_34"])
    rows = {}
    for name, ctx in (("ok", ok), ("broken", broken)):
        policy = {"policy_id": "POL_T", "graph_status": "FOUND", "graph": ctx,
                  "data_quality": hs.assess_policy_data_quality(ctx)}
        rows[name] = {row["field"]: row["status"] for row in check_eligibility({"age": 26}, policy)["conditions"]}
    assert rows["ok"]["age"] == "eligible"
    assert rows["broken"]["age"] == "needs_check"
