/**
 * Checker가 conditions[].reason에 넣는 문장 중 화면이 알아보고 다르게 보여 주는 것.
 *
 * 왜 문장으로 비교하나: 응답의 ConditionResult(field·label·status·reason)에는 사유 종류를 알려 주는
 * 구조화된 코드가 없다(docs/api/ask_contract.md). 새 필드를 더하려면 API 계약과 백엔드를 함께 바꿔야 해서
 * 이 PR 범위 밖이라, 비교할 문장을 이 한 곳에 모아 둔다. 계약에 사유 코드가 생기면 그 값으로 바꾼다.
 *
 * 아래 문장은 backend/eligibility/checker.py의 문구와 글자 하나까지 같아야 한다. 백엔드 문구를 바꾸면 여기도 같이 고친다.
 */
export const CHECKER_REASON = {
  /** checker.py `_age_condition`: 나이가 입력되지 않아 보류 */
  missingAge: '사용자의 만 나이가 입력되지 않았습니다.',
  /** checker.py `UNKNOWN_GROUP_REASON`: 조건 결합 방식(UNKNOWN 그룹) 미확인 */
  unknownGroup: '조건을 묶는 방식이 확인되지 않아 자동 판정할 수 없습니다.',
  /** checker.py `_walk`: 조건 그룹 구조 오류 */
  invalidGroup: '조건 그룹의 내부 구조가 올바르지 않습니다.',
  /** checker.py `_add_quality_placeholders`: 품질 경고로 자격 요건 확인 필요 */
  qualityRequirement: '데이터 품질 경고로 해당 자격 요건의 확인이 필요합니다.',
  /** checker.py `_hold_quality_affected`: 품질 경고로 판정 보류(기존 사유 뒤에 덧붙는다) */
  qualityHold: '데이터 품질 경고로 자동 판정을 보류합니다.',
} as const;

/** 화면에서 지우고 '공식 공고에서 확인' 안내로 바꾸는 보류 사유(사용자가 할 수 있는 일이 없는 내부 사정) */
export const CHECKER_HOLD_REASONS: readonly string[] = [
  CHECKER_REASON.unknownGroup,
  CHECKER_REASON.invalidGroup,
  CHECKER_REASON.qualityRequirement,
  CHECKER_REASON.qualityHold,
];
