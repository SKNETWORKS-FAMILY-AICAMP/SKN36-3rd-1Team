// @vitest-environment jsdom
/**
 * 화면설계서(산출물 02) §5·§6에서 화면마다 달랐던 표시를 하나로 맞춘 것을 확인한다.
 * - 근거 없음: 숨겨진 분야 카드를 가리키지 않고, '공식 원문 기반 답변' 머리말을 달지 않는다
 * - 답변 오류 상자·생애주기·관계 지도 오류는 화면 읽기 프로그램이 바로 읽고(role=alert), 생애주기·관계 지도는 '다시 시도'로 복구한다
 * - 정책 원문 버튼 이름은 '공식 원문 보기 ↗' 하나
 * - 생애주기 '이 정책 물어보기'·관계 지도 '상담에서 물어보기'·최근 상담 일정 카드는 그 정책으로 검색을 좁힌다(정책 ID를 넘긴다)
 * - 빠진 정보 입력 폼은 답변의 '더 알려 주실 정보' 안에 붙는다
 * - 전체 정책 목록 빈 결과: 접수 상태가 이미 '전체'면 "전체에서 볼 수 있어요"를 붙이지 않는다
 * 모든 정책 값은 sample_only 가상 데이터다.
 */
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { AskResponse, PolicyListResponse } from '../api/types';
import { buildGraphIndex } from '../graph/graphModel';

const load = vi.hoisted(() => vi.fn());
vi.mock('../api/policyCatalog', () => ({ POLICY_API_URL: 'http://127.0.0.1:1/api/policies', loadPolicyCatalog: load }));
const loadGraph = vi.hoisted(() => vi.fn());
vi.mock('../graph/loadGraph', () => ({ loadGraphDataset: loadGraph }));

import { PolicyExplorer } from './PolicyExplorer';
import { SavedPoliciesProvider } from './SavedPolicies';
import { TurnView } from './TurnView';
import LifeTimeline, { PolicyRow } from './LifeTimeline';
import PolicyMap from './PolicyMap';
import { PolicyCard } from './TurnView';
import { Hero } from './Hero';
import { PolicyScheduleList } from './PolicyScheduleList';
import { CATEGORIES } from '../config/categories';
import { applicationPeriodText, kstDay } from '../lib/applicationSchedule';
import { REGION_FULL_NAME, REGIONS } from '../lib/parseProfile';

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const noop = () => {};
const response = (status: AskResponse['status'], policy = false): AskResponse => ({
  status, answer: status === 'no_evidence' ? '' : '가상 본문(sample_only)', citations: [], follow_up_questions: [], checked_at: null, is_sample: false,
  policy_checks: policy ? [{
    policy_id: 'POL_TEST_001', policy_name: '가상 정책(sample_only)', agency: '가상 기관', reception_status: 'unknown',
    conditions: [], source_url: 'https://example.org/notice', official_apply_url: null,
  }] : [],
});
const turnHtml = (turn: Parameters<typeof TurnView>[0]['turn']) => renderToStaticMarkup(
  <TurnView turn={turn} onFollowUp={noop} onRetry={noop} onDemoApply={noop} sampleMode={false} />);

