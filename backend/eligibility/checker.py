"""SSOK 자격 조건 판정기 (ask_contract v1.0).

입력은 Hybrid 검색 결과의 정책 객체 한 건이다.
DB/LLM 호출이나 입력 변형을 하지 않는다.
조건의 'eligible'은 개별/논리 조건의 충족일 뿐
정책 신청 자격 보증이 아니다.
"""

from __future__ import annotations

import math
import re
from datetime import date, datetime

from backend.core.contract import MAX_VALID_AGE, PROFILE_INPUT_FIELDS
from database.eligibility_fields import ALL_ELIGIBILITY_FIELDS, SCOPED_ELIGIBILITY_FIELDS
from database.timezones import KST as PROJECT_KST
from database.unknown_group_scope import (
    can_preserve_scoped_failed_root,
    normalize_quality_affected_attributes,
    scoped_income_quality_attributes,
    unavailable_group,
)

# 공통 KST 상수(database/timezones.py). 기존 import 경로(backend.eligibility.checker.KST)는 그대로 쓸 수 있다.
KST = PROJECT_KST

OK, NO, CHECK = "eligible", "ineligible", "needs_check"

_LABELS = {
    "age": "나이",
    "region": "거주 지역",
    "income": "소득",
    "housing": "가구·주거 조건",
    "children": "자녀 월령",
    "eligibility": "자격 요건",
}

# 결합 논리(logic)가 UNKNOWN인 그룹의 사유. 내부 값 'UNKNOWN'을 사용자 문구에 쓰지 않는다.
# 화면(frontend/src/lib/conditionGroups.ts·TurnView.tsx)도 이 문구로 미판정 행을 알아본다.
UNKNOWN_GROUP_REASON = "조건을 묶는 방식이 확인되지 않아 자동 판정할 수 없습니다."

# 화면이 구분해야 하는 사유 종류 코드(ask_contract v1.18 §8.3 `conditions[].reason_code`). 값은 이 한 곳에서 관리한다.
# 화면(frontend/src/config/checkerReasons.ts CHECKER_REASON_CODE)과 API 검증(backend/api/schemas.py)이 이 값을 쓴다.
# 한 행에는 코드 하나만 붙는다. 품질 보류 문구가 덧붙으면 미입력(missing_age)은 quality_hold로 바뀌고,
# 그룹 구조 코드(unknown_group·invalid_group)와 quality_requirement는 행의 첫 사유라 그대로 둔다. 그 밖의 사유는 코드 없음(null).
REASON_CODE_MISSING_AGE = "missing_age"  # 나이 미입력
REASON_CODE_UNKNOWN_GROUP = "unknown_group"  # 조건 결합 방식(UNKNOWN 그룹) 미확인
REASON_CODE_INVALID_GROUP = "invalid_group"  # 조건 그룹 내부 구조 오류
REASON_CODE_QUALITY_REQUIREMENT = "quality_requirement"  # 품질 경고로 자격 요건 확인 필요(빈 항목 자리)
REASON_CODE_QUALITY_HOLD = "quality_hold"  # 품질 경고로 판정 보류(기존 사유 뒤에 덧붙음)
REASON_CODES = frozenset({
    REASON_CODE_MISSING_AGE,
    REASON_CODE_UNKNOWN_GROUP,
    REASON_CODE_INVALID_GROUP,
    REASON_CODE_QUALITY_REQUIREMENT,
    REASON_CODE_QUALITY_HOLD,
})

_GROUP_REASONS = {
    "AND": "모든 조건을 충족해야 합니다(종합 결과).",
    "OR": "조건 중 하나 이상 충족해야 합니다(종합 결과).",
    "NOT": "해당 조건이 충족되지 않아야 합니다(종합 결과).",
}

NO_UPPER_LIMIT_SENTINEL = 120
# 원문 검토 메모는 화면 사유에 붙으므로 이 길이까지만 쓴다.
MAX_REVIEW_TEXT_LENGTH = 300


def _is_valid_age(age: object) -> bool:
    """사용자 만 나이가 유효한 범위(0~120)인지 확인한다."""
    return (
        isinstance(age, int)
        and not isinstance(age, bool)
        and 0 <= age <= MAX_VALID_AGE
    )


def _is_valid_age_range(low: int, high: int) -> bool:
    """추출 데이터가 허용하는 연령 구간의 순서·범위를 확인한다."""
    return 0 <= low <= high <= MAX_VALID_AGE


def _is_unverified_full_age_range(low: int, high: int) -> bool:
    """0~120은 공식 연령 제한을 확정할 수 없는 포괄적 추출 범위다."""
    return low == 0 and high == NO_UPPER_LIMIT_SENTINEL


def _has_no_upper_limit(low: int, high: int) -> bool:
    """상한 120 관례를 무제한으로 표현할지 결정한다.

    0~120은 광범위한 추출 범위이므로 자동으로
    연령 무제한이라 단정하지 않는다.
    """
    return (
        low >= 0
        and high == NO_UPPER_LIMIT_SENTINEL
        and not _is_unverified_full_age_range(low, high)
    )


_AGE_RANGE = re.compile(
    r"^\s*(\d{1,3})\s*(?:~|～|–|—|-)\s*(\d{1,3})\s*$"
)


