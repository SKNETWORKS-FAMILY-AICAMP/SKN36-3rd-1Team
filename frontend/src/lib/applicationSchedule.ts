import type { ApplicationSchedule, PolicyCheck, ReceptionStatus } from '../api/types';

export const receptionLabels: Record<ReceptionStatus, string> = {
  before: '접수 예정', open: '접수 중', closed: '접수 마감', unknown: '모집 상태 미확인',
};
/**
 * 접수 상태 배지 색의 기준(정책 카드·비교 카드·비교 표 공용). 미확인·예정은 경고색이 아닌 흐린 색으로 둔다.
 * 문구는 receptionLabels·scheduleView의 label을 쓴다.
 */
export const RECEPTION_TONE: Record<ReceptionStatus, 'ok' | 'bad' | 'muted'> = {
  before: 'muted', open: 'ok', closed: 'bad', unknown: 'muted',
};
/** RECEPTION_TONE을 배지 CSS 클래스(b-ok·b-bad·b-muted)로 바꾼 값 */
export const RECEPTION_CLASS: Record<ReceptionStatus, string> = {
  before: `b-${RECEPTION_TONE.before}`, open: `b-${RECEPTION_TONE.open}`, closed: `b-${RECEPTION_TONE.closed}`, unknown: `b-${RECEPTION_TONE.unknown}`,
};
export type ScheduleFilter = 'all' | 'open' | 'soon' | 'before' | 'ongoing';
/**
 * '마감 임박' 문구에 보여 주는 일수. 판정은 서버 closing_soon만 쓰고 화면은 다시 계산하지 않는다
 * (Checker SOON_WINDOW_DAYS와 같은 값, ask 계약 v1.13). 서버 값이 바뀌면 이 문구 값도 함께 고친다.
 */
