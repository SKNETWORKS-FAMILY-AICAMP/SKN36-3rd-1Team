import { describe, expect, it } from 'vitest';
import { isPolicyId, lifeHref, mapHref, parseRoute, POLICY_ID_MAX_LENGTH, policyDetailHref } from './route';

describe('화면 주소', () => {
  it('#/map과 정책 ID를 읽는다', () => {
    expect(parseRoute('')).toEqual({ page: 'ask' });
    expect(parseRoute('#/')).toEqual({ page: 'ask' });
    expect(parseRoute('#/map')).toEqual({ page: 'map', policyId: null });
    expect(parseRoute(mapHref('POL_GOV_011'))).toEqual({ page: 'map', policyId: 'POL_GOV_011' });
  });

  it('#/life와 생애단계 이름을 읽고, 목록에 없는 이름은 받지 않는다', () => {
    expect(parseRoute('#/life')).toEqual({ page: 'life', stage: null });
    expect(parseRoute(lifeHref('청년'))).toEqual({ page: 'life', stage: '청년' });
    expect(parseRoute('#/life?stage=외계인')).toEqual({ page: 'life', stage: null });
  });

  it('정책 ID 형식이 아니면 받지 않는다 (주소는 외부 입력)', () => {
    expect(parseRoute('#/map?policy=<script>')).toEqual({ page: 'map', policyId: null });
    expect(parseRoute('#/map?policy=' + 'A'.repeat(65))).toEqual({ page: 'map', policyId: null });
  });

  it('관계 지도 주소와 상세 링크가 같은 서버 정책 ID 규칙(^POL_[A-Z0-9_]+$, 최대 128자)을 쓴다', () => {
    const longest = 'POL_' + 'A'.repeat(POLICY_ID_MAX_LENGTH - 4);
    // 예전 지도 규칙(64자)에서 거부되던 긴 ID도 서버 규칙 안이면 받는다
    for (const ok of ['POL_GOV_011', 'POL_STG_ICN_001', 'POL_' + 'A'.repeat(70), longest]) {
      expect(isPolicyId(ok), ok).toBe(true);
      expect(parseRoute(mapHref(ok))).toEqual({ page: 'map', policyId: ok });
      expect(policyDetailHref(ok, 'http://127.0.0.1:8001/policies/')).not.toBeNull();
    }
    // 예전 지도 규칙에서 받던 소문자·하이픈·접두사 없는 ID와 129자 ID는 둘 다 거부한다
    for (const bad of ['pol_gov_011', 'POL-GOV-011', 'GOV_011', 'POL_', longest + 'A']) {
      expect(isPolicyId(bad), bad).toBe(false);
      expect(parseRoute(mapHref(bad))).toEqual({ page: 'map', policyId: null });
      expect(policyDetailHref(bad, 'http://127.0.0.1:8001/policies/')).toBeNull();
    }
  });
});
