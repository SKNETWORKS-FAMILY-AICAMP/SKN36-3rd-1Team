import { describe, expect, it } from 'vitest';
import { LEGACY_THEME_KEY, readStoredTheme, THEME_KEY } from './theme';

/** 테스트용 메모리 저장소 */
function memoryStorage(initial: Record<string, string> = {}) {
  const data = new Map(Object.entries(initial));
  return {
    data,
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => { data.set(key, value); },
    removeItem: (key: string) => { data.delete(key); },
  };
}

describe('readStoredTheme (테마 저장 키 이전)', () => {
  it('저장값이 없으면 라이트', () => {
    expect(readStoredTheme(memoryStorage())).toBe('light');
    expect(readStoredTheme(null)).toBe('light');
  });

  it('새 키 값을 읽는다', () => {
    expect(THEME_KEY).toBe('ssok-theme');
    expect(readStoredTheme(memoryStorage({ [THEME_KEY]: 'dark' }))).toBe('dark');
  });

  it('옛 키(lifepolicy-theme)만 있으면 값을 새 키로 옮기고 옛 키를 지운다', () => {
    const storage = memoryStorage({ [LEGACY_THEME_KEY]: 'dark' });
    expect(readStoredTheme(storage)).toBe('dark');
    expect(storage.data.get(THEME_KEY)).toBe('dark');
    expect(storage.data.has(LEGACY_THEME_KEY)).toBe(false);
    // 다시 읽어도 옮긴 새 키 기준으로 같은 값
    expect(readStoredTheme(storage)).toBe('dark');
  });

  it('두 키가 다 있으면 새 키를 기준으로 하고 옛 키만 지운다', () => {
    const storage = memoryStorage({ [THEME_KEY]: 'light', [LEGACY_THEME_KEY]: 'dark' });
    expect(readStoredTheme(storage)).toBe('light');
    expect(storage.data.get(THEME_KEY)).toBe('light');
    expect(storage.data.has(LEGACY_THEME_KEY)).toBe(false);
  });

  it('저장소 접근이 막힌 환경에서는 라이트로 둔다', () => {
    const blocked = { getItem: () => { throw new Error('blocked'); }, setItem() {}, removeItem() {} };
    expect(readStoredTheme(blocked)).toBe('light');
  });
});