def _result(
    field: str,
    status: str,
    reason: str,
    label: str | None = None,
    reason_code: str | None = None,
) -> dict:
    item = {
        "field": field,
        "label": label or _LABELS.get(field, "기타 자격 조건"),
        "status": status,
        "reason": reason,
    }
    # 코드가 있는 사유에만 키를 넣는다. 생략은 API 응답(ConditionResult)에서 null이 된다. 그 밖의 행 모양은 그대로다.
    if reason_code is not None:
        item["reason_code"] = reason_code
    return item


def _field(condition: dict) -> str:
    kind = str(condition.get("type") or "").upper()

    if kind == "AGE":
        return "age"

    if kind in {"REGION", "RESIDENCE", "LOCATION"}:
        return "region"

    if kind == "INCOME":
        return "income"

    # #39: Explicit non-child month conditions must not be evaluated using
    # child_age_months. Older graph / mock conditions may lack both name and
    # condition_id; preserve their established SPECIAL_TARGET + months contract.
    condition_id = str(condition.get("condition_id") or "").strip()
    name = str(condition.get("name") or "").strip()
    if (
        kind == "SPECIAL_TARGET"
        and str(condition.get("unit") or "").strip() == "개월"
        and (
            condition_id.startswith("COND_CHILD_AGE_")
            # Names must explicitly describe an age, not childcare service
            # duration, benefit period, or another measurement in months.
            or bool(re.search(
                r"(?:자녀|영아|영유아|아이|아기)\s*(?:의\s*)?"
                r"(?:월령|연령|나이)", name,
            ))
            or (not condition_id and not name)
        )
    ):
        return "children"

    return {
        "EMPLOYMENT": "employment",
        "EDUCATION": "education",
        "HOUSING_HOUSEHOLD": "housing",
        "SPECIAL_TARGET": "target",
    }.get(kind, "eligibility")


def _children_condition(condition: dict, profile: dict) -> dict:
    """자녀 월령 조건(LT·LTE, 개월)을 입력한 child_age_months와 비교한다."""
    # 신청자 나이(age)와 자녀 월령(child_age_months)을 구분한다.
    raw = str(condition.get("value") or "").strip()
    operator = str(
        condition.get("operator") or ""
    ).strip().upper()

    match = re.fullmatch(
        r"(\d{1,3})\s*(?:개월)?", raw
    )

    if (
        operator not in {"LT", "LTE"}
        or match is None
        or int(match.group(1)) <= 0
    ):
        return _result(
            "children",
            CHECK,
            "자녀 월령 조건의 정확한 비교 기준을 확인해야 합니다.",
        )

    limit = int(match.group(1))
    comparison = "미만" if operator == "LT" else "이하"
    months = profile.get("child_age_months")

    if months is None:
        return _result(
            "children",
            CHECK,
            f"자녀 월령(개월 수)을 확인해야 합니다. "
            f"기준: {limit}개월 {comparison}.",
        )

    if type(months) is not int or months < 0:
        return _result(
            "children",
            CHECK,
            "유효한 자녀 월령을 확인할 수 없습니다.",
        )

    eligible = (
        months < limit
        if operator == "LT"
        else months <= limit
    )

    status = OK if eligible else NO

    return _result(
        "children",
        status,
        f"자녀 월령 {limit}개월 {comparison} 기준에 "
        f"입력한 {months}개월은 "
        + (
            "포함됩니다."
            if eligible
            else "포함되지 않습니다."
        ),
    )


def _age_condition(condition: dict, profile: dict) -> dict:
    """신청자 만 나이 조건(BETWEEN)을 입력한 age와 비교한다."""
    field = "age"
    age = profile.get("age")

    if age is None:
        return _result(
            field,
            CHECK,
            "사용자의 만 나이가 입력되지 않았습니다.",
            reason_code=REASON_CODE_MISSING_AGE,
        )

    if not _is_valid_age(age):
        return _result(
            field,
            CHECK,
            "유효한 만 나이를 확인할 수 없습니다.",
        )

    match = _AGE_RANGE.fullmatch(
        str(condition.get("value") or "")
    )

    if (
        condition.get("operator") != "BETWEEN"
        or not match
    ):
        return _result(
            field,
            CHECK,
            "연령 조건 형식을 해석할 수 없어 "
            "원문 확인이 필요합니다.",
        )

    low, high = map(int, match.groups())

    if not _is_valid_age_range(low, high):
        return _result(
            field,
            CHECK,
            "연령 범위가 유효하지 않아 확인이 필요합니다.",
        )

    status = OK if low <= age <= high else NO

    if _is_unverified_full_age_range(low, high):
        return _result(
            field,
            status,
            f"입력한 만 {age}세는 데이터에 저장된 "
            "연령 범위에 포함됩니다. "
            "다만 실제 적용 연령 제한은 "
            "공식 공고로 확인해야 합니다.",
        )

    age_rule = (
        f"만 {low}세 이상(상한 없음)"
        if _has_no_upper_limit(low, high)
        else f"만 {low}~{high}세"
    )

    return _result(
        field,
        status,
        f"{age_rule} 기준에 입력한 만 {age}세가 "
        + (
            "포함됩니다."
            if status == OK
            else "포함되지 않습니다."
        ),
    )


def _condition(condition: dict, profile: dict) -> dict:
    field = _field(condition)

    if field == "children":
        return _children_condition(condition, profile)

    if field == "age":
        return _age_condition(condition, profile)

    if field == "region":
        return _result(
            field,
            CHECK,
            "지역 범위·거주 요건의 공식 근거 확인이 필요합니다.",
        )

    if field == "income":
        return _result(
            field,
            CHECK,
            "개인/가구 소득 및 중위소득 비교 기준을 확인해야 합니다.",
        )

    return _result(
        field,
        CHECK,
        f"{condition.get('name') or '이 조건'}"
        "은(는) 추가 확인이 필요합니다.",
    )


