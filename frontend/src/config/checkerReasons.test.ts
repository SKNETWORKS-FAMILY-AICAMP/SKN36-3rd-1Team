import { expect, it } from 'vitest';
import checkerSource from '../../../backend/eligibility/checker.py?raw';
import { CHECKER_REASON } from './checkerReasons';

// 화면이 비교하는 Checker 사유 문장이 백엔드 문구와 어긋나면(백엔드만 고친 경우) 여기서 실패한다.
it('Checker 사유 상수는 backend/eligibility/checker.py의 문구와 같다', () => {
  // 파이썬의 이어 붙인 문자열 리터럴("가 " "나")을 하나로 합친다
  const joined = checkerSource.replace(/"\s*\r?\n\s*"/g, '');
  for (const [name, text] of Object.entries(CHECKER_REASON)) {
    expect(joined.includes(text), `${name}: ${text}`).toBe(true);
  }
});
