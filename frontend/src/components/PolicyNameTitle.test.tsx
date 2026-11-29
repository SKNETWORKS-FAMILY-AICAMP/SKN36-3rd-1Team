/**
 * 긴 정책 이름이 한 줄 말줄임으로 잘릴 때 전체 이름을 볼 수 있는지 확인한다.
 * - 생애주기: 접힌 줄은 title에 전체 이름, 펼친 줄은 줄바꿈(CSS)으로 전체 이름을 보여 주므로 title을 두지 않는다.
 * - 관계 지도 '비슷한 정책': 링크 title에 겹친 항목만이 아니라 전체 이름도 넣는다.
 * 정책 값은 모두 sample_only 가상 데이터다.
 */
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import type { GraphNode } from '../graph/graphModel';
import { PolicyRow } from './LifeTimeline';
import { SimilarPolicies } from './PolicyMap';

const LONG_NAME = '가상 정책 아주 긴 이름의 청년 주거 안정 월세 지원 및 보증금 이자 지원 사업 (sample_only)';
const policy: GraphNode = { id: 'POL_SAMPLE_001', kind: 'policy', label: LONG_NAME, data: { region: '서울특별시' } };

const row = (open: boolean) => renderToStaticMarkup(createElement(PolicyRow, {
  item: { policy, ages: [] }, fromChat: false, open, onToggle: () => {}, onAsk: () => {},
}));

describe('생애주기 정책 이름', () => {
  it('접힌 줄은 title로 전체 이름(지역 포함)을 알려 준다', () => {
    expect(row(false)).toContain(`class="life-name" title="${LONG_NAME} · 서울특별시"`);
  });

  it('펼친 줄은 전체 이름을 그대로 보여 주고 title을 두지 않는다', () => {
    const html = row(true);
    expect(html).toContain('<li class="open">');
    expect(html).toContain(`<b>${LONG_NAME}</b>`);
    expect(html).not.toMatch(/class="life-name" title=/);
  });
});

describe('관계 지도 비슷한 정책 이름', () => {
  it('링크 title에 전체 이름과 겹친 항목을 함께 넣는다', () => {
    const shared: GraphNode[] = [{ id: 'REG_SEOUL', kind: 'region', label: '서울특별시', data: {} }];
    const html = renderToStaticMarkup(createElement(SimilarPolicies, { similar: [{ policy, shared }] }));
    const link = html.match(/<a [^>]*>/)![0];
    expect(link).toContain(`title="${LONG_NAME} (겹친 연결: `);
  });
});