def _combine(logic: str, states: list[str]) -> str:
    """보수적 3값 논리. 비어 있는 조건은 언제나 미확인."""

    if not states:
        return CHECK

    if logic == "AND":
        return (
            NO if NO in states
            else OK if all(x == OK for x in states)
            else CHECK
        )

    if logic == "OR":
        return (
            OK if OK in states
            else NO if all(x == NO for x in states)
            else CHECK
        )

    if logic == "NOT":
        if len(states) != 1:
            return CHECK

        return {
            OK: NO,
            NO: OK,
            CHECK: CHECK,
        }[states[0]]

    return CHECK


def _walk(
    group: dict,
    profile: dict,
    depth: int = 0,
    *,
    issues: set[str] | None = None,
    required_and_path: bool = False,
    affected: set[str] | None = None,
    certain_failures: list[bool] | None = None,
    exclusion_trace: dict | None = None,
) -> tuple[str, list[dict]]:
    """Evaluate once; optionally retain references for exclusion display.

    The trace references the exact result dictionaries in `items`, so the
    later data-quality downgrades are visible without reevaluating conditions.
    """

    if unavailable_group(group, depth):
        if issues is not None:
            issues.add("invalid_group")
        return CHECK, [
            _result(
                "eligibility",
                CHECK,
                "조건 그룹이 누락·순환되었거나 "
                "깊이 제한을 초과했습니다.",
            )
        ]

    logic = str(
        group.get("logic") or "UNKNOWN"
    ).upper()

    if logic not in {"AND", "OR", "NOT"}:
        if issues is not None:
            issues.add("unknown_logic")
        return CHECK, [
            _result(
                "eligibility",
                CHECK,
                UNKNOWN_GROUP_REASON,
                reason_code=REASON_CODE_UNKNOWN_GROUP,
            )
        ]

    items = []
    states = []

    conditions = group.get("conditions")
    children = group.get("groups")

    if (
        not isinstance(conditions, list)
        or not isinstance(children, list)
    ):
        if issues is not None:
            issues.add("invalid_group")
        return CHECK, [
            _result(
                "eligibility",
                CHECK,
                "조건 그룹의 내부 구조가 올바르지 않습니다.",
                reason_code=REASON_CODE_INVALID_GROUP,
            )
        ]

    if exclusion_trace is not None:
        exclusion_trace.update(logic=logic, conditions=[], groups=[])

    for condition in conditions:
        if not isinstance(condition, dict):
            if issues is not None:
                issues.add("invalid_condition")
            item = _result(
                "eligibility",
                CHECK,
                "해석할 수 없는 조건 형식입니다.",
            )
        else:
            item = _condition(condition, profile)

        items.append(item)
        states.append(item["status"])
        if exclusion_trace is not None:
            exclusion_trace["conditions"].append((condition, item))
        if (
            certain_failures is not None
            and required_and_path
            and logic == "AND"
            and isinstance(condition, dict)
            and affected is not None
            and _field(condition) not in affected
            and item["status"] == NO
        ):
            certain_failures[0] = True

    for child in children:
        child_trace = {} if exclusion_trace is not None else None
        status, nested = _walk(
            child,
            profile,
            depth + 1,
            issues=issues,
            required_and_path=required_and_path and logic == "AND",
            affected=affected,
            certain_failures=certain_failures,
            exclusion_trace=child_trace,
        )

        states.append(status)
        items.extend(nested)
        if exclusion_trace is not None:
            exclusion_trace["groups"].append(child_trace)

    group_status = _combine(logic, states)

    # 결과가 프론트 및 LLM에 그대로 전달되므로 내부 group_id는 노출하지 않는다.
    group_item = _result(
        "eligibility",
        group_status,
        _GROUP_REASONS[logic],
    )
    items.append(group_item)
    if exclusion_trace is not None:
        exclusion_trace["result"] = group_item

    return group_status, items

def _is_confirmed_exclusion_match(
    condition: dict,
    item: dict,
    affected: set[str],
    required_status: str = OK,
) -> bool:
    """Only prove a leaf's actual post-quality-gate truth value.

    Both eligible and ineligible leaves are useful for nested NOT, but an
    affected, uncertain or placeholder age criterion proves neither.
    """
    if (
        required_status not in {OK, NO}
        or item["status"] != required_status
        or ALL_ELIGIBILITY_FIELDS in affected
        or "exclusion" in affected
        or _field(condition) in affected
    ):
        return False

    if _field(condition) == "age":
        match = _AGE_RANGE.fullmatch(str(condition.get("value") or ""))
        if match is not None:
            low, high = map(int, match.groups())
            if _is_unverified_full_age_range(low, high):
                return False

    return True