describe('상담 결과', () => {
  it('근거 없음은 숨겨진 분야 카드를 가리키지 않고 공식 원문 기반 머리말을 달지 않는다', () => {
    const html = turnHtml({ id: 1, kind: 'qa', question: '가상 질문', tags: [], state: 'done', response: response('no_evidence') });
    expect(html).toContain('공식 문서에서 근거를 찾지 못했어요');
    expect(html).toContain('아래 전체 정책 목록에서 찾아 주세요');
    expect(html).not.toContain('분야 카드');
    expect(html).not.toContain('공식 원문 기반 답변');
  });
  it('근거가 있는 답변은 머리말을 그대로 단다', () => {
    const html = turnHtml({ id: 1, kind: 'qa', question: '가상 질문', tags: [], state: 'done', response: response('answered') });
    expect(html).toContain('공식 원문 기반 답변');
  });
  it('답변을 불러오지 못한 상자는 role=alert이고 다시 시도가 있다', () => {
    const html = turnHtml({ id: 1, kind: 'qa', question: '가상 질문', tags: [], state: 'error', error: '가상 오류' });
    expect(html).toMatch(/<div class="notice bad" role="alert">.*답변을 불러오지 못했어요/);
    expect(html).toContain('다시 시도');
  });
  it('보류·정보 안내 상자에는 role=alert를 달지 않는다', () => {
    const html = turnHtml({ id: 1, kind: 'qa', question: '가상 질문', tags: [], state: 'done', response: response('info') });
    expect(html).not.toContain('role="alert"');
  });
  it('정책 카드의 원문 버튼 이름은 공식 원문 보기 ↗', () => {
    const html = turnHtml({ id: 1, kind: 'qa', question: '가상 질문', tags: [], state: 'done', response: response('answered', true) });
    expect(html).toContain('>공식 원문 보기 ↗</a>');
    expect(html).not.toMatch(/>원문 보기 ↗/);
  });
});

let host: HTMLDivElement, root: Root;
beforeEach(() => {
  Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
  load.mockReset(); loadGraph.mockReset(); localStorage.clear();
  host = document.createElement('div');
  document.body.append(host);
  root = createRoot(host);
});
afterEach(() => {
  act(() => root.unmount());
  host.remove();
});

const graphData = () => ({
  index: buildGraphIndex({
    ...Object.fromEntries(['organization', 'region', 'target_group', 'lifestage', 'category', 'document', 'condition_group', 'eligibility_condition']
      .map((kind) => [`nodes_${kind}.jsonl`, ''])),
    'relationships.jsonl': '',
    'nodes_policy.jsonl': JSON.stringify({ policy_id: 'POL_TEST_001', policy_name: '가상 정책(sample_only)', source_url: 'https://example.org/notice' }),
  }),
  version: 'sample_only', status: null, expected: null,
});

describe('생애주기·관계 지도 불러오기 실패', () => {
  it('생애주기: 오류는 role=alert, 다시 시도하면 다시 불러온다', async () => {
    loadGraph.mockRejectedValueOnce(new Error('가상 실패')).mockResolvedValueOnce(graphData());
    await act(async () => { root.render(<LifeTimeline stageName={null} myAge={null} recent={null} onAsk={noop} />); });
    const alert = host.querySelector('[role="alert"]');
    expect(alert?.textContent).toContain('생애주기를 열지 못했어요');
    const retry = [...host.querySelectorAll('button')].find((b) => b.textContent === '다시 시도')!;
    await act(async () => { retry.click(); });
    expect(loadGraph).toHaveBeenCalledTimes(2);
    expect(host.textContent).not.toContain('생애주기를 열지 못했어요');
  });
  it('관계 지도: 오류는 role=alert, 다시 시도하면 다시 불러온다', async () => {
    loadGraph.mockRejectedValueOnce(new Error('가상 실패')).mockResolvedValueOnce(graphData());
    await act(async () => { root.render(<PolicyMap policyId={null} recent={null} reduceMotion onAsk={noop} />); });
    expect(host.querySelector('[role="alert"]')?.textContent).toContain('관계 지도를 열지 못했어요');
    const retry = [...host.querySelectorAll('button')].find((b) => b.textContent === '다시 시도')!;
    await act(async () => { retry.click(); });
    expect(loadGraph).toHaveBeenCalledTimes(2);
    expect(host.textContent).not.toContain('관계 지도를 열지 못했어요');
  });
});

describe('생애주기 정책 행', () => {
  it('이 정책 물어보기는 정책 ID를 넘기고, 원문 버튼 이름은 공식 원문 보기 ↗', async () => {
    const onAsk = vi.fn();
    const policy = graphData().index.nodes.get('POL_TEST_001')!;
    await act(async () => {
      root.render(<ul><PolicyRow item={{ policy, ages: [] } as never} fromChat={false} open onToggle={noop} onAsk={onAsk} /></ul>);
    });
    [...host.querySelectorAll('button')].find((b) => b.textContent === '이 정책 물어보기')!.click();
    expect(onAsk).toHaveBeenCalledWith(expect.stringContaining('가상 정책(sample_only)'), 'POL_TEST_001');
    expect([...host.querySelectorAll('a')].map((a) => a.textContent)).toContain('공식 원문 보기 ↗');
  });
});

