import type { ConditionResult } from '../api/types';

/**
 * Checker 사유 중 화면이 알아보고 다르게 보여 주는 것(사유 종류 코드와 문장).
 *
 * 판단 순서(ask_contract v1.18 §8.3 `conditions[].reason_code`):
 * 1. 응답 행에 reason_code가 있으면 그 코드로 판단한다. 백엔드 문구가 바뀌어도 깨지지 않는다.
 * 2. reason_code가 null·생략이면(v1.17 이전 서버, 예시 응답, 코드가 없는 사유) 아래 문장과 비교한다(fallback).
 *    새 서버는 이 다섯 사유에 항상 코드를 붙이므로 null인 행이 이 문장을 담는 일은 없다.
 *
 * 코드 값은 backend/eligibility/checker.py `REASON_CODE_*`(한 곳)와, 문장은 같은 파일의 문구와 글자 하나까지 같아야 한다.
 * 대조 테스트: tests/unit/test_shared_constants.py(코드·문장), config/checkerReasons.test.ts(문장).
 * 한 행에는 코드 하나만 붙는다. 품질 보류 문구가 덧붙은 미입력 행은 quality_hold이고,
 * UNKNOWN·구조 오류·자격 요건 확인 행은 보류 문구가 덧붙어도 원래 코드를 유지한다(Checker 규칙).
 */
export const CHECKER_REASON_CODE = {
  /** checker.py `_age_condition`: 나이가 입력되지 않아 보류 */
  missingAge: 'missing_age',
  /** checker.py `UNKNOWN_GROUP_REASON`: 조건 결합 방식(UNKNOWN 그룹) 미확인 */
  unknownGroup: 'unknown_group',
  /** checker.py `_walk`: 조건 그룹 구조 오류 */
  invalidGroup: 'invalid_group',
  /** checker.py `_add_quality_placeholders`: 품질 경고로 자격 요건 확인 필요 */
  qualityRequirement: 'quality_requirement',
  /** checker.py `_hold_quality_affected`: 품질 경고로 판정 보류(기존 사유 뒤에 덧붙는다) */
  qualityHold: 'quality_hold',
} as const;

export type CheckerReasonKind = keyof typeof CHECKER_REASON_CODE;

/** reason_code가 없는 응답에서 비교할 문장. 키는 CHECKER_REASON_CODE와 1:1이다. */
export const CHECKER_REASON: Record<CheckerReasonKind, string> = {
  missingAge: '사용자의 만 나이가 입력되지 않았습니다.',
  unknownGroup: '조건을 묶는 방식이 확인되지 않아 자동 판정할 수 없습니다.',
  invalidGroup: '조건 그룹의 내부 구조가 올바르지 않습니다.',
  qualityRequirement: '데이터 품질 경고로 해당 자격 요건의 확인이 필요합니다.',
  qualityHold: '데이터 품질 경고로 자동 판정을 보류합니다.',
};

/** 화면에서 지우고 '공식 공고에서 확인' 안내로 바꾸는 보류 사유(사용자가 할 수 있는 일이 없는 내부 사정) */
const HOLD_KINDS: readonly CheckerReasonKind[] = ['unknownGroup', 'invalidGroup', 'qualityRequirement', 'qualityHold'];

/** 보류 사유 문장. 코드가 있어도 사유 본문에서 이 문장을 지울 때 쓴다. */
export const CHECKER_HOLD_REASONS: readonly string[] = HOLD_KINDS.map((kind) => CHECKER_REASON[kind]);

type ReasonRow = Pick<ConditionResult, 'reason' | 'reason_code'>;

/** 코드가 있으면 코드로, 없으면 사유가 미입력 문장 하나뿐인지로 판단한다. */
export function isMissingAgeReason(row: ReasonRow): boolean {
  return row.reason_code != null
    ? row.reason_code === CHECKER_REASON_CODE.missingAge
    : row.reason === CHECKER_REASON.missingAge;
}

/** UNKNOWN 그룹 행인지. 코드가 없으면 사유 앞부분으로 판단한다(뒤에 보류 문구가 덧붙을 수 있다). */
export function isUnknownGroupReason(row: ReasonRow): boolean {
  return row.reason_code != null
    ? row.reason_code === CHECKER_REASON_CODE.unknownGroup
    : row.reason.startsWith(CHECKER_REASON.unknownGroup);
}

/** 내부 보류 사유가 담긴 행인지. 코드가 없으면 보류 문장이 들어 있는지로 판단한다. */
export function hasHoldReason(row: ReasonRow): boolean {
  return row.reason_code != null
    ? HOLD_KINDS.some((kind) => CHECKER_REASON_CODE[kind] === row.reason_code)
    : CHECKER_HOLD_REASONS.some((hold) => row.reason.includes(hold));
}