def _exclusion_proofs(
    trace: dict,
    affected: set[str],
    required_status: str,
) -> list[list[tuple[dict, dict, str]]]:
    """Prove true *or* false from _walk's already evaluated result trace.

    A proof is a conjunction of (source condition, result item, needed truth).
    Multiple proofs are alternative, individually sufficient explanations.
    No condition is evaluated a second time. NOT reverses the required
    truth; AND/OR use their dual rules (De Morgan for negative proofs).
    """
    if not isinstance(trace, dict) or required_status not in {OK, NO}:
        return []
    logic = trace.get("logic")
    if logic not in {"AND", "OR", "NOT"}:
        return []
    if trace.get("result", {}).get("status") != required_status:
        return []

    conditions = trace.get("conditions")
    groups = trace.get("groups")
    if not isinstance(conditions, list) or not isinstance(groups, list):
        return []
    if not conditions and not groups:
        return []

    def leaf_proofs(pair: tuple, target: str) -> list[list[tuple[dict, dict, str]]]:
        if not isinstance(pair, tuple) or len(pair) != 2:
            return []
        condition, item = pair
        if (
            not isinstance(condition, dict)
            or not isinstance(item, dict)
            or not _is_confirmed_exclusion_match(condition, item, affected, target)
        ):
            return []
        return [[(condition, item, target)]]

    if logic == "NOT":
        if len(conditions) + len(groups) != 1:
            return []
        opposite = NO if required_status == OK else OK
        if conditions:
            return leaf_proofs(conditions[0], opposite)
        return _exclusion_proofs(groups[0], affected, opposite)

    need_all = (
        (logic == "AND" and required_status == OK)
        or (logic == "OR" and required_status == NO)
    )
    operands = [leaf_proofs(pair, required_status) for pair in conditions]
    operands.extend(_exclusion_proofs(child, affected, required_status) for child in groups)

    if need_all:
        # True AND / false OR requires evidence for every operand.
        if any(not alternatives for alternatives in operands):
            return []
        return [[atom for alternatives in operands for atom in alternatives[0]]]

    # False AND / true OR needs only one independently verified operand.
    return [proof for alternatives in operands for proof in alternatives]


def _collect_exclusion_reasons(
    trace: dict,
    affected: set[str],
) -> list[dict]:
    """Format proven mandatory NOT exclusions, preserving nested negation."""
    if ALL_ELIGIBILITY_FIELDS in affected or "exclusion" in affected:
        return []

    proofs: list[list[tuple[dict, dict, str]]] = []

    def visit(group: dict) -> None:
        if not isinstance(group, dict):
            return
        logic = group.get("logic")
        if logic == "AND":
            # A NOT beneath an optional OR must not be claimed as mandatory.
            for child in group.get("groups", ()):
                visit(child)
        elif logic == "NOT" and group.get("result", {}).get("status") == NO:
            proofs.extend(_exclusion_proofs(group, affected, NO))

    visit(trace)
    reasons: list[dict] = []
    seen = set()
    for proof in proofs:
        if not proof:
            continue

        def explanation(atom: tuple[dict, dict, str]) -> str:
            condition, item, status = atom
            if status == OK:
                return item["reason"].rstrip(".")
            # A negative proof is a *non-match*, never a matching exclusion.
            name = condition.get("name")
            if not isinstance(name, str) or not name.strip():
                name = item["label"] + " 기준"
            return f"{name.strip()}에 해당하지 않음"

        if len(proof) == 1:
            _, item, status = proof[0]
            field, label = item["field"], item["label"]
            if status == OK:
                reason = (
                    f"{item['reason'].rstrip('.')}."
                    " 해당 조건은 지원 제외 기준이며,"
                    " 입력하신 정보가 제외 대상에 해당합니다."
                )
            else:
                reason = (
                    f"{explanation(proof[0])}."
                    " 해당 미충족 조건이 지원 제외 기준에 해당합니다."
                )
        else:
            fields = {item["field"] for _, item, _ in proof}
            field = proof[0][1]["field"] if len(fields) == 1 else "eligibility"
            label = f"{_LABELS.get(field, '자격 요건')} (복합 제외 조건)"
            details = " / ".join(explanation(atom) for atom in proof)
            reason = (
                "다음 조건을 모두 충족하여 결합된 지원 제외 기준에 해당합니다: "
                f"{details}."
            )

        key = (field, label, reason)
        if key in seen:
            continue
        seen.add(key)
        reasons.append({"field": field, "label": label, "reason": reason})

    return reasons


def certain_required_and_failure(
    eligibility: dict, profile: dict, affected: set[str]
) -> bool:
    """Independently verify the proof at the Pipeline trust boundary.

    Checker itself reuses the original _walk results and never calls this
    function. Pipeline accepts serialized results, so it must not trust a
    caller-supplied `ineligible` root without checking its original condition.
    """
    trees = eligibility.get("condition_tree") if isinstance(eligibility, dict) else None
    if not isinstance(trees, list) or len(trees) != 1:
        return False

    def find(group: dict, depth: int) -> bool:
        if unavailable_group(group, depth):
            return False
        if str(group.get("logic") or "").upper() != "AND":
            return False
        conditions = group.get("conditions")
        children = group.get("groups")
        if not isinstance(conditions, list) or not isinstance(children, list):
            return False
        if any(
            isinstance(condition, dict)
            and _field(condition) not in affected
            and _condition(condition, profile)["status"] == NO
            for condition in conditions
        ):
            return True
        return any(find(child, depth + 1) for child in children)

    return find(trees[0], 0)


def _affected_fields(
    quality: dict,
    eligibility: dict,
    graph_missing: bool,
    *,
    scoped_unknown: set[str] | None = None,
) -> set[str]:

    if graph_missing:
        return {ALL_ELIGIBILITY_FIELDS}

    if eligibility.get("structure_issues"):
        return {ALL_ELIGIBILITY_FIELDS}

    if scoped_unknown is not None:
        return scoped_unknown
    if eligibility.get("unknown_logic_groups"):
        return {ALL_ELIGIBILITY_FIELDS}

    if not quality.get("hold_auto_eligibility"):
        return set()

    return normalize_quality_affected_attributes(quality.get("affected_attributes"))