describe('전체 정책 목록 빈 결과', () => {
  const page = (): PolicyListResponse => ({
    items: [{ policy_id: 'POL_TEST_001', policy_name: '가상 정책(sample_only)', agency: '가상 기관', reception_status: 'unknown',
      application_schedule: null, source_url: 'https://example.org/notice', official_apply_url: null, regions: ['전국'], categories: ['가상 분야'] }],
    total: 1, offset: 0, limit: 500, dataset_version: 'sample_only', manifest_sha256: 'a'.repeat(64), evaluated_on: '2026-11-25',
    source_kind: 'release_files', regions: ['전국'], categories: ['가상 분야'],
  } as unknown as PolicyListResponse);
  async function searchNothing() {
    load.mockResolvedValue(page());
    await act(async () => {
      root.render(<SavedPoliciesProvider><PolicyExplorer savedView={false} onSavedView={noop} response={null} onAsk={noop} onDemoApply={noop} /></SavedPoliciesProvider>);
    });
    const input = host.querySelector<HTMLInputElement>('input[type="search"]')!;
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!;
    await act(async () => { setter.call(input, '없는정책이름'); input.dispatchEvent(new Event('input', { bubbles: true })); });
    await act(async () => { input.form!.requestSubmit(); });
  }
  it('접수 상태가 전체면 "전체에서 볼 수 있어요"를 붙이지 않는다', async () => {
    await searchNothing();
    const empty = host.querySelector('.schedule-empty')!;
    expect(empty.textContent).toContain('선택한 조건에 해당하는 정책이 없어요.');
    expect(empty.textContent).not.toContain('전체에서 볼 수 있어요');
    expect(empty.textContent).toContain('필터 초기화');
  });
  it('접수 상태를 골랐으면 접수 상태 전체에서 볼 수 있다고 안내한다', async () => {
    await searchNothing();
    const chip = [...host.querySelectorAll('button')].find((b) => b.textContent === '접수 중')!;
    await act(async () => { chip.click(); });
    expect(host.querySelector('.schedule-empty')!.textContent).toContain('일정 미확인 정책은 접수 상태 전체에서 볼 수 있어요.');
  });
});

describe('§6 기준 표기 나머지 항목', () => {
  it('생애주기·관계 지도의 신청 기간 값 없음·상시는 카드와 같은 문구로 바꾸고 나머지 원문은 그대로 둔다', () => {
    expect(applicationPeriodText('미확인')).toBe('공식 원문에서 확인해 주세요.');
    expect(applicationPeriodText('  ')).toBe('공식 원문에서 확인해 주세요.');
    expect(applicationPeriodText('상시신청')).toBe('상시 접수');
    expect(applicationPeriodText('상시')).toBe('상시 접수');
    expect(applicationPeriodText('매년 1월, 6월경')).toBe('매년 1월, 6월경');
  });
  it('목록 카드는 진한 버튼이 하나(내 조건으로 확인하기)이고, 신청하기는 테두리 버튼', () => {
    // 신청 일정은 기준일이 오늘(한국 시간)과 같을 때만 신청 링크를 그리므로, 날짜를 고정하지 않고 오늘로 둔다
    const p = { policy_id: 'POL_TEST_001', policy_name: '가상 정책(sample_only)', agency: '가상 기관', reception_status: 'open' as const,
      application_schedule: { evaluated_on: kstDay(), start_date: null, end_date: null, is_ongoing: true, days_to_start: null, days_to_end: null },
      source_url: 'https://example.org/notice', official_apply_url: 'https://apply.example.org', conditions: [] };
    const card = (askAsPrimary: boolean) => renderToStaticMarkup(<SavedPoliciesProvider><PolicyCard p={p as never} group="g" period="상시 접수" stages={[]} sample={false}
      onDemoApply={noop} onAskPolicy={noop} askAsPrimary={askAsPrimary} /></SavedPoliciesProvider>);
    expect(card(true)).toContain('<a class="btn btn-o" href="https://apply.example.org/"');
    expect(card(true).match(/btn btn-p/g)).toHaveLength(1);
    expect(card(false)).toContain('<a class="btn btn-p" href="https://apply.example.org/"');
    // 정책 카드 이름표: 담당 기관 · 필요 서류(§6 표 5·7)
    expect(card(false)).toContain('<span class="k">담당 기관</span>');
  });
  it('지역 목록은 정식 이름으로 보이고, 고른 값은 줄임 이름 그대로 넘긴다', async () => {
    const onRegion = vi.fn();
    await act(async () => {
      root.render(<Hero age="" ageError="" region="" income={null} onIncome={noop} onAge={noop} onRegion={onRegion} childMonths="" childMonthsError=""
        onChildMonths={noop} categories={CATEGORIES} showCategories onAsk={() => true} askBoxRef={{ current: null }} inputRef={{ current: null }}
        reduceMotion conditionsOpen onConditionsOpen={noop} />);
    });
    const options = [...host.querySelectorAll('#region-options button')].map((b) => b.textContent);
    expect(options).toEqual(['선택 안 함', ...REGIONS.map((r) => REGION_FULL_NAME[r])]);
    act(() => { (host.querySelectorAll<HTMLButtonElement>('#region-options button')[1]).click(); });
    expect(onRegion).toHaveBeenCalledWith('서울');
    // 분야 카드는 '대표 질문' 바로가기로 묶어 보여 준다(§6 표 20)
    expect(host.querySelector('#cats')?.getAttribute('aria-labelledby')).toBe('cats-title');
    expect(host.querySelector('#cats-title')?.textContent).toBe('대표 질문으로 바로 물어보기');
  });
});

