import { expect, it } from 'vitest';
import checkerSource from '../../../backend/eligibility/checker.py?raw';
import type { ConditionResult } from '../api/types';
import { CHECKER_REASON, CHECKER_REASON_CODE, hasHoldReason, isMissingAgeReason, isUnknownGroupReason } from './checkerReasons';

// 화면이 비교하는 Checker 사유 문장이 백엔드 문구와 어긋나면(백엔드만 고친 경우) 여기서 실패한다.
it('Checker 사유 상수는 backend/eligibility/checker.py의 문구와 같다', () => {
  // 파이썬의 이어 붙인 문자열 리터럴("가 " "나")을 하나로 합친다
  const joined = checkerSource.replace(/"\s*\r?\n\s*"/g, '');
  for (const [name, text] of Object.entries(CHECKER_REASON)) {
    expect(joined.includes(text), `${name}: ${text}`).toBe(true);
  }
});

it('사유 코드와 문장은 같은 종류끼리 1:1로 짝지어져 있다', () => {
  expect(Object.keys(CHECKER_REASON_CODE).sort()).toEqual(Object.keys(CHECKER_REASON).sort());
  expect(new Set(Object.values(CHECKER_REASON_CODE)).size).toBe(Object.keys(CHECKER_REASON_CODE).length);
});

const row = (reason: string, reason_code?: string | null): Pick<ConditionResult, 'reason' | 'reason_code'> => ({ reason, reason_code });

it('reason_code가 있으면 문장과 상관없이 코드로 판단한다', () => {
  // 백엔드 문구가 바뀐 경우를 흉내 낸다: 문장은 달라도 코드가 있으면 그대로 알아본다.
  expect(isMissingAgeReason(row('바뀐 미입력 문구', CHECKER_REASON_CODE.missingAge))).toBe(true);
  expect(isUnknownGroupReason(row('바뀐 결합 방식 문구', CHECKER_REASON_CODE.unknownGroup))).toBe(true);
  for (const code of ['unknown_group', 'invalid_group', 'quality_requirement', 'quality_hold']) {
    expect(hasHoldReason(row('바뀐 보류 문구', code)), code).toBe(true);
  }
  // 코드가 다른 종류면 문장이 같아도 그 종류로 보지 않는다(미입력 + 품질 보류 = quality_hold).
  expect(isMissingAgeReason(row(CHECKER_REASON.missingAge, CHECKER_REASON_CODE.qualityHold))).toBe(false);
  expect(isUnknownGroupReason(row(CHECKER_REASON.unknownGroup, CHECKER_REASON_CODE.qualityHold))).toBe(false);
  expect(hasHoldReason(row(CHECKER_REASON.qualityHold, CHECKER_REASON_CODE.missingAge))).toBe(false);
  // 모르는 코드는 어느 종류도 아니다.
  expect(hasHoldReason(row(CHECKER_REASON.qualityHold, 'future_code'))).toBe(false);
});

it('reason_code가 없으면(옛 서버·예시 응답) 지금처럼 문장으로 판단한다', () => {
  for (const code of [undefined, null]) {
    expect(isMissingAgeReason(row(CHECKER_REASON.missingAge, code))).toBe(true);
    expect(isMissingAgeReason(row(`${CHECKER_REASON.missingAge} ${CHECKER_REASON.qualityHold}`, code))).toBe(false);
    expect(isUnknownGroupReason(row(`${CHECKER_REASON.unknownGroup} ${CHECKER_REASON.qualityHold}`, code))).toBe(true);
    expect(hasHoldReason(row(`가상 비교 사유 ${CHECKER_REASON.qualityHold}`, code))).toBe(true);
    expect(hasHoldReason(row('바뀐 보류 문구', code))).toBe(false);
  }
});
