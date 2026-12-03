// @vitest-environment jsdom
/**
 * 상담 화면의 빈 입력·LLM 요청 실패·다시 시도 흐름을 실제 App 화면에서 확인한다 (산출물 05 TC-UI-01~03).
 * - 빈 질문·공백만 있는 질문은 보내지 않는다(버튼이 꺼진 상태로 보이고, 제출해도 요청 없음).
 *   PR #223 뒤로는 버튼을 disabled 대신 aria-disabled로 흐리게 두고 안내 알림을 띄운다. 안내 알림은 App.emptyQuestion.dom.test.tsx에서 본다.
 * - 2,000자를 넘는 질문은 보내지 않고 알림으로 안내한다.
 * - LLM 요청이 실패하면 이유와 다음 행동을 보여 주고, '다시 시도'는 같은 요청을 다시 보낸다.
 * 서버 호출은 가짜 함수로 바꾸고, 오류 문구는 실제 client의 serverErrorMessage로 만든다. 응답은 sample_only 가상 값이다.
 */
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { AskResponse } from './api/types';

const askPolicy = vi.hoisted(() => vi.fn());
vi.mock('./api/client', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./api/client')>();
  return { ...actual, askPolicy, usingSample: false };
});
vi.mock('./api/policyCatalog', () => ({ POLICY_API_URL: 'http://127.0.0.1:1/api/policies', loadPolicyCatalog: vi.fn(() => new Promise(() => {})) }));

import App from './App';
import { serverErrorMessage } from './api/client';

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const SAMPLE: AskResponse = {
  answer: 'sample_only 가상 답변입니다.', citations: [], status: 'answered', policy_checks: [], follow_up_questions: [],
} as unknown as AskResponse;

let host: HTMLDivElement, root: Root;

beforeEach(() => {
  window.matchMedia ??= ((query: string) => ({ matches: false, media: query, addEventListener() {}, removeEventListener() {} })) as unknown as typeof window.matchMedia;
  window.scrollTo = vi.fn() as unknown as typeof window.scrollTo;
  Element.prototype.scrollIntoView = vi.fn();
  globalThis.IntersectionObserver ??= class { observe() {} unobserve() {} disconnect() {} } as unknown as typeof IntersectionObserver;
  askPolicy.mockReset();
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  act(() => root.render(<App />));
});

afterEach(() => {
  act(() => root.unmount());
  host.remove();
});

/** React가 받는 방식으로 입력칸 값을 바꾼다 */
function type(input: HTMLInputElement, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!;
  act(() => { setter.call(input, value); input.dispatchEvent(new Event('input', { bubbles: true })); });
}

const questionInput = () => host.querySelector<HTMLInputElement>('input[aria-label="정책 질문"]')!;
const submitButton = () => host.querySelector<HTMLButtonElement>('button[aria-label="질문하기"]')!;
const submit = () => act(async () => { host.querySelector<HTMLFormElement>('.ask form')!.requestSubmit(); });
/** 버튼이 꺼진 상태인지. disabled(PR #223 전)와 aria-disabled(PR #223 뒤) 어느 쪽이든 꺼진 것으로 본다 */
const looksOff = (b: HTMLButtonElement) => b.disabled || b.getAttribute('aria-disabled') === 'true';
const retryButton = () => [...host.querySelectorAll<HTMLButtonElement>('button')].find((b) => b.textContent === '다시 시도');

describe('빈 입력·입력 길이 (TC-UI-01·02)', () => {
  it.each([['빈 질문', ''], ['공백만', '   ']])('%s은 버튼이 꺼진 상태이고 제출해도 서버로 보내지 않는다', async (_label, value) => {
    type(questionInput(), value);
    expect(looksOff(submitButton())).toBe(true);
    await submit();
    expect(askPolicy).not.toHaveBeenCalled();
  });

  it('2,000자를 넘는 질문은 보내지 않고 고쳐 쓰도록 알린다', async () => {
    type(questionInput(), '가'.repeat(2001));
    await submit();
    expect(askPolicy).not.toHaveBeenCalled();
    expect(host.textContent).toContain('질문은 2,000자까지 입력할 수 있어요.');
  });
});

describe('LLM 요청 실패와 다시 시도 (TC-UI-03)', () => {
  it('LLM 연결 실패(502 LLM_UNAVAILABLE)를 안내하고, 다시 시도하면 같은 요청을 보내 답변을 보여 준다', async () => {
    const failure = serverErrorMessage(502, { detail: { code: 'LLM_UNAVAILABLE', message: 'private-value' } });
    askPolicy.mockRejectedValueOnce(new Error(failure)).mockResolvedValueOnce(SAMPLE);

    type(questionInput(), '청년 월세 지원 받을 수 있나요?');
    expect(looksOff(submitButton())).toBe(false);
    await submit();

    expect(askPolicy).toHaveBeenCalledTimes(1);
    expect(host.textContent).toContain('답변을 불러오지 못했어요');
    expect(host.textContent).toContain('지금 답변 서버가 응답하지 않아요. 잠시 후 다시 시도해 주세요.');
    expect(host.textContent).not.toContain('private-value');
    expect(retryButton()).toBeDefined();

    await act(async () => { retryButton()!.click(); });

    expect(askPolicy).toHaveBeenCalledTimes(2);
    expect(askPolicy.mock.calls[1][0]).toEqual(askPolicy.mock.calls[0][0]);
    expect(host.textContent).toContain('sample_only 가상 답변입니다.');
    expect(host.textContent).not.toContain('답변을 불러오지 못했어요');
    expect(retryButton()).toBeUndefined();
  });
});