describe('정책 ID 전달·빠진 정보 입력 폼', () => {
  it('빠진 정보 입력 폼은 답변의 더 알려 주실 정보 묶음 안에 붙는다', () => {
    const r: AskResponse = { ...response('info'), answer: '가상 본문(sample_only)',
      follow_up_questions: [{ kind: 'ask_info', text: '나이를 알려 주세요', field: 'age' }] };
    const html = renderToStaticMarkup(<TurnView turn={{ id: 1, kind: 'qa', question: '가상 질문', tags: [], state: 'done', response: r }}
      onFollowUp={noop} onRetry={noop} onDemoApply={noop} sampleMode={false} infoForm={<form data-testid="info-form" />} />);
    const block = html.slice(html.indexOf('더 알려 주실 정보'));
    expect(block).toContain('나이를 알려 주세요');
    expect(block).toContain('data-testid="info-form"');
    // 폼을 넘기지 않은 차례에는 그리지 않는다
    expect(turnHtml({ id: 2, kind: 'qa', question: '가상 질문', tags: [], state: 'done', response: r })).not.toContain('info-form');
  });
  it('관계 지도 상담에서 물어보기는 정책 ID를 넘긴다', async () => {
    const onAsk = vi.fn();
    loadGraph.mockResolvedValueOnce(graphData());
    await act(async () => { root.render(<PolicyMap policyId="POL_TEST_001" recent={null} reduceMotion onAsk={onAsk} />); });
    [...host.querySelectorAll('button')].find((b) => b.textContent === '상담에서 물어보기')!.click();
    expect(onAsk).toHaveBeenCalledWith(expect.stringContaining('가상 정책(sample_only)'), 'POL_TEST_001');
  });
  it('최근 상담 일정 카드의 이 정책 물어보기는 정책 ID를 넘긴다', async () => {
    const onAsk = vi.fn();
    await act(async () => {
      root.render(<SavedPoliciesProvider><PolicyScheduleList response={response('answered', true)} onAsk={onAsk} onDemoApply={noop} /></SavedPoliciesProvider>);
    });
    [...host.querySelectorAll('button')].find((b) => b.textContent?.trim() === '이 정책 물어보기')!.click();
    expect(onAsk).toHaveBeenCalledWith(expect.stringContaining('가상 정책(sample_only)'), expect.any(HTMLElement), 'POL_TEST_001');
  });
});
