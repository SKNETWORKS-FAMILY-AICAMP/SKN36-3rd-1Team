import { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { askPolicy, usingSample } from './api/client';
import type { AskRequest, ChatTurnMessage, FollowUp, UserProfile } from './api/types';
import { CATEGORIES } from './config/categories';
import { infoField } from './config/infoFields';
import { DEMO_APPLY_NOTICE, FINAL_CHECK_NOTICE } from './config/notices';
import { HISTORY_MAX_ITEMS, QUESTION_MAX_LENGTH } from './config/request';
import { describeProfile, readProfileReply, REGION_FULL_NAME, REGIONS } from './lib/parseProfile';
import { planProfileReply } from './lib/profileReply';
import { askHref, lifeHref, mapHref, useRoute } from './lib/route';
import { readStoredTheme, THEME_KEY, type Theme } from './lib/theme';
import { recentPoliciesFromTurns } from './lib/recentPolicies';
import { AGE_MAX, checkAge, checkChildMonths } from './lib/validate';
import { PolicyScheduleList } from './components/PolicyScheduleList';
import { PolicyExplorer } from './components/PolicyExplorer';
import type { ConsultedCheck } from './lib/policyCompare';
import { Hero } from './components/Hero';
import { TurnView, type Turn } from './components/TurnView';
import { ErrorBoundary, RegionError } from './components/ErrorBoundary';
import { Logo } from './components/Logo';
import { BottomBar, JumpButtons, Toast, burst, type ToastAction, type ToastMessage } from './components/Floating';
import { useSavedPolicies } from './components/SavedPolicies';
import type { IconName } from './components/Icon';

// 관계 지도는 그 페이지를 열 때만 코드와 데이터를 내려받는다
const PolicyMap = lazy(() => import('./components/PolicyMap'));
const LifeTimeline = lazy(() => import('./components/LifeTimeline'));


/** 중복 요청 판단용 질문 키: 앞뒤 공백을 빼고 연속 공백을 하나로 줄인다 */
const pendingKey = (question: string) => question.trim().replace(/\r\n?/g, '\n').replace(/[^\S\n]+/g, ' ');

// 화면 동작 지연 시간(ms). 새 답변이 그려진 뒤 스크롤하고, 맨 위로 스크롤이 끝난 뒤 나이 칸에 포커스한다
const SCROLL_TO_NEW_TURN_MS = 80;
const SCROLL_TO_LATEST_TURN_MS = 60;
const TOAST_VISIBLE_MS = 2000;
const EMPTY_QUESTION_NOTICE = '질문을 입력해 주세요.';
// 버튼이 있는 알림은 누를 시간을 주려고 더 오래 보여 준다
const TOAST_ACTION_VISIBLE_MS = 5000;
const FOCUS_AFTER_SCROLL_TOP_MS = 400;
// 큰 검색창 아래 끝이 화면 맨 위에서 이만큼(px, 위쪽 메뉴 높이 정도) 위로 올라가면 아래 입력창을 보여 준다
const MINI_BAR_SHOW_OFFSET_PX = 70;

export default function App() {
  const route = useRoute();
  const onAskPage = route.page === 'ask';
  const reduceMotion = useMemo(() => matchMedia('(prefers-reduced-motion: reduce)').matches, []);
  const [theme, setTheme] = useState<Theme>(() => readStoredTheme());
  const [age, setAge] = useState('');
  const [region, setRegion] = useState('');
  const [income, setIncome] = useState<number | null>(null);
  const [conditionsOpen, setConditionsOpen] = useState(false);
  // #39: 자녀 월령(개월). 신청자 나이(age)와 따로 받는다. 확인하려는 자녀 한 명의 값이다.
  const [childMonths, setChildMonths] = useState('');
  const [turns, setTurns] = useState<Turn[]>([]);
  const [awaiting, setAwaiting] = useState<{ field: string; question: string; turnId: number } | null>(null);
  const [toast, setToast] = useState<ToastMessage | null>(null);
  // 정책 목록을 관심 정책 보기로 열었는지. 목록 칩과 저장 알림의 '관심 정책 보기'가 함께 쓴다
  const [explorerSaved, setExplorerSaved] = useState(false);
  const lastSaved = useSavedPolicies()?.lastSaved ?? null;
  const [miniOn, setMiniOn] = useState(false);

  const askBoxRef = useRef<HTMLDivElement>(null);
  const heroInputRef = useRef<HTMLInputElement>(null);
  const miniInputRef = useRef<HTMLInputElement>(null);
  const lastTurnRef = useRef<HTMLDivElement>(null);
  const nextId = useRef(1);
  const turnsRef = useRef<Turn[]>([]);

  // 잘못된 나이(음수, 120 초과, 소수 등)는 조건으로 보내지 않고 입력칸에 안내한다
  const ageCheck = checkAge(age);
  const ageError = ageCheck.ok ? null : ageCheck.message;
  // 잘못된 자녀 월령(음수, 소수, 문자)도 보내지 않고(null) 입력칸에 안내한다. 0개월은 그대로 보낸다
  const childCheck = checkChildMonths(childMonths);
  const childMonthsError = childCheck.ok ? null : childCheck.message;
  const childValue = childCheck.ok ? childCheck.value : null;
  const profile: UserProfile = useMemo(
    () => ({ age: ageCheck.ok ? ageCheck.value : null, region, income, child_age_months: childValue }),
    [ageCheck.ok, ageCheck.ok ? ageCheck.value : null, region, income, childValue],
  );

  useEffect(() => { turnsRef.current = turns; }, [turns]);

  // 테마: 기본은 라이트. 버튼으로 바꾼 값만 기억한다.
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem(THEME_KEY, theme); } catch { /* 저장 불가 환경은 무시 */ }
  }, [theme]);

  // 큰 검색창이 화면 위로 사라지면 아래 입력창을 보여 준다 (관계 지도 화면에는 검색창이 없어 숨긴다)
  useEffect(() => {
    const check = () => { const box = askBoxRef.current; setMiniOn(box ? box.getBoundingClientRect().bottom < MINI_BAR_SHOW_OFFSET_PX : false); };
    check();
    addEventListener('scroll', check, { passive: true });
    addEventListener('resize', check);
    return () => { removeEventListener('scroll', check); removeEventListener('resize', check); };
  }, [onAskPage]);
  useEffect(() => { document.body.classList.toggle('has-mini', miniOn); }, [miniOn]);

  // 화면을 바꾸면 맨 위에서 시작한다. 다른 화면에서 질문을 보내고 넘어온 경우엔 그 답변 위치로 간다
  const showLatestTurn = useRef(false);
  const explorerScroll = useRef<number | null>(null);
  useEffect(() => {
    if (onAskPage && showLatestTurn.current) {
      showLatestTurn.current = false;
      explorerScroll.current = null;
      const timer = setTimeout(() => lastTurnRef.current?.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' }), SCROLL_TO_NEW_TURN_MS);
      return () => clearTimeout(timer);
    } else if (onAskPage && explorerScroll.current !== null) {
      scrollTo({ top: explorerScroll.current, behavior: 'instant' });
      explorerScroll.current = null;
    } else {
      scrollTo({ top: 0 });
    }
  }, [route.page, onAskPage, reduceMotion]);

  // 새 대화가 생기면 그 위치로 스크롤
  useEffect(() => {
    if (!turns.length) return;
    const timer = setTimeout(() => lastTurnRef.current?.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' }), SCROLL_TO_LATEST_TURN_MS);
    return () => clearTimeout(timer);
  }, [turns.length, reduceMotion]);

  // 알림을 연달아 띄워도 앞 알림의 타이머가 새 알림을 일찍 끄지 않도록 타이머를 하나만 둔다
  const toastTimer = useRef<number>();
  const showToast = useCallback((text: string, icon: IconName = 'info', action?: ToastAction) => {
    setToast({ text, icon, action });
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), action ? TOAST_ACTION_VISIBLE_MS : TOAST_VISIBLE_MS);
  }, []);
  useEffect(() => () => window.clearTimeout(toastTimer.current), []);
  const showDemoApplyNotice = useCallback(() => showToast(DEMO_APPLY_NOTICE), [showToast]);
  // '내 조건' 버튼의 포커스 예약. 연달아 누르면 앞 예약을 지우고, 화면이 사라지면 남은 예약도 지운다
  const conditionFocusTimer = useRef<number>();
  useEffect(() => () => window.clearTimeout(conditionFocusTimer.current), []);

  // 관심 정책은 상담 답변 카드에서도 저장하지만 모아 보는 곳은 아래 정책 목록이라, 저장한 순간에 보는 곳으로 가는 버튼을 알려 준다
  const showSavedPolicies = useCallback(() => {
    setExplorerSaved(true);
    setToast(null);
    document.getElementById('policy-explorer')?.scrollIntoView({ block: 'start' });
  }, []);
  useEffect(() => {
    if (lastSaved) showToast('관심 정책에 저장했어요', 'star', { label: '관심 정책 보기', onClick: showSavedPolicies });
  }, [lastSaved, showToast, showSavedPolicies]);

  /** 앞선 대화를 계약 형식으로 만든다. 최근 HISTORY_MAX_ITEMS개만 보낸다. */
  const history = (list: Turn[]): ChatTurnMessage[] => list.flatMap((t): ChatTurnMessage[] => {
    if (t.kind === 'prompt') return [{ role: 'assistant', text: t.text }];
    const out: ChatTurnMessage[] = [{ role: 'user', text: t.question }];
    if (t.response?.answer) out.push({ role: 'assistant', text: t.response.answer });
    return out;
  }).slice(-HISTORY_MAX_ITEMS);

  // 답변을 기다리는 질문. 같은 질문이 연달아 눌려 요청이 두 번 나가지 않게 한다 (LLM 호출 비용)
  // 띄어쓰기만 다른 질문도 같은 질문으로 본다 (예: '청년  월세' / '청년 월세').
  const pending = useRef(new Set<string>());
  const isPending = useCallback((question: string) => pending.current.has(pendingKey(question)), []);

  const run = useCallback(async (id: number, request: AskRequest) => {
    pending.current.add(pendingKey(request.question));
    try {
      const response = await askPolicy(request);
      setTurns((list) => list.map((t) => (t.id === id && t.kind === 'qa' ? { ...t, state: 'done', response } : t)));
    } catch (err) {
      const message = err instanceof Error ? err.message : '일시적인 문제가 생겼어요. 잠시 후 다시 시도해 주세요.';
      setTurns((list) => list.map((t) => (t.id === id && t.kind === 'qa' ? { ...t, state: 'error', error: message } : t)));
    } finally {
      pending.current.delete(pendingKey(request.question));
    }
  }, []);

  const requests = useRef(new Map<number, AskRequest>());

  /** 조건 값을 화면의 '내 조건' 입력값에 반영한다. 조건 답과 조건 입력칸이 함께 쓴다. */
  const applyProfileState = useCallback((values: Partial<UserProfile>) => {
    if (values.age != null) setAge(String(values.age));
    if (values.region) setRegion(values.region);
    if (values.income != null) setIncome(values.income);
    // 자녀 월령(#39)은 '내 조건' 입력칸으로만 받는다. 조건 답·ask_info로 들어오는 경로가 아직 없어 여기서 다루지 않는다.
  }, []);

  const ask = useCallback((raw: string, origin: HTMLElement | null, next: UserProfile = profile, field: string | null = null, selectedPolicyId: string | null = null) => {
    let question = raw.trim();
    // 빈 질문·공백만 보낸 경우: 서버로 보내지 않고, 무엇을 하면 되는지 알려 준다
    if (!question) { showToast(EMPTY_QUESTION_NOTICE); return false; }

    // "난 26살이야"처럼 조건만 알려 주는 답은 새 질문으로 검색하지 않는다 (#64).
    // 내 조건에 넣고, 바로 앞 질문을 바뀐 조건으로 다시 보낸다 (조건 입력칸으로 답한 것과 같은 동작).
    // 앞 질문의 답변을 기다리는 중이면 내 조건도 바꾸지 않는다.
    const reply = field == null ? readProfileReply(question) : null;
    if (reply) {
      const previous = [...turnsRef.current].reverse().find((t) => t.kind === 'qa');
      const plan = planProfileReply(reply, previous?.kind === 'qa' ? previous.question : null, next, isPending);
      if (plan.kind === 'busy') { showToast('같은 질문의 답변을 기다리고 있어요'); return false; }
      applyProfileState(reply);
      if (plan.kind === 'store') {
        showToast(`내 조건에 넣었어요: ${describeProfile(reply)}. 궁금한 정책을 물어봐 주세요`);
        return true;
      }
      showToast(`${describeProfile(reply)} 조건으로 앞 질문을 다시 확인할게요`);
      ({ question, profile: next, field } = plan);
      if (previous?.kind === 'qa') selectedPolicyId = requests.current.get(previous.id)?.selected_policy_id ?? null;
    }
    if ([...question].length > QUESTION_MAX_LENGTH) {
      showToast(`질문은 ${QUESTION_MAX_LENGTH.toLocaleString('ko-KR')}자까지 입력할 수 있어요.`);
      return false;
    }
    if (isPending(question)) { showToast('같은 질문의 답변을 기다리고 있어요'); return false; }
    burst(origin, reduceMotion);

    const id = nextId.current++;
    const tags: { icon: IconName; text: string }[] = [];
    if (next.age != null) tags.push({ icon: 'cake', text: `${next.age}세` });
    if (next.region) tags.push({ icon: 'pin', text: next.region });
    if (next.income != null) tags.push({ icon: 'money', text: `연 ${next.income.toLocaleString('ko-KR')}만 원` });
    if (next.child_age_months != null) tags.push({ icon: 'bottle', text: `자녀 ${next.child_age_months}개월` });

    const request: AskRequest = { question, profile: next, history: history(turnsRef.current), awaiting_field: field, selected_policy_id: selectedPolicyId };
    requests.current.set(id, request);
    setTurns((list) => [...list, { id, kind: 'qa', question, tags, state: 'loading' }]);
    void run(id, request);
    setAwaiting(null);
    return true;
  }, [profile, reduceMotion, run, showToast, applyProfileState]);

  const retry = useCallback((id: number) => {
    const request = requests.current.get(id);
    if (!request || isPending(request.question)) return;
    setTurns((list) => list.map((t) => (t.id === id && t.kind === 'qa' ? { ...t, state: 'loading', error: undefined } : t)));
    void run(id, request);
  }, [isPending, run]);

  const followUp = (f: FollowUp, origin: HTMLElement, question: string, turnId: number) => {
    if (f.kind === 'question') { ask(f.text, origin); return; }
    if (f.field === 'age' || f.field === 'region' || f.field === 'income') {
      setAwaiting({ field: f.field, question, turnId });
    }
  };

  /** 생애주기·관계 지도의 '물어보기': 상담 화면으로 넘어가 질문을 보내고, 그 답변 위치를 보여 준다 */
  const askFromOtherPage = useCallback((question: string, policyId?: string) => {
    showLatestTurn.current = true;
    // 정책을 지정한 버튼(이 정책 물어보기·상담에서 물어보기)은 상담 화면의 정책 카드 버튼처럼 그 정책으로 검색을 좁힌다
    ask(question, null, undefined, null, policyId ?? null);
    location.hash = askHref;
  }, [ask]);

  /** 처음으로: 주소의 화면 표시(#)까지 지우고 새로 시작한다 */
  const restart = () => { window.history.replaceState(null, '', location.pathname + location.search); location.reload(); };

  // 상담에서 가장 최근에 나온 정책: 생애주기·관계 지도가 이어서 보여 준다
  const recent = useMemo(() => recentPoliciesFromTurns(turns), [turns]);
  const latestResponse = useMemo(() => [...turns].reverse().find(t => t.kind === 'qa' && t.state === 'done' && t.response), [turns]);
  // 정책 비교용: 정책마다 가장 최근 상담(예시 응답 제외)의 Checker 결과와 그때 입력한 조건. 새로 판정하지 않는다
  const consulted = useMemo(() => {
    const map = new Map<string, ConsultedCheck>();
    for (const t of [...turns].reverse()) {
      if (t.kind !== 'qa' || t.state !== 'done' || !t.response || t.response.is_sample) continue;
      for (const check of t.response.policy_checks) if (!map.has(check.policy_id)) map.set(check.policy_id, { check, tags: t.tags.map(tag => tag.text) });
    }
    return map;
  }, [turns]);

  // '더 알려 주실 정보' 입력 폼: 요청 버튼이 있는 그 답변 안, 버튼 바로 아래에 보여 준다(TurnView infoForm)
  const infoForm = awaiting && (
            <form key={awaiting.turnId + ":" + awaiting.field} className="conds-in" onSubmit={(event) => {
              event.preventDefault();
              const value = String(new FormData(event.currentTarget).get('condition') ?? '');
              if (!value) return;
              const { field, question } = awaiting;
              const numeric = Number(value);
              const next = { ...profile };
              if (field === 'age') {
                const parsedAge = checkAge(String(numeric));
                if (!parsedAge.ok || parsedAge.value == null) return;
                next.age = parsedAge.value;
              } else if (field === 'region') {
                next.region = value;
              } else {
                if (!Number.isFinite(numeric) || numeric < 0) return;
                next.income = numeric;
              }
              if (!ask(question, null, next, field, requests.current.get(awaiting.turnId)?.selected_policy_id)) return;
              applyProfileState(field === 'age' ? { age: next.age } : field === 'region' ? { region: next.region } : { income: next.income });
            }}>
              <label htmlFor="follow-up-condition">{infoField(awaiting.field).label}{awaiting.field === 'income' ? ' (만 원)' : ''}</label>
              {awaiting.field === 'region' ? (
                <select autoFocus required id="follow-up-condition" name="condition" defaultValue="">
                  <option value="">선택</option>
                  {REGIONS.map((value) => <option key={value} value={value}>{REGION_FULL_NAME[value]}</option>)}
                </select>
              ) : (
                <input autoFocus required id="follow-up-condition" name="condition" type="number" min={0}
                  max={awaiting.field === 'age' ? AGE_MAX : undefined} step={awaiting.field === 'age' ? 1 : 'any'} />
              )}
              <button type="submit" className="btn btn-p">다시 확인</button>
              <button type="button" className="btn btn-o" onClick={() => setAwaiting(null)}>나중에 입력</button>
              <p className="policy-condition-note">필요한 정보만 선택해서 입력해 주세요. 입력하지 않은 정보로 자격을 추정하지 않아요.</p>
            </form>
  );

  const profileText = describeProfile(profile);
  const condText = profileText ? `내 조건 · ${profileText}` : '내 조건 없음';

  return (
    <>
      <div className="util">
        <div className="wrap"><span className="dot" /><span className="ut">학습용 시연 화면이에요{usingSample && <> · <b>예시 응답</b>이 표시돼요</>}</span></div>
      </div>
      <header className="gnb">
        <div className="wrap">
          <a className="logo" href={askHref} aria-label="SSOK 홈"><Logo /></a>
          <nav className="tabs" aria-label="화면">
            {/* 좁은 화면에서는 로고가 가려지지 않게 '정책'을 줄여 보여 준다 */}
            <a href={askHref} aria-current={onAskPage ? 'page' : undefined}>맞춤 정책 찾기</a>
            <a href={lifeHref()} aria-current={route.page === 'life' ? 'page' : undefined}>생애주기</a>
            <a href={mapHref()} aria-current={route.page === 'map' ? 'page' : undefined}><span className="long">정책&nbsp;</span>관계 지도</a>
          </nav>
          <div className="right">
            <button className="ghost" type="button" onClick={restart}><span className="sp" aria-hidden="true">↺</span><span className="t">처음으로</span></button>
            <button className="ghost" type="button" aria-label="화면 테마 바꾸기" onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}><span className="sp" aria-hidden="true">◐</span><span className="t">테마</span></button>
          </div>
        </div>
      </header>

      {route.page !== 'ask' && (
        <ErrorBoundary resetKey={location.hash}>
          {route.page === 'map' && explorerScroll.current !== null && (
            <div className="wrap"><a className="btn btn-o" href={askHref}>← 보던 정책으로</a></div>
          )}
          <Suspense fallback={<section className="board"><div className="wrap map-msg" role="status">화면을 여는 중이에요…</div></section>}>
            {route.page === 'map'
              ? <PolicyMap policyId={route.policyId} recent={recent} reduceMotion={reduceMotion} onAsk={askFromOtherPage} />
              : <LifeTimeline stageName={route.stage} myAge={profile.age} onAsk={askFromOtherPage} recent={recent} />}
          </Suspense>
        </ErrorBoundary>
      )}
      <div hidden={!onAskPage}>
      <Hero age={age} ageError={ageError} region={region} income={income} onIncome={setIncome} onAge={setAge} onRegion={setRegion}
        childMonths={childMonths} childMonthsError={childMonthsError} onChildMonths={setChildMonths} categories={CATEGORIES} showCategories={turns.length === 0}
        onAsk={ask} askBoxRef={askBoxRef} inputRef={heroInputRef} reduceMotion={reduceMotion}
        conditionsOpen={conditionsOpen} onConditionsOpen={setConditionsOpen} />

      <section className="board" id="board" hidden={turns.length === 0}>
        <div className="wrap">
          <div className="board-h"><h2>상담 <span>결과</span></h2><p>답변마다 근거 출처를 함께 보여 드려요</p></div>
          {turns.map((t, i) => (
            <div className="consultation-turn" key={t.id} ref={i === turns.length - 1 ? lastTurnRef : undefined}>
              {/* 답변 한 건을 그리다 오류가 나도 다른 답변과 질문 입력은 계속 쓸 수 있게 한 건씩 감싼다 */}
              <ErrorBoundary resetKey={String(t.id)} fallback={<RegionError title="이 답변을 보여 드리지 못했어요" detail="응답 형식을 읽는 중에 문제가 생겼어요. 같은 질문을 다시 보내 주세요." />}>
                <TurnView turn={t} onFollowUp={(f, origin) => { if (t.kind === 'qa') followUp(f, origin, t.question, t.id); }} onRetry={retry} onDemoApply={showDemoApplyNotice} sampleMode={usingSample}
                  onAskPolicy={(question, origin, policyId) => { ask(question, origin, profile, null, policyId); }}
                  infoForm={awaiting?.turnId === t.id ? infoForm : undefined} />
              </ErrorBoundary>
            </div>
          ))}
        </div>
      </section>
      {/* 질문하러 온 사람이 상담 결과를 먼저 보도록 둘러보기·일정은 상담 결과 아래에 둔다.
          최근 상담 일정은 완료된 상담이 있을 때만 보여 준다(빈 안내만 있는 섹션을 줄인다). */}
      <ErrorBoundary resetKey={String(latestResponse?.id ?? 'none')} fallback={<RegionError title="정책 목록을 보여 드리지 못했어요" detail="목록 데이터를 읽는 중에 문제가 생겼어요. 위의 상담과 질문 입력은 그대로 쓸 수 있어요." section />}>
      {latestResponse?.kind === 'qa' && latestResponse.response && (
        <PolicyScheduleList onDemoApply={showDemoApplyNotice} response={latestResponse.response}
          onAsk={(question, origin, policyId) => { ask(question, origin, profile, null, policyId); }} />
      )}
      <PolicyExplorer onDemoApply={showDemoApplyNotice} response={latestResponse?.kind === 'qa' ? latestResponse.response ?? null : null}
        onOpenMap={() => { explorerScroll.current = window.scrollY; }}
        active={onAskPage}
        savedView={explorerSaved}
        onSavedView={setExplorerSaved}
        consulted={consulted}
        onAsk={(question, origin, policyId) => { ask(question, origin, profile, null, policyId); }} />
      </ErrorBoundary>
      </div>

      <footer><div className="wrap">SSOK · SKN36 3·4차 프로젝트 학습용 시연. {FINAL_CHECK_NOTICE}</div></footer>

      <BottomBar visible={onAskPage && miniOn} condText={condText} placeholder="이어서 물어보세요" inputRef={miniInputRef} onAsk={ask}
        onCondClick={() => {
          // 패널이 닫혀 있으면 입력칸이 hidden 안에 있어 포커스가 가지 않으므로 먼저 연다
          setConditionsOpen(true);
          scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
          window.clearTimeout(conditionFocusTimer.current);
          conditionFocusTimer.current = window.setTimeout(() => document.getElementById('age')?.focus(), FOCUS_AFTER_SCROLL_TOP_MS);
        }} />
      <JumpButtons reduceMotion={reduceMotion} watch={turns} />
      <Toast message={toast} />
    </>
  );
}