def _safe_review_text(value: object) -> str:
    """검토 메모는 문자열만 사용하고 비정상 입력은 제외한다."""
    if not isinstance(value, str):
        return ""

    return " ".join(value.split())[:MAX_REVIEW_TEXT_LENGTH]


# 원문 검토 안내 행의 라벨. 그래프 조건 행(가구·주거 조건 등)과 구분하는 데도 쓴다.
_SOURCE_REVIEW_LABELS = {"income": "소득 요건", "household": "가구 요건"}


def _source_review_conditions(
    policy_node: dict,
    profile: dict,
) -> list[dict]:
    """소득·가구 원문 검토 정보를 기존 reason으로 전달한다.

    not_specified / not_reviewed / specified:
        별도 확인 항목 생성하지 않음

    needs_review:
        needs_check 항목 및 확인 사유 생성

    별도 followup 출력 키는 추가하지 않는다.
    """

    results = []

    for prefix, field in (("income", "income"), ("household", "housing")):
        label = _SOURCE_REVIEW_LABELS[prefix]
        status = policy_node.get(
            f"{prefix}_source_review"
        )

        if status != "needs_review":
            continue

        followup = policy_node.get(
            f"{prefix}_followup"
        )

        if (
            not isinstance(followup, str)
            or followup not in {"ask_user", "check_notice"}
        ):
            followup = "check_notice"

        parts = [
            f"{label}의 공식 원문 기준을 "
            "추가 확인해야 합니다."
        ]

        check_point = _safe_review_text(
            policy_node.get(f"{prefix}_check_point")
        )

        source_note = _safe_review_text(
            policy_node.get(f"{prefix}_source_note")
        )

        if check_point:
            parts.append(
                f"확인할 항목: {check_point}"
            )

        if source_note:
            parts.append(
                f"원문 검토 메모: {source_note}"
            )

        if followup == "ask_user":
            if prefix == "income":
                income = profile.get("income")

                if (
                    type(income) in (int, float)
                    and income >= 0
                    and math.isfinite(income)
                ):
                    parts.append(
                        "입력된 소득에 적용할 공식 "
                        "비교 기준을 확인해 주세요."
                    )
                else:
                    parts.append(
                        "필요한 소득 정보를 추가로 "
                        "확인해 주세요."
                    )
            else:
                parts.append(
                    "가구 관련 추가 정보를 "
                    "답변 본문에서 확인해 주세요."
                )
        else:
            parts.append(
                "공식 공고의 해당 항목을 확인해 주세요."
            )

        results.append(
            _result(
                field,
                CHECK,
                " ".join(parts),
                label,
            )
        )

    return results


def _reception_status(policy: dict, *, evaluated_on: date | None = None) -> str:
    """공식 날짜 및 상시 접수 여부로 신청 상태를 판정한다.

    날짜는 Hybrid 검색 결과의 graph.policy에서 읽는다.
    """

    graph = policy.get("graph")
    if not isinstance(graph, dict):
        return "unknown"

    policy_node = graph.get("policy")
    if not isinstance(policy_node, dict):
        return "unknown"

    start_value = policy_node.get("application_start")
    end_value = policy_node.get("application_end")
    ongoing_value = policy_node.get("application_is_ongoing")

    def parse_iso_date(
        value: object,
    ) -> tuple[date | None, bool]:

        if (
            value is None
            or (
                isinstance(value, str)
                and not value.strip()
            )
        ):
            return None, True

        if (
            not isinstance(value, str)
            or not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}", value
            )
        ):
            return None, False

        try:
            return date.fromisoformat(value), True
        except ValueError:
            return None, False

    begin, start_valid = parse_iso_date(start_value)
    finish, end_valid = parse_iso_date(end_value)

    if not start_valid or not end_valid:
        return "unknown"

    if (
        begin is not None
        and finish is not None
        and begin > finish
    ):
        return "unknown"

    if ongoing_value is True and finish is not None:
        return "unknown"

    today = evaluated_on if evaluated_on is not None else datetime.now(KST).date()

    if begin is not None and today < begin:
        return "before"

    if begin is not None and finish is not None:
        return (
            "closed"
            if today > finish
            else "open"
        )

    if finish is None and ongoing_value is True:
        return "open"

    return "unknown"



# '마감 임박': 접수 중이고 상시 접수가 아니며 마감까지 이 일수 이하로 남은 정책(목록 필터·화면 배지 공통).
SOON_WINDOW_DAYS = 7
# 마감순 정렬 순위. 마감일이 있는 접수 중 정책을 맨 앞에 두고 마감이 가까운 순으로 본다.
_DEADLINE_RANK = {"before": 1, "open": 2, "unknown": 3, "closed": 4}
DATED_OPEN_RANK = 0


def deadline_rank(reception_status: str, schedule: dict | None) -> int:
    """마감순 정렬 순위: 0 마감일이 있는 접수 중, 1 접수 예정, 2 그 밖의 접수 중(상시 등), 3 미확인, 4 마감."""
    if (reception_status == "open" and schedule and not schedule["is_ongoing"]
            and schedule["days_to_end"] is not None):
        return DATED_OPEN_RANK
    return _DEADLINE_RANK[reception_status]


