/**
 * 지금 화면 테마. App이 <html data-theme>에 넣은 값을 그대로 읽는다(테마 버튼으로만 바뀐다).
 * Django 정책 상세는 다른 서버라 React의 저장값을 읽지 못하므로, 상세 링크에 이 값을 실어 보낸다.
 */
import { useSyncExternalStore } from 'react';

export type Theme = 'light' | 'dark';

/** 테마 버튼으로 고른 값을 기억하는 localStorage 키 */
export const THEME_KEY = 'ssok-theme';
/** 서비스 이름을 SSOK로 바꾸기 전 키. 기존 사용자의 저장값을 한 번 옮기고 지운다 */
export const LEGACY_THEME_KEY = 'lifepolicy-theme';

type ThemeStorage = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>;

/**
 * 저장된 테마를 읽는다. 기본은 라이트.
 * 새 키가 없고 옛 키만 있으면 그 값을 새 키로 옮긴다. 옛 키는 어느 경우든 지운다(새 키가 기준).
 * 저장소를 쓸 수 없는 환경(사생활 보호 모드 등)에서는 라이트로 둔다.
 */
export function readStoredTheme(storage: ThemeStorage | null = typeof localStorage === 'undefined' ? null : localStorage): Theme {
  if (!storage) return 'light';
  try {
    let value = storage.getItem(THEME_KEY);
    const legacy = storage.getItem(LEGACY_THEME_KEY);
    if (value === null && legacy !== null) {
      value = legacy;
      storage.setItem(THEME_KEY, legacy);
    }
    if (legacy !== null) storage.removeItem(LEGACY_THEME_KEY);
    return value === 'dark' ? 'dark' : 'light';
  } catch {
    return 'light';
  }
}

function currentTheme(): Theme {
  return typeof document !== 'undefined' && document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light';
}

// 정책 카드마다 감시자를 따로 만들지 않도록 <html> 감시자 하나를 함께 쓴다
const listeners = new Set<() => void>();
let observer: MutationObserver | null = null;

const subscribe = (onChange: () => void) => {
  if (typeof MutationObserver === 'undefined' || typeof document === 'undefined') return () => {};
  listeners.add(onChange);
  if (!observer) {
    observer = new MutationObserver(() => listeners.forEach(listener => listener()));
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  }
  return () => {
    listeners.delete(onChange);
    if (!listeners.size) { observer?.disconnect(); observer = null; }
  };
};

/** 테마 버튼을 누르면 다시 그려서 링크 주소도 바로 바뀐다. 서버 렌더링(테스트)에서는 라이트 */
export function useTheme(): Theme {
  return useSyncExternalStore(subscribe, currentTheme, () => 'light');
}
