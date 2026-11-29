/**
 * 정책 카드의 새 탭 링크(원문·신청·서류·문의처·기준 원문)는 모두 rel="noopener noreferrer"를 쓴다 (CODING_STYLE §11 예시).
 * 정책 값은 sample_only 가상 데이터다.
 */
import { renderToStaticMarkup } from 'react-dom/server';
import { expect, it } from 'vitest';
import type { AskResponse } from '../api/types';
import { kstDay } from '../lib/applicationSchedule';
import { PolicyCard } from './TurnView';

it('새 탭으로 여는 링크는 모두 rel="noopener noreferrer"다', () => {
  const p: AskResponse['policy_checks'][number] = {
    policy_id: 'POL_SAMPLE_LINKS', policy_name: '가상 정책 (sample_only)', agency: '가상 기관', reception_status: 'open',
    application_schedule: { evaluated_on: kstDay(), start_date: null, end_date: null, is_ongoing: true, days_to_start: null, days_to_end: null },
    source_url: 'https://example.org/notice', official_apply_url: 'https://example.org/apply', conditions: [],
    required_documents: [{ text: '가상 서류', document_id: 'DOC_1', chunk_id: 'C_1', source_url: 'https://example.org/docs' }],
    contacts: [{ agency: '가상 문의처', phone: null, source_url: 'https://example.org/contact' }],
    requirement_excerpts: [{ label: '가상 기준', text: '가상 값', document_id: 'DOC_2', chunk_id: 'C_2', source_url: 'https://example.org/requirement' }],
  };
  const html = renderToStaticMarkup(<PolicyCard p={p} group="g" period="" stages={[]} sample={false} onDemoApply={() => {}} />);
  const blankLinks = html.match(/<a [^>]*target="_blank"[^>]*>/g) ?? [];
  expect(blankLinks.some((a) => a.includes('https://example.org/contact'))).toBe(true);
  expect(blankLinks.length).toBeGreaterThanOrEqual(5);
  for (const a of blankLinks) expect(a, a).toContain('rel="noopener noreferrer"');
});