export const SOON_WINDOW_DAYS = 7;
/** 정책 목록 정렬(정책 둘러보기·최근 상담 일정 공용). 추천 순위가 아니라 사실 기준 정렬만 둔다 */
export type ScheduleSort = 'deadline' | 'name';
export const SCHEDULE_SORTS: [ScheduleSort, string][] = [['deadline', '마감 임박순'], ['name', '이름순']];
export const SCHEDULE_FILTERS: [ScheduleFilter, string][] = [['all', '전체'], ['open', '접수 중'], ['soon', `${SOON_WINDOW_DAYS}일 이내 마감`], ['before', '접수 예정'], ['ongoing', '상시 접수']];
/** 하루(밀리초). 날짜만 있는 값(YYYY-MM-DD)끼리 일수를 셀 때 쓴다 */
export const DAY_MS = 24 * 60 * 60 * 1000;
export const kstDay = (now = new Date()) => new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Seoul' }).format(now);
export const isoDay = (value: unknown): value is string => typeof value === 'string'
  && /^\d{4}-\d{2}-\d{2}$/.test(value)
  && Number.isFinite(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value;
export function isApplicationSchedule(value: unknown): value is ApplicationSchedule {
  if (!value || typeof value !== 'object') return false;
  const s = value as ApplicationSchedule;
  return isoDay(s.evaluated_on) && (s.start_date === null || isoDay(s.start_date))
    && (s.end_date === null || isoDay(s.end_date)) && typeof s.is_ongoing === 'boolean'
    && (s.days_to_start === null || Number.isInteger(s.days_to_start))
    && (s.days_to_end === null || Number.isInteger(s.days_to_end))
    && (s.closing_soon === undefined || typeof s.closing_soon === 'boolean')
    && !(s.is_ongoing && s.end_date) && !(s.start_date && s.end_date && s.start_date > s.end_date);
}

/** 서버 순위가 없거나(예전 응답·예시 데이터) 일정을 믿을 수 없을 때의 순위: '모집 상태 미확인'과 같다. */
const UNKNOWN_DEADLINE_RANK = 3;

/**
 * 지난 날짜의 일정 안내 문구. 상담 응답·전체 정책 목록에 함께 쓰여 '다시 질문' 같은 상담 전용 표현은 넣지 않는다.
 * Django 정책 상세(web_ssr/policies/views.py STALE_SCHEDULE_PERIOD)와 같은 문구다. 한쪽을 바꾸면 다른 쪽도 같이 바꾼다.
 */
export const STALE_SCHEDULE_PERIOD = '이전 기준의 접수 안내예요. 공식 원문에서 현재 일정을 확인해 주세요.';
/** 접수 상태와 일정이 어긋날 때의 안내. Django(web_ssr/policies/views.py MISMATCH_SCHEDULE_PERIOD)와 같은 문구다. */
export const MISMATCH_SCHEDULE_PERIOD = '접수 상태와 일정이 일치하지 않아 공식 원문 확인이 필요해요.';

/** 신청 기간을 알 수 없을 때 신청 기간 칸에 쓰는 문구. 정책 카드·비교·생애주기·관계 지도, Django(views.py NO_DATE_PERIOD)가 같이 쓴다 */
export const NO_PERIOD_TEXT = '공식 원문에서 확인해 주세요.';

/**
 * 생애주기·관계 지도가 보여 주는 데이터의 신청 기간 원문 값. 값 없음('미확인')과 상시는
 * 정책 카드·비교·Django와 같은 문구(NO_PERIOD_TEXT·'상시 접수')로 바꾸고, 나머지 원문은 그대로 둔다.
 */
export function applicationPeriodText(raw: string): string {
  const value = raw.trim();
  if (!value || value === '미확인') return NO_PERIOD_TEXT;
  if (/^상시\s*(신청|접수)?$/.test(value)) return '상시 접수';
  return raw;
}

/**
 * 접수 판정·마감 임박·마감순 순위는 Checker 결과(서버 값)를 사용한다(#165, 계약 v1.13).
 * 지난 날짜의 결과나 접수 상태와 맞지 않는 일정은 재판정하지 않고 재확인을 요청한다.
 * Django 정책 상세(web_ssr/policies/views.py schedule_view)와 같은 판정 기준·안내 문구를 쓴다.
 * 날짜가 없을 때 period '일정 확인 필요'는 화면이 '공식 원문에서 확인해 주세요.'(TurnView PolicyCard)나
 * 빈칸(비교표)으로 바꾸는 표시용 기준값이다. Django는 화면 변환 단계가 없어 그 안내 문구를 바로 넣는다.
 */
export function scheduleView(p: PolicyCheck, today: string) {
  const s = p.application_schedule;
  const serverRank = p.deadline_rank ?? UNKNOWN_DEADLINE_RANK;
  const untrusted = { status: 'unknown' as const, badge: '', ongoing: false, remaining: null, closingSoon: false, rank: UNKNOWN_DEADLINE_RANK };
  // 기존 API는 일정 선택 필드 없이 접수 상태만 제공한다. 상태는 보존하되 날짜는 만들지 않는다.
  if (!s) return { status: p.reception_status, label: p.reception_status === 'unknown' ? '일정 확인 필요' : receptionLabels[p.reception_status], badge: '', period: '일정 확인 필요', ongoing: false, remaining: null as number | null, closingSoon: false, rank: serverRank };
  if (!isApplicationSchedule(s) || s.evaluated_on !== today) {
    return { ...untrusted, label: '일정 재확인 필요', period: STALE_SCHEDULE_PERIOD };
  }
  const matchingDays = (date: string | null, days: number | null) => date === null ? days === null
    : days === (Date.parse(date) - Date.parse(s.evaluated_on)) / DAY_MS;
  const datesMatch = matchingDays(s.start_date, s.days_to_start) && matchingDays(s.end_date, s.days_to_end);
  const consistent = !datesMatch ? false : p.reception_status === 'before' ? s.days_to_start !== null && s.days_to_start > 0
    : p.reception_status === 'open' ? (s.days_to_start === null || s.days_to_start <= 0) && (s.is_ongoing || (s.days_to_end !== null && s.days_to_end >= 0))
    : p.reception_status === 'closed' ? s.days_to_end !== null && s.days_to_end < 0 : false;
  if (!consistent) return { ...untrusted, label: '일정 확인 필요', period: MISMATCH_SCHEDULE_PERIOD };
  const badge = p.reception_status === 'before' ? `시작 D-${s.days_to_start}`
    : p.reception_status === 'closed' ? '' : s.is_ongoing ? '상시 접수'
    : s.days_to_end === 0 ? '오늘 마감' : `마감 D-${s.days_to_end}`;
  const period = s.start_date && s.end_date ? `${s.start_date} ~ ${s.end_date}`
    : s.is_ongoing ? `${s.start_date ? s.start_date + '부터 · ' : ''}상시 접수`
    : s.end_date ? `${s.end_date}까지 (시작일 미확인)` : s.start_date ? `${s.start_date}부터 (종료일 미확인)` : '일정 확인 필요';
  return { status: p.reception_status, label: receptionLabels[p.reception_status], badge, period, ongoing: s.is_ongoing, remaining: s.days_to_end,
    closingSoon: s.closing_soon === true, rank: serverRank };
}

export function scheduledPolicies(policies: PolicyCheck[], today: string, filter: ScheduleFilter, sort: ScheduleSort) {
  const rows = policies.map(policy => ({ policy, schedule: scheduleView(policy, today) }));
  const selected = rows.filter(({ schedule: s }) => filter === 'all' || (filter === 'soon'
    ? s.closingSoon
    : filter === 'ongoing' ? s.status === 'open' && s.ongoing : s.status === filter));
  return selected.sort((a, b) => {
    if (sort === 'deadline') {
      const order = a.schedule.rank - b.schedule.rank;
      if (order) return order;
      // 순위 0(마감일 있는 접수 중)끼리는 마감이 가까운 순서다.
      if (a.schedule.rank === 0 && a.schedule.remaining !== null && b.schedule.remaining !== null
        && a.schedule.remaining !== b.schedule.remaining) return a.schedule.remaining - b.schedule.remaining;
    }
    return a.policy.policy_name.localeCompare(b.policy.policy_name, 'ko') || a.policy.policy_id.localeCompare(b.policy.policy_id);
  });
}
