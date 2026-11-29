import { describe, expect, it } from 'vitest';
import { isAskResponse, requestErrorMessage, serverErrorMessage } from './client';

describe('오류 문구', () => {
  it('서버 오류 code를 보고 화면이 정한 문구를 쓴다 (서버 message는 보여 주지 않는다)', () => {
    const body = { detail: { code: 'LLM_TIMEOUT', message: '서버 내부 문장' } };
    const text = serverErrorMessage(504, body);
    expect(text).toBe('답변 준비가 늦어지고 있어요. 잠시 후 다시 시도해 주세요.');
    expect(text).not.toContain('서버 내부 문장');
  });

  it('LLM 요청 한도 초과(LLM_RATE_LIMITED, #165)는 따로 안내한다', () => {
    expect(serverErrorMessage(503, { detail: { code: 'LLM_RATE_LIMITED', message: '서버 내부 문장' } }))
      .toBe('지금 질문이 많아 답변을 만들지 못했어요. 잠시 후 다시 시도해 주세요.');
  });

  it('입력 오류는 다시 시도 대신 고쳐서 보내라고 안내한다', () => {
    expect(serverErrorMessage(422, { detail: { code: 'INVALID_REQUEST' } }))
      .toBe('질문이나 내 조건을 다시 확인해 주세요. 질문을 고쳐서 다시 보내 주세요.');
  });

  it('모르는 code이거나 형식이 다르면 일반 오류 안내를 보여 준다', () => {
    const unknown = '일시적인 문제가 생겼어요. 잠시 후 다시 시도해 주세요.';
    expect(serverErrorMessage(500, { detail: { code: 'INTERNAL_ERROR', message: 'Traceback ...' } })).toBe(unknown);
    expect(serverErrorMessage(500, null)).toBe(unknown);
    expect(serverErrorMessage(502, { detail: '문자열' })).toBe('일시적인 문제가 생겼어요. 잠시 후 다시 시도해 주세요.');
  });

  it('시간 초과는 60초 넘게 오지 않았다고 알려 준다', () => {
    expect(requestErrorMessage(new DOMException('aborted', 'AbortError')))
      .toBe('답변이 60초 넘게 오지 않았어요. 잠시 후 다시 시도해 주세요.');
  });

  it('연결 실패(fetch TypeError)는 서버에 연결하지 못했다고 알려 준다', () => {
    expect(requestErrorMessage(new TypeError('Failed to fetch')))
      .toBe('답변 서버에 연결하지 못했어요. 잠시 후 다시 시도해 주세요.');
  });
});

it('응답 본문과 후속 입력 항목의 형식을 검증한다', () => {
  const response = {
    status: 'no_evidence', answer: '공식 근거를 찾지 못했어요.', citations: [],
    policy_checks: [], follow_up_questions: [], checked_at: null, is_sample: false,
  };
  expect(isAskResponse(response)).toBe(true);
  expect(isAskResponse({ ...response, policy_checks: [null] })).toBe(false);
  expect(isAskResponse({ ...response, follow_up_questions: [
    { kind: 'ask_info', text: '지역을 알려 주세요.', field: 'region' },
  ] })).toBe(true);
  expect(isAskResponse({ ...response, follow_up_questions: [
    { kind: 'ask_info', text: '추가 정보를 알려 주세요.', field: 'other' },
  ] })).toBe(false);
});

it('조건 행의 reason_code(v1.18)는 선택이고 문자열이나 null만 받는다', () => {
  const condition = { field: 'age', label: '나이', reason: '가상 사유', status: 'needs_check' };
  const response = (extra: Record<string, unknown>) => ({
    status: 'answered', answer: '가상 본문', citations: [], follow_up_questions: [], checked_at: null, is_sample: false,
    policy_checks: [{ policy_id: 'POL_SAMPLE', policy_name: '가상 정책', agency: '', reception_status: 'unknown',
      source_url: '', official_apply_url: null, conditions: [{ ...condition, ...extra }] }],
  });
  expect(isAskResponse(response({}))).toBe(true);
  expect(isAskResponse(response({ reason_code: null }))).toBe(true);
  expect(isAskResponse(response({ reason_code: 'missing_age' }))).toBe(true);
  expect(isAskResponse(response({ reason_code: 1 }))).toBe(false);
});
