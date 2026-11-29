/** 화면 입력값 검증. 서버도 같은 기준으로 다시 검증해야 한다 (CODING_STYLE §11). */

export const AGE_MIN = 0;
export const AGE_MAX = 120;

export type AgeCheck = { ok: true; value: number | null } | { ok: false; message: string };

/** 나이 입력: 비어 있으면 '미입력', 0~120 사이 정수만 받는다. */
export function checkAge(raw: string): AgeCheck {
  const text = raw.trim();
  if (text === '') return { ok: true, value: null };
  if (!/^\d+$/.test(text)) return { ok: false, message: '나이는 숫자(정수)로만 적어 주세요' };
  const n = Number(text);
  if (n < AGE_MIN || n > AGE_MAX) return { ok: false, message: `나이는 ${AGE_MIN}~${AGE_MAX} 사이로 적어 주세요` };
  return { ok: true, value: n };
}

/**
 * 자녀 월령 입력(#39, ask_contract v1.8): 비어 있으면 '미입력', 0 이상 정수(개월)만 받는다.
 * 0개월은 유효한 값이다. 상한은 정책 근거가 없어 두지 않는다(계약 §8.2).
 * 숫자가 너무 길어 정확한 정수로 보낼 수 없는 값만 막는다.
 */
export function checkChildMonths(raw: string): AgeCheck {
  const text = raw.trim();
  if (text === '') return { ok: true, value: null };
  const n = Number(text);
  if (!/^\d+$/.test(text) || !Number.isSafeInteger(n)) return { ok: false, message: '자녀 월령은 0 이상의 정수(개월)로 적어 주세요' };
  return { ok: true, value: n };
}

/**
 * http(s)://로 시작하는 주소의 authority(// 뒤 첫 / ? # 앞). 파이썬 urlsplit처럼 //가 꼭 있어야 하고
 * 역슬래시를 구분자로 보지 않는다. 비어 있는 계정(https://@host)도 찾으려고 원문에서 직접 자른다.
 */
const HTTP_AUTHORITY = /^https?:\/\/([^/?#]*)/i;

/**
 * 백엔드·원문에서 온 주소를 링크로 쓰기 전에 검사한다 (CODING_STYLE §12).
 * web_ssr/policies/services.py `safe_http_url`(backend valid_source_url)과 같은 기준이다:
 * http/https이고 호스트가 있으며, 공백·계정 정보(user@, user:pass@, 빈 계정 @)·0번 포트가 없는 주소만 받는다.
 * javascript: 등 다른 방식이나 잘못된 주소는 null을 돌려준다.
 */
export function safeHttpUrl(raw: string | null | undefined): string | null {
  if (!raw || /\s/.test(raw)) return null;
  try {
    const authority = HTTP_AUTHORITY.exec(raw)?.[1];
    if (authority === undefined || authority.includes('@')) return null;
    const url = new URL(raw);
    if (url.protocol !== 'http:' && url.protocol !== 'https:') return null;
    if (!url.hostname || url.username || url.password) return null;
    if (url.port === '0') return null;
    return url.href;
  } catch {
    return null;
  }
}
