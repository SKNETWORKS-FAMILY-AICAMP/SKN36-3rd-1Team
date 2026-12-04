import { describe, expect, it } from 'vitest';
import { checkAge, checkChildMonths, safeHttpUrl } from './validate';

describe('checkChildMonths (#39)', () => {
  it('빈 값은 미입력, 0은 유효한 값이다', () => {
    expect(checkChildMonths('')).toEqual({ ok: true, value: null });
    expect(checkChildMonths(' ')).toEqual({ ok: true, value: null });
    expect(checkChildMonths('0')).toEqual({ ok: true, value: 0 });
  });

  it('0 이상 정수는 상한 없이 받는다(계약 §8.2)', () => {
    for (const [text, value] of [['24', 24], ['25', 25], [' 10 ', 10], ['300', 300]] as const) {
      expect(checkChildMonths(text)).toEqual({ ok: true, value });
    }
  });

  it('음수·소수·문자·지수·정확히 보낼 수 없는 큰 수는 거부한다', () => {
    for (const bad of ['-1', '24.5', '24.0', 'abc', '24개월', '1e2', '99999999999999999999']) {
      expect(checkChildMonths(bad).ok).toBe(false);
    }
  });
});

describe('checkAge', () => {
  it('빈 값은 미입력으로 통과', () => {
    expect(checkAge('')).toEqual({ ok: true, value: null });
    expect(checkAge('  ')).toEqual({ ok: true, value: null });
  });

  it('0~120 정수만 받는다 (경계값 포함)', () => {
    expect(checkAge('0')).toEqual({ ok: true, value: 0 });
    expect(checkAge('26')).toEqual({ ok: true, value: 26 });
    expect(checkAge('120')).toEqual({ ok: true, value: 120 });
  });

  it('범위 밖·음수·소수·문자는 거부한다', () => {
    for (const bad of ['121', '-5', '2.5', '스물', '26세']) {
      expect(checkAge(bad).ok).toBe(false);
    }
  });
});

describe('safeHttpUrl', () => {
  it('http·https 주소는 그대로 쓴다', () => {
    expect(safeHttpUrl('https://www.youthcenter.go.kr/')).toBe('https://www.youthcenter.go.kr/');
    expect(safeHttpUrl('http://example.org/a')).toBe('http://example.org/a');
  });

  it('스크립트·데이터 주소와 잘못된 값은 막는다', () => {
    expect(safeHttpUrl('javascript:alert(1)')).toBeNull();
    expect(safeHttpUrl('JaVaScRiPt:alert(1)')).toBeNull();
    expect(safeHttpUrl('data:text/html,<b>x</b>')).toBeNull();
    expect(safeHttpUrl('/relative/path')).toBeNull();
    expect(safeHttpUrl('')).toBeNull();
    expect(safeHttpUrl(null)).toBeNull();
  });

  // web_ssr/policies/services.py safe_http_url과 같은 기준. 기대값은 파이썬 함수로 같은 입력을 돌려 맞춰 봤다.
  it('계정 정보가 든 주소는 막는다(누락 방지)', () => {
    for (const bad of [
      'https://user@example.org/', 'https://user:pass@example.org/', 'https://:pass@example.org/', 'https://@example.org/',
      'http://user@example.org:80/',
    ]) expect(safeHttpUrl(bad), bad).toBeNull();
  });

  it('경로·쿼리·조각의 @와 대문자 방식·포트는 그대로 받는다(오탐 방지)', () => {
    for (const ok of [
      'https://example.org/path@name', 'https://example.org/?mail=a@b.c', 'https://example.org/#a@b', 'https://example.org/a%40b',
      'HTTPS://Example.org/A', 'https://example.org:8443/x',
    ]) expect(safeHttpUrl(ok), ok).not.toBeNull();
  });

  it('공백·// 없는 주소·호스트 없는 주소·0번이나 범위 밖 포트·다른 방식은 막는다', () => {
    for (const bad of [
      'https://example.org/a b', ' https://example.org/', 'https://example.org/\t', 'https:example.org', 'https:/example.org',
      'https://', 'https://example.org:0/', 'https://example.org:99999/', 'ftp://example.org/',
    ]) expect(safeHttpUrl(bad), bad).toBeNull();
  });
});
