/**
 * 조건 불일치(ineligible) 정책 카드의 '신청하기'는 주 버튼(btn-p)이 아니라 보조 버튼(btn-o)으로 보여 준다.
 * 정책 값은 모두 sample_only 가상 데이터다.
 */
import { renderToStaticMarkup } from 'react-dom/server';
import { expect, it } from 'vitest';
import type { AskResponse, ConditionResult } from '../api/types';
import { kstDay } from '../lib/applicationSchedule';
import { PolicyCard } from './TurnView';

type Policy = AskResponse['policy_checks'][number];

const openPolicy = (patch: Partial<Policy>): Policy => ({
  policy_id: 'POL_SAMPLE_APPLY', policy_name: '가상 정책 (sample_only)', agency: '가상 기관', reception_status: 'open',
  application_schedule: { evaluated_on: kstDay(), start_date: null, end_date: null, is_ongoing: true, days_to_start: null, days_to_end: null },
  source_url: 'https://example.org/notice', official_apply_url: 'https://example.org/apply', conditions: [], ...patch,
});
const applyClass = (p: Policy, sample = false) => {
  const html = renderToStaticMarkup(<PolicyCard p={p} group="g" period="" stages={[]} sample={sample} onDemoApply={() => {}} />);
  return sample
    ? html.match(/<button type="button" class="([^"]+)">신청하기<\/button>/)?.[1]
    : html.match(/<a class="([^"]+)" href="https:\/\/example\.org\/apply"/)?.[1];
};
// AND 그룹만 있어 Checker 판정을 그대로 보여 주는 조건
const andConditions = (status: ConditionResult['status']): ConditionResult[] => [
  { field: 'age', label: '나이', status, reason: '가상 나이 비교' },
  { field: 'eligibility', label: '자격 요건', status, reason: '모든 조건을 충족해야 합니다(종합 결과).' },
];

it.each([
  ['eligible', 'btn btn-p'],
  ['needs_check', 'btn btn-p'],
  ['ineligible', 'btn btn-o'],
] as const)('조건 판정이 %s이면 신청하기 버튼은 %s', (status, expected) => {
  expect(applyClass(openPolicy({ conditions: andConditions(status) }))).toBe(expected);
});

it('예시 응답의 시연용 신청하기도 불일치면 보조 버튼이다', () => {
  expect(applyClass(openPolicy({ conditions: andConditions('ineligible') }), true)).toBe('btn btn-o');
  expect(applyClass(openPolicy({ conditions: andConditions('eligible') }), true)).toBe('btn btn-p');
});

it('제외 사유가 확정된 정책도 신청하기를 보조 버튼으로 보여 준다', () => {
  const p = openPolicy({ exclusion_reasons: [{ field: 'age', label: '나이', reason: '가상 제외 사유' }] });
  expect(applyClass(p)).toBe('btn btn-o');
});
