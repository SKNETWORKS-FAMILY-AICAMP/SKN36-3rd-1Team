// @vitest-environment jsdom
/**
 * 빈 질문 안내: 질문 칸이 비었거나 공백뿐이면 서버로 보내지 않고, 무엇을 하면 되는지 문장으로 알려 준다.
 * - 위 큰 입력칸과 아래 이어서 질문하기 칸 모두 같은 동작이다.
 * - 버튼은 흐리게 보이지만(aria-disabled) 눌러도 되며, 누르면 안내가 뜨고 입력칸으로 돌아간다.
 * 서버 호출은 가짜 함수로 바꾼다. 응답은 sample_only 가상 값이다.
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

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const NOTICE = '질문을 입력해 주세요.';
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

const heroInput = () => host.querySelector<HTMLInputElement>('input[aria-label="정책 질문"]')!;
const heroButton = () => host.querySelector<HTMLButtonElement>('button[aria-label="질문하기"]')!;
const miniInput = () => host.querySelector<HTMLInputElement>('input[aria-label="이어서 질문하기"]')!;
const miniButton = () => host.querySelector<HTMLButtonElement>('button.mini-go')!;
const toastText = () => host.querySelector('.toast')?.textContent ?? '';

describe('빈 질문 안내 (위 큰 입력칸)', () => {
  it('비어 있으면 버튼이 흐린 상태(aria-disabled)이고, 눌러도 보내지 않고 안내 문장을 띄운 뒤 입력칸으로 돌아간다', async () => {
    expect(heroButton().getAttribute('aria-disabled')).toBe('true');
    expect(heroButton().disabled).toBe(false);
    await act(async () => { heroButton().click(); });
    expect(askPolicy).not.toHaveBeenCalled();
    expect(toastText()).toContain(NOTICE);
    expect(document.activeElement).toBe(heroInput());
  });

  it('공백만 넣고 Enter(폼 제출)를 해도 보내지 않고 안내한다. 입력한 공백은 지우지 않는다', async () => {
    type(heroInput(), '   ');
    expect(heroButton().getAttribute('aria-disabled')).toBe('true');
    await act(async () => { heroInput().form!.requestSubmit(); });
    expect(askPolicy).not.toHaveBeenCalled();
    expect(toastText()).toContain(NOTICE);
    expect(heroInput().value).toBe('   ');
  });

  it('질문을 적으면 버튼이 켜지고, 보내면 요청이 나가며 빈 질문 안내는 뜨지 않는다', async () => {
    askPolicy.mockResolvedValue(SAMPLE);
    type(heroInput(), '청년 월세 지원 받을 수 있나요?');
    expect(heroButton().getAttribute('aria-disabled')).toBe('false');
    await act(async () => { heroButton().click(); });
    expect(askPolicy).toHaveBeenCalledTimes(1);
    expect(askPolicy.mock.calls[0][0].question).toBe('청년 월세 지원 받을 수 있나요?');
    expect(toastText()).not.toContain(NOTICE);
    expect(heroInput().value).toBe('');
  });
});

describe('빈 질문 안내 (아래 이어서 질문하기 칸)', () => {
  it('비어 있으면 보내지 않고 같은 안내를 띄운 뒤 입력칸으로 돌아간다', async () => {
    expect(miniButton().getAttribute('aria-disabled')).toBe('true');
    await act(async () => { miniInput().form!.requestSubmit(); });
    expect(askPolicy).not.toHaveBeenCalled();
    expect(toastText()).toContain(NOTICE);
    expect(document.activeElement).toBe(miniInput());
  });

  it('질문을 적어 보내면 요청이 나간다', async () => {
    askPolicy.mockResolvedValue(SAMPLE);
    type(miniInput(), '자녀 돌봄 지원도 있나요?');
    expect(miniButton().getAttribute('aria-disabled')).toBe('false');
    await act(async () => { miniInput().form!.requestSubmit(); });
    expect(askPolicy).toHaveBeenCalledTimes(1);
    expect(toastText()).not.toContain(NOTICE);
  });
});
