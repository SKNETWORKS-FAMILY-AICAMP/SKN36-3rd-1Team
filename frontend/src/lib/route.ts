/**
 * 화면 전환(주소의 # 부분만 사용). 라우터 패키지를 새로 설치하지 않는다 (AGENTS.md §5).
 *   #/                     상담 화면
 *   #/life                 생애주기 타임라인
 *   #/life?stage=청년       해당 생애단계를 연 타임라인
 *   #/map                  정책 관계 지도
 *   #/map?policy=POL_001   해당 정책을 연 지도
 */
import { useSyncExternalStore } from 'react';
import { LIFE_STAGES } from '../config/graph';
import type { Theme } from './theme';

export type Route =
  | { page: 'ask' }
  | { page: 'life'; stage: string | null }
  | { page: 'map'; policyId: string | null };

/**
 * 서버 정책 ID 규칙(backend/api/schemas.py selected_policy_id `^POL_[A-Z0-9_]+$` 최대 128자, web_ssr converters.py)과 같다.
 * 관계 지도 주소(#/map?policy=)와 Django 상세 링크가 같은 규칙을 쓴다. 주소에서 온 값이라 이 형식만 받는다.
 */
export const POLICY_ID_MAX_LENGTH = 128;
const POLICY_ID = new RegExp(`^POL_[A-Z0-9_]{1,${POLICY_ID_MAX_LENGTH - 'POL_'.length}}$`);
/** 정책 ID 형식인지 */
export const isPolicyId = (value: string) => POLICY_ID.test(value);

export function parseRoute(hash: string): Route {
  const [path, query = ''] = hash.replace(/^#/, '').split('?');
  const params = new URLSearchParams(query);
  if (path === '/map') {
    const policyId = params.get('policy');
    return { page: 'map', policyId: policyId && isPolicyId(policyId) ? policyId : null };
  }
  if (path === '/life') {
    // 생애단계 이름은 정해진 목록에 있는 것만 받는다
    const stage = params.get('stage');
    return { page: 'life', stage: stage && LIFE_STAGES.some((s) => s.name === stage) ? stage : null };
  }
  return { page: 'ask' };
}

export const askHref = '#/';
export const mapHref = (policyId?: string | null) => (policyId ? `#/map?policy=${encodeURIComponent(policyId)}` : '#/map');
export const lifeHref = (stage?: string | null) => (stage ? `#/life?stage=${encodeURIComponent(stage)}` : '#/life');

/** Django 상세가 테마를 받는 쿼리 이름. web_ssr/policies/views.py THEME_QUERY_PARAM과 같아야 한다 */
export const DETAIL_THEME_PARAM = 'theme';

/**
 * Django 정책 상세(SSR) 페이지 주소. 해시 화면이 아니라 다른 서버의 문서라 새 탭으로 연다.
 * 기본 주소는 VITE_POLICY_DETAIL_BASE_URL(예: http://127.0.0.1:8001/policies/). 비어 있거나
 * http(s)가 아니면 null을 돌려 링크를 숨긴다 — 설정하지 않은 환경의 기존 화면은 그대로다.
 * 환경 변수는 호출할 때 읽는다(테스트에서 바꿀 수 있게).
 * 다크 테마면 ?theme=dark를 붙여 상세 페이지도 같은 테마로 연다. 라이트는 기본값이라 붙이지 않는다.
 */
export function policyDetailHref(policyId: string, base = import.meta.env.VITE_POLICY_DETAIL_BASE_URL as string | undefined,
  theme: Theme = 'light'): string | null {
  if (!base?.trim() || !isPolicyId(policyId)) return null;
  try {
    const root = new URL(base.trim());
    if (!['http:', 'https:'].includes(root.protocol) || root.username || root.password || root.search || root.hash) return null;
    if (!root.pathname.endsWith('/')) root.pathname += '/';
    const href = new URL(`${encodeURIComponent(policyId)}/`, root);
    if (theme !== 'light') href.searchParams.set(DETAIL_THEME_PARAM, theme);
    return href.href;
  } catch {
    return null;
  }
}

const subscribe = (onChange: () => void) => {
  addEventListener('hashchange', onChange);
  return () => removeEventListener('hashchange', onChange);
};

/** 현재 주소의 화면. 같은 주소면 같은 문자열이라 다시 그리지 않는다 */
export function useRoute(): Route {
  const hash = useSyncExternalStore(subscribe, () => location.hash);
  return parseRoute(hash);
}