def application_schedule(policy: dict, reception_status: str, *, evaluated_on: date | None = None) -> dict | None:
    """기존 접수 판정과 일치하는 구조화 날짜만 화면에 전달한다. 판정 규칙은 변경하지 않는다."""
    if reception_status == "unknown":
        return None
    today = evaluated_on if evaluated_on is not None else datetime.now(KST).date()
    if _reception_status(policy, evaluated_on=today) != reception_status:
        return None
    node = (policy.get("graph") or {}).get("policy") or {}
    start = (node.get("application_start") or "").strip() or None
    end = (node.get("application_end") or "").strip() or None
    is_ongoing = node.get("application_is_ongoing") is True
    days_to_end = (date.fromisoformat(end) - today).days if end else None
    return {"evaluated_on": today.isoformat(), "start_date": start, "end_date": end,
            "is_ongoing": is_ongoing,
            "days_to_start": (date.fromisoformat(start) - today).days if start else None,
            "days_to_end": days_to_end,
            "closing_soon": (reception_status == "open" and not is_ongoing and days_to_end is not None
                             and 0 <= days_to_end <= SOON_WINDOW_DAYS)}


# #42: AGE 조건 미추출 안내는 설명 문구에 신청자 연령이 명시된 때만 추가한다.
# '세대'·'개월'은 숫자 연령으로 보지 않는다. 0~0세는 API 오류이므로 원문 확인 대상이다.
_AGE_IN_DESCRIPTION = re.compile(
    r"(?<!\d)(?:만\s*)?\d{1,3}\s*"
    r"(?:(?:~|～|–|—|-)\s*\d{1,3}\s*)?세(?!대)"
)
_CHILD_AGE_TERMS = (
    "자녀", "손자녀", "아이", "아동", "영유아", "영아", "유아",
    "어린이", "미성년자", "태아", "신생아",
)
_CHILD_AGE_PATTERN = "|".join(map(re.escape, _CHILD_AGE_TERMS))
_AGE_SUBJECT_MARKER = re.compile(
    rf"(?P<child>{_CHILD_AGE_PATTERN})"
    r"|(?P<applicant>신청자|신청인|지원자|본인|부모|보호자|청년)"
)
_AGE_CLAUSE_BOUNDARY = re.compile(r"[,;；。.!?？\n/|]")
_CHILD_AFTER_AGE = re.compile(
    r"^\s*(?:(?:이상|이하|미만|초과|부터|까지|의|인)\s*)*"
    rf"(?:{_CHILD_AGE_PATTERN})"
)


def _has_applicant_age_mention(
    description: str, *, has_child_condition: bool,
) -> bool:
    """자녀 나이가 아닌 신청자 나이 표현만 인정한다.

    절 단위로 가까운 주어를 판단한다. 자녀 조건이 있는데 주어 없는 나이
    표현만 있으면 신청자 나이라고 추측하지 않는다.
    """
    for clause in _AGE_CLAUSE_BOUNDARY.split(description):
        for match in _AGE_IN_DESCRIPTION.finditer(clause):
            last_subject = None
            for subject in _AGE_SUBJECT_MARKER.finditer(clause, 0, match.start()):
                last_subject = subject.lastgroup

            if last_subject == "child" or _CHILD_AFTER_AGE.match(clause[match.end():]):
                continue
            if has_child_condition and last_subject != "applicant":
                continue
            return True
    return False


def _should_add_missing_age_notice(
    policy_node: dict,
    affected: set[str],
    conditions: list[dict],
    walk_issues: set[str],
) -> bool:
    """실제 AGE 판정 누락만 안내한다. 기존 _walk 결과만 사용한다.

    구조 오류·UNKNOWN·전체 품질 보류는 이미 포괄적인 확인 안내가 있다.
    일반 소득·가구 원문 검토는 나이와 별개이므로 제외 조건이 아니다.
    """
    if ALL_ELIGIBILITY_FIELDS in affected or walk_issues:
        return False

    # _walk가 만든 필드만 재사용하여 AGE 중복과 자녀 월령 혼동을 막는다.
    fields = {item.get("field") for item in conditions}
    if "age" in fields:
        return False

    description = policy_node.get("eligibility")
    return isinstance(description, str) and _has_applicant_age_mention(
        description, has_child_condition="children" in fields,
    )


def _evaluate_trees(
    trees: object, profile: dict, *, missing: bool, scoped_unknown: set[str] | None, affected: set[str],
) -> tuple[list[dict], list[dict], set[str], list[bool], dict | None]:
    """조건 트리를 순회해 조건 결과·루트 종합 결과·구조 문제·필수 AND 실패·제외 추적을 돌려준다."""
    conditions: list[dict] = []
    root_results: list[dict] = []
    walk_issues: set[str] = set()
    certain_failures = [False]
    # One optional trace for the only supported unambiguous root.
    exclusion_trace = {} if isinstance(trees, list) and len(trees) == 1 else None

    if (
        missing
        or not isinstance(trees, list)
        or not trees
    ):
        walk_issues.add("missing_tree")
        conditions = [
            _result(
                "eligibility",
                CHECK,
                "확인 가능한 자격 조건 구조가 없어 "
                "공식 공고 확인이 필요합니다.",
            )
        ]

    else:
        for tree in trees:
            _, details = _walk(
                tree, profile, issues=walk_issues,
                required_and_path=scoped_unknown is not None and len(trees) == 1,
                affected=affected, certain_failures=certain_failures,
                exclusion_trace=exclusion_trace,
            )
            # _walk는 마지막에 루트 그룹의 종합 결과를 추가한다.
            # 참조를 그대로 저장하면 중첩 그룹을 다시 순회할 필요가 없다.
            root_results.append(details[-1])
            conditions.extend(details)

        if len(root_results) > 1:
            walk_issues.add("multiple_roots")
            conditions.append(
                _result(
                    "eligibility",
                    CHECK,
                    "여러 루트 조건 그룹의 결합 논리가 "
                    "확인되지 않았습니다.",
                )
            )
    return conditions, root_results, walk_issues, certain_failures, exclusion_trace


def _add_quality_placeholders(conditions: list[dict], affected: set[str]) -> None:
    """품질 경고 필드(age·region·income)에 조건 행이 없으면 확인 필요 행을 추가한다."""
    for field in sorted(affected - {ALL_ELIGIBILITY_FIELDS}):
        if (
            field in PROFILE_INPUT_FIELDS
            and not any(
                item["field"] == field
                for item in conditions
            )
        ):
            conditions.append(
                _result(
                    field,
                    CHECK,
                    "데이터 품질 경고로 해당 자격 요건의 "
                    "확인이 필요합니다.",
                    reason_code=REASON_CODE_QUALITY_REQUIREMENT,
                )
            )


# 품질 경고가 걸리면 종합(eligibility) 행도 함께 보류하는 프로필 입력 밖 항목(housing·employment·exclusion·marriage·children).
_GROUP_ONLY_FIELDS = SCOPED_ELIGIBILITY_FIELDS - PROFILE_INPUT_FIELDS


def _hold_quality_affected(conditions: list[dict], affected: set[str], safe_failed_root: dict | None) -> None:
    """품질 경고가 걸린 조건과 종합 판정을 needs_check로 보류한다. 확정된 단일 루트 실패는 유지한다."""
    quality_held: set[int] = set()
    if affected:
        for item in conditions:
            if item is safe_failed_root and item["status"] == NO:
                continue
            if (
                ALL_ELIGIBILITY_FIELDS in affected
                or item["field"] in affected
                or (
                    item["field"] == "eligibility"
                    and any(
                        value in affected
                        for value in _GROUP_ONLY_FIELDS
                    )
                )
            ):
                item["status"] = CHECK
                item["reason"] += (
                    " 데이터 품질 경고로 "
                    "자동 판정을 보류합니다."
                )
                # 코드가 없거나 미입력(문장이 더는 미입력 문구 하나가 아님)이면 품질 보류로 바꾼다.
                if item.get("reason_code") in (None, REASON_CODE_MISSING_AGE):
                    item["reason_code"] = REASON_CODE_QUALITY_HOLD
                quality_held.add(id(item))

    if affected and ALL_ELIGIBILITY_FIELDS not in affected:
        for item in conditions:
            if item["field"] == "eligibility":
                if item is safe_failed_root and item["status"] == NO:
                    continue
                item["status"] = CHECK

                if id(item) not in quality_held:
                    item["reason"] += (
                        " 일부 조건이 검증되지 않아 "
                        "종합 판정을 보류합니다."
                    )


def _hold_roots_for_source_checks(root_results: list[dict], has_review_items: bool, missing_age_notice: bool) -> None:
    """원문 확인 항목이 남으면 루트 종합 결과만 보류한다.

    하위 그룹/개별 조건과 명확한 ineligible 결과는 유지한다.
    """
    if has_review_items or missing_age_notice:
        for item in root_results:
            if item["status"] == OK:
                item["status"] = CHECK
                if has_review_items:
                    item["reason"] += (
                        " 소득·가구 원문 확인이 남아 "
                        "종합 판정을 보류합니다."
                    )
                if missing_age_notice:
                    item["reason"] += (
                        " 나이 기준이 데이터에 정리되지 않아 "
                        "종합 판정을 보류합니다."
                    )


def check_eligibility(
    profile: dict,
    policy: dict,
) -> dict:
    """정규화된 프로필과 Hybrid 검색 정책 한 건을 비교한다."""

    if (
        not isinstance(profile, dict)
        or not isinstance(policy, dict)
    ):
        raise TypeError(
            "profile과 policy는 dict여야 합니다."
        )

    policy_id = policy.get("policy_id")

    if (
        not isinstance(policy_id, str)
        or not policy_id.strip()
    ):
        raise ValueError(
            "policy.policy_id는 비어 있지 않은 문자열이어야 합니다."
        )

    graph = (
        policy.get("graph")
        if isinstance(policy.get("graph"), dict)
        else {}
    )

    eligibility = (
        graph.get("eligibility")
        if isinstance(graph.get("eligibility"), dict)
        else {}
    )

    quality = (
        policy.get("data_quality")
        if isinstance(policy.get("data_quality"), dict)
        else {}
    )

    policy_node = (
        graph.get("policy")
        if isinstance(graph.get("policy"), dict)
        else {}
    )

    trees = eligibility.get("condition_tree")

    missing = (
        policy.get("graph_status") == "MISSING_IN_GRAPH"
        or not graph
    )

    scoped_unknown = (
        scoped_income_quality_attributes(eligibility, quality)
        if not missing else None
    )
    affected = _affected_fields(
        quality, eligibility, missing, scoped_unknown=scoped_unknown,
    )
    conditions, root_results, walk_issues, certain_failures, exclusion_trace = _evaluate_trees(
        trees, profile, missing=missing, scoped_unknown=scoped_unknown, affected=affected,
    )
    _add_quality_placeholders(conditions, affected)

    # Preserve the *single root object* only when both the shared safety
    # gate and the already-evaluated mandatory AND condition prove failure.
    safe_failed_root = root_results[0] if (
        len(root_results) == 1
        and can_preserve_scoped_failed_root(
            eligibility, scoped_unknown, affected,
            root_status=root_results[0]["status"],
            has_certain_required_failure=certain_failures[0],
            hold_all=missing or ALL_ELIGIBILITY_FIELDS in affected,
            walk_issues=walk_issues,
        )
    ) else None

    _hold_quality_affected(conditions, affected, safe_failed_root)

    review_items = _source_review_conditions(
        policy_node,
        profile,
    )
    if review_items:
        conditions.extend(review_items)

    # #42: 이미 수집한 조건 결과를 이용하므로 트리를 다시 순회하지 않는다.
    missing_age_notice = _should_add_missing_age_notice(
        policy_node, affected, conditions, walk_issues,
    )
    if missing_age_notice:
        conditions.append(
            _result(
                "age",
                CHECK,
                "이 정책의 나이 기준이 데이터에 정리되지 않아 "
                "공식 원문에서 확인이 필요합니다.",
            )
        )

    _hold_roots_for_source_checks(root_results, bool(review_items), missing_age_notice)

    # #78: 종합 판정이 명확히 ineligible인 단일 조건 트리에서만
    # 표시용 제외 사유를 수집한다.
    # 계산용 conditions[].status는 변경하지 않는다.
    exclusion_reasons = None

    if (
        isinstance(trees, list)
        and len(trees) == 1
        and len(root_results) == 1
        and root_results[0]["status"] == NO
        and exclusion_trace is not None
    ):
        matches = _collect_exclusion_reasons(
            exclusion_trace, affected
        )
        exclusion_reasons = matches or None

    return {
        "policy_id": policy_id,
        "conditions": conditions,
        "reception_status": _reception_status(policy),
        "exclusion_reasons": exclusion_reasons,
    }


# 화면용 요약에서 같은 확인 사항의 사유를 한 줄로 합칠 때 쓰는 구분자. Pipeline 검사(_display_check)도 같은 값을 쓴다.
DISPLAY_REASON_JOINER = " / "


def summarize_conditions_for_display(conditions: list[dict]) -> list[dict]:
    """화면에 중복되는 소득·가구 안내를 합친다.

    원본 conditions를 변경하지 않고, 상태가 다른 항목 및 논리 그룹 결과는 유지한다.
    소득: field/label/reason이 같은 needs_check만 한 번 표시한다.
    가구: 원문 검토 안내와 기존 그래프 조건이 함께 있을 때 한 줄로 합치되,
          서로 다른 확인 사유도 생략하지 않는다.
    이 함수는 정책 한 건의 conditions에 대해서만 사용해야 한다.
    """
    if not isinstance(conditions, list):
        raise TypeError("conditions는 리스트여야 합니다.")
    if any(not isinstance(item, dict) for item in conditions):
        raise TypeError("각 condition은 dict여야 합니다.")

    def is_household_review(item: dict) -> bool:
        return (
            item.get("field") == "housing"
            and item.get("status") == CHECK
            and item.get("label") == _SOURCE_REVIEW_LABELS["household"]
        )

    # 가구 원문 검토 결과가 있을 때만, 같은 상태의 그래프 조건과 묶는다.
    # 중복 제거로 '무주택' 등의 개별 확인 사항을 잃지 않도록 reason을 합친다.
    housing_items = [
        item for item in conditions
        if item.get("field") == "housing" and item.get("status") == CHECK
    ]
    merge_housing = len(housing_items) > 1 and any(
        is_household_review(item) for item in housing_items
    )
    housing_summary: dict | None = None
    if merge_housing:
        # 그래프에서 나온 기존 조건을 우선 사용하고, 그 뒤에 원문 검토 안내를 결합한다.
        graph_items = [item for item in housing_items if not is_household_review(item)]
        review_items = [item for item in housing_items if is_household_review(item)]
        housing_summary = (graph_items or review_items)[0].copy()
        reasons = list(dict.fromkeys(
            str(item.get("reason") or "").strip()
            for item in [*graph_items, *review_items]
            if str(item.get("reason") or "").strip()
        ))
        housing_summary["reason"] = DISPLAY_REASON_JOINER.join(reasons)
        # 사유 코드는 합친 원본 행들의 코드가 모두 같을 때만 유지한다(Pipeline _is_display_row와 같은 규칙).
        codes = {item.get("reason_code") for item in [*graph_items, *review_items]}
        if len(codes) > 1:
            housing_summary["reason_code"] = None

    displayed: list[dict] = []
    income_notices: set[tuple[str, str, str]] = set()
    housing_emitted = False

    for item in conditions:
        if item.get("field") == "income" and item.get("status") == CHECK:
            key = (
                str(item.get("field")),
                str(item.get("label")),
                str(item.get("reason")),
            )
            if key in income_notices:
                continue
            income_notices.add(key)

        if merge_housing and item.get("field") == "housing" and item.get("status") == CHECK:
            if not housing_emitted:
                displayed.append(housing_summary)
                housing_emitted = True
            continue

        displayed.append(item.copy())

    return displayed
