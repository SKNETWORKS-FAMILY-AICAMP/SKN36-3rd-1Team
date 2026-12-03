import { useEffect, useId, useState, type ReactElement, type ReactNode } from 'react';
import type { AskResponse, Citation, ConditionResult, ConditionStatus, FollowUp, PolicyCheck } from '../api/types';
import { hasConfirmedAndFailureWithUnknown, hasOnlyAndGroups, isGroupRow, isUnjudgedOnly, matchesExclusion } from '../lib/conditionGroups';
import { Icon, type IconName } from './Icon';
import { MascotFace } from './Logo';
import { safeHttpUrl } from '../lib/validate';
import { lifeHref, mapHref, policyDetailHref } from '../lib/route';
import { useTheme } from '../lib/theme';
import { answerView, freshnessNote, sourceDetail } from '../lib/answerView';
import { LOADING_STAGES, policyQuestion } from '../config/request';
import { CHECKER_HOLD_REASONS, hasHoldReason, isMissingAgeReason } from '../config/checkerReasons';
import { SOURCE_LINK_LABEL } from '../config/notices';
import type { GraphIndex } from '../graph/graphModel';
import { NO_PERIOD_TEXT, RECEPTION_CLASS, scheduleView, scheduledPolicies } from '../lib/applicationSchedule';
import { useScheduleDay } from './ScheduleClock';
import { PolicyPersonalActions, useSavedPolicies } from './SavedPolicies';
import { policyLifeStages } from '../graph/lifeStages';

export type Turn =
  | { id: number; kind: 'qa'; question: string; tags: { icon: IconName; text: string }[]; state: 'loading' | 'done' | 'error'; response?: AskResponse; error?: string }
  | { id: number; kind: 'prompt'; text: string };

const CONDITION_LABEL: Record<ConditionStatus, [string, string]> = {
  eligible: ['b-ok', '조건상 적합'],
  needs_check: ['b-warn', '추가 확인 필요'],
  ineligible: ['b-bad', '조건 불일치'],
};

interface Props {
  turn: Turn;
  onFollowUp: (followUp: FollowUp, origin: HTMLElement) => void;
  onRetry: (id: number) => void;
  onDemoApply: () => void;
  /** 예시 응답 모드(백엔드 주소 없음)인지. 응답이 오기 전 표시와 시연 안내에 쓴다. */
  sampleMode: boolean;
  /** 정책 카드의 '이 정책 물어보기': 만든 질문을 상담 질문 흐름(App의 ask)으로 보낸다. */
  onAskPolicy?: (question: string, origin: HTMLElement, policyId?: string) => void;
  /** '더 알려 주실 정보' 버튼을 누르면 App이 만든 입력 폼. 요청 버튼 바로 아래에 보여 준다 */
  infoForm?: ReactNode;
}

export function TurnView({ turn, onFollowUp, onRetry, onDemoApply, sampleMode, onAskPolicy, infoForm }: Props) {
  if (turn.kind === 'prompt') {
    return (
      <div className="turn">
        <div className="acard">
          <BotHead sub="조건 확인" />
          <div className="abody"><AnswerText text={turn.text} /></div>
        </div>
      </div>
    );
  }

  const r = turn.response;
  return (
    <div className="turn">
      <div className="qrow"><div className="qb">{turn.question}</div></div>
      {turn.tags.length > 0 && (
        <div className="qtags">{turn.tags.map((t) => <span key={t.text}><Icon name={t.icon} className="ic" />{t.text}</span>)}</div>
      )}
      <div className={'acard' + (turn.state === 'loading' ? ' thinking' : '')}>
        <BotHead sub={turn.state === 'done' && r?.status !== 'no_evidence' ? '공식 원문 기반 답변' : ''} sample={r ? r.is_sample : sampleMode} />
        <div className="abody">
          {turn.state === 'loading' && <Loading />}
          {turn.state === 'error' && (
            <>
              <NoticeBox kind="bad" icon="warning" title="답변을 불러오지 못했어요"
                text={turn.error ?? '잠시 후 다시 시도해 주세요.'} />
              <button type="button" className="btn btn-p stag" style={{ marginTop: 12, animationDelay: '.12s' }} onClick={() => onRetry(turn.id)}>다시 시도</button>
            </>
          )}
          {turn.state === 'done' && r && <Answer r={r} onFollowUp={onFollowUp} onDemoApply={onDemoApply} onAskPolicy={onAskPolicy} infoForm={infoForm} />}
        </div>
      </div>
    </div>
  );
}

function BotHead({ sub, sample }: { sub: string; sample?: boolean }) {
  return (
    <div className="ahead">
      <span className="bot"><MascotFace /></span>
      <div><b>SSOK</b>{sub && <small>{sub}</small>}</div>
      {sample && <span className="badge b-warn">예시 응답</span>}
    </div>
  );
}

/** 기다린 시간에 따라 안내 문구를 바꾼다 (config/request의 LOADING_STAGES). */
function Loading() {
  const [stage, setStage] = useState(0);
  useEffect(() => {
    const timers = LOADING_STAGES.slice(1).map((s, i) => window.setTimeout(() => setStage(i + 1), s.after));
    return () => timers.forEach((t) => clearTimeout(t));
  }, []);
  return (
    <div className="loading" role="status">
      <div className="lt">{LOADING_STAGES[stage].text}<i /><i /><i /></div>
      {[92, 78, 60].map((w) => <div key={w} className="sk" style={{ width: `${w}%` }} />)}
    </div>
  );
}

/** 본문 속 [1] 표시를 출처 번호 위첨자로 바꾼다 (HTML을 넣지 않고 텍스트로만 그린다). */
function AnswerText({ text, sources }: { text: string; sources?: AskResponse['citations'] }) {
  return (
    <div className="answer">
      {text.split(/\n\s*\n/).filter((paragraph) => paragraph.trim()).map((paragraph, index) => (
        <p key={index}>
          {paragraph.split(/((?<!\*)\*\*(?!\*)[^*\r\n]+\*\*(?!\*))/).map((segment, index) => {
            const bold = index % 2 === 1;
            const content = (bold ? segment.slice(2, -2) : segment).split(/((?:\[\d+\])+)/).map((part, i) => {
            const citations = /^\[\d+\]/.test(part) ? part.match(/\d+/g) : null;
            if (!citations) return <span key={i}>{part}</span>;
            return (
              <sup key={i}>
                {citations.map((number, position) => {
                  const source = sources?.[Number(number) - 1];
                  const href = source ? safeHttpUrl(source.url) : null;
                  return (
                    <span key={position}>
                      {position > 0 && ', '}
                      {href && source ? (
                        <a href={href} target="_blank" rel="noopener noreferrer"
                          aria-label={`출처 ${number} 원문 보기 · ${source.title} (새 탭)`}>{number}</a>
                      ) : number}
                    </span>
                  );
                })}
              </sup>
            );
            });
            return bold ? <strong key={index}>{content}</strong> : <span key={index}>{content}</span>;
          })}
        </p>
      ))}
    </div>
  );
}

function Answer({ r, onFollowUp, onDemoApply, onAskPolicy, infoForm }: {
  r: AskResponse; onFollowUp: Props['onFollowUp']; onDemoApply: () => void; onAskPolicy?: Props['onAskPolicy']; infoForm?: ReactNode;
}) {
  const policyGroup = useId();
  const today = useScheduleDay();
  const [policyIndex, setPolicyIndex] = useState<GraphIndex | null>(null);
  const hasLivePolicies = !r.is_sample && r.policy_checks.length > 0;
  useEffect(() => {
    if (!hasLivePolicies) return;
    let active = true;
    import('../graph/loadGraph').then(({ loadGraphDataset }) => loadGraphDataset())
      .then(({ index }) => { if (active) setPolicyIndex(index); })
      .catch(() => { /* 그래프를 못 읽으면 정책 카드의 생애단계 칩(StageChips)만 그리지 않는다. 카드의 나머지 내용은 응답으로 그린다. */ });
    return () => { active = false; };
  }, [hasLivePolicies]);
  const view = answerView(r);
  const infoRequests = new Map<string, FollowUp>();
  const questions: FollowUp[] = [];
  for (const item of r.follow_up_questions) {
    if (item.kind === 'question') {
      questions.push(item);
    } else if (item.field && !infoRequests.has(item.field)) {
      infoRequests.set(item.field, item);
    }
  }
  const blocks: ReactElement[] = [];
  const answerText = view.answerText ?? (r.status === 'info' ? r.answer.trim() : '');
  // 본문이 없어도 빠진 정보는 모두 보여 준다(하나만 보여 주면 나머지 필요한 정보를 알 수 없다)
  const requestsToShow = [...infoRequests];
  if (answerText) blocks.push(<AnswerText key="a" text={answerText} sources={r.citations} />);
  if (requestsToShow.length > 0) {
    blocks.push(
      <Block key="info-requests" title="더 알려 주실 정보" icon="bulb">
        <div className="chips">
          {requestsToShow.map(([field, item]) => (
            <button key={field} type="button" className="chip" onClick={(event) => onFollowUp(item, event.currentTarget)}>
              {item.text}
            </button>
          ))}
        </div>
        {infoForm}
      </Block>,
    );
  }
  if (r.status === 'info' && view.guide) {
    blocks.push(
      <NoticeBox key="g" kind={view.warning ? 'warn' : 'info'}
        icon={view.warning ? 'search' : 'info'} title={view.guide.title}
        text={view.warning?.text ?? '공식 원문에서 추가로 확인해 주세요.'} />,
    );
  } else if (view.guide) {
    blocks.push(
      <NoticeBox key="g" kind={view.warning ? 'warn' : view.guide.kind}
        icon={view.warning || view.guide.kind === 'warn' ? 'search' : 'info'}
        title={view.guide.title} text={[view.guide.text, view.warning?.text].filter(Boolean).join('\n\n')} />,
    );
  } else if (view.warning) {
    blocks.push(<NoticeBox key="w" kind="warn" icon="search" title={view.warning.title} text={view.warning.text} />);
  }
  // 확인할 항목만 모은다. 개별 적합·불일치는 그룹 맥락 없이 정책 자격으로 읽힐 수 있어 여기에 올리지 않는다.
  const policyReasons = r.policy_checks
    .map((policy) => ({ policy, items: checkItems(policy.conditions, infoRequests), excluded: !policy.exclusion_reasons?.length && matchesExclusion(policy.conditions) }))
    .filter(({ items, excluded }) => items.length > 0 || excluded);
  if (policyReasons.length > 0) {
    blocks.push(
      <Block key="policy-reasons" title="정책별로 확인할 조건" icon="check">
        <ul className="check-items">
          {policyReasons.map(({ policy, items, excluded }) => (
            <li key={policy.policy_id}>
              <b>{policy.policy_name}</b>
              {excluded && <p className="exclusion-warn">{EXCLUSION_NOTICE}</p>}
              <ul>
                {items.map(({ label, details }) => (
                  <li key={label}>
                    <span className="k">{label}</span>
                    <span className="why">
                      {details.slice(0, VISIBLE_DETAILS).map((detail) => <span key={detail} className="detail">{detail}</span>)}
                      {details.length > VISIBLE_DETAILS && (
                        <details>
                          <summary>외 {details.length - VISIBLE_DETAILS}개 보기</summary>
                          <ul>{details.slice(VISIBLE_DETAILS).map((detail) => <li key={detail}>{detail}</li>)}</ul>
                        </details>
                      )}
                    </span>
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      </Block>,
    );
  }
  if (r.policy_checks.length > 0) {
    blocks.push(
      <Block key="policies" title={`관련 정책 ${r.policy_checks.length}개`} icon="check" tag={r.is_sample ? '시연용 가상 데이터' : undefined}>
        <div className="policy-list">
          {scheduledPolicies(r.policy_checks, today, 'all', 'deadline').map(({ policy, schedule }) => (
            <PolicyCard key={policy.policy_id} p={policy} period={schedule.period}
              stages={!r.is_sample && policyIndex ? policyLifeStages(policyIndex, policy.policy_id) : []}
              group={policyGroup} sample={r.is_sample} onDemoApply={onDemoApply} onAskPolicy={onAskPolicy} sources={r.citations} />
          ))}
        </div>
      </Block>,
    );
  }
  if (view.extraInfo) {
    blocks.push(<NoticeBox key="i" kind="info" icon="info" title={view.extraInfo.title} text={view.extraInfo.text} />);
  }
  if (r.citations.length > 0) {
    const sources = new Map<string | number, {
      href: ReturnType<typeof safeHttpUrl>;
      title: string;
      details: Set<string>;
    }>();
    r.citations.forEach((citation, index) => {
      const href = safeHttpUrl(citation.url);
      const key = href ?? index;
      const detail = sourceDetail(href, citation.page_number);
      const source = sources.get(key);
      if (source) {
        source.details.add(detail);
      } else {
        sources.set(key, { href, title: citation.title, details: new Set([detail]) });
      }
    });
    blocks.push(
      <Block key="src" title="근거 출처" icon="books">
        <div className="srcs">
          {[...sources].map(([key, { href, title, details }]) => {
            const inner = <><span><b>{title}</b><span>{[...details].join(' · ')}</span></span>{href && <span className="arr">↗</span>}</>;
            // 안전하지 않은 주소는 링크로 만들지 않고 제목만 보여 준다
            return href
              ? <a key={key} className="src" href={href} target="_blank" rel="noopener noreferrer">{inner}</a>
              : <div key={key} className="src">{inner}</div>;
          })}
        </div>
        <p className="fresh">{freshnessNote(r.checked_at, r.is_sample)}</p>
      </Block>,
    );
  }
  if (questions.length > 0) {
    blocks.push(
      <Block key="f" title="이것도 알려 주시면 더 정확해요" icon="bulb">
        <div className="chips">
          {questions.map((f, i) => <button key={`${i}-${f.text}`} type="button" className="chip" onClick={(e) => onFollowUp(f, e.currentTarget)}>{f.text}</button>)}
        </div>
      </Block>,
    );
  }
  return <>{blocks.map((b, i) => <div key={b.key} className="stag" style={{ animationDelay: `${i * 0.12}s` }}>{b}</div>)}</>;
}

function Block({ title, icon, tag, children }: { title: string; icon: IconName; tag?: string; children: ReactNode }) {
  return (
    <div className="blk">
      <h3><Icon name={icon} className="ic" />{title}{tag && <span className="tag">{tag}</span>}</h3>
      {children}
    </div>
  );
}

/**
 * 정책 카드의 생애단계 칩. 누르면 생애주기 화면의 그 단계로 간다.
 * 그래프 데이터는 필요할 때만 불러온다(상담 화면 첫 용량에 넣지 않음). 못 읽거나 연결된 단계가 없으면 아무것도 그리지 않는다.
 */
function StageChips({ stages }: { stages: string[] }) {
  if (stages.length === 0) return null;
  return (
    <div className="pstages" aria-label="생애단계">
      {stages.map((name) => <a key={name} className="stage-chip" href={lifeHref(name)} title={`생애주기에서 '${name}' 정책 보기`}>{name}</a>)}
    </div>
  );
}

const OFFICIAL_ELIGIBILITY_NOTICE = '신청 자격은 공식 원문에서 확인해 주세요.';
/** 제외(NOT) 그룹에 입력 정보가 해당할 때(lib/conditionGroups `matchesExclusion`). 어떤 조건인지는 원문에서 확인하게 한다. */
const EXCLUSION_NOTICE = '입력하신 정보가 이 정책의 지원 제외 대상 조건에 해당해요. 공식 원문의 제외 대상을 확인해 주세요.';
/**
 * Checker가 입력이 없어 보류한 사유인지(config/checkerReasons: reason_code 우선, 없으면 문장).
 * 위쪽 입력 버튼과 같은 요청이라 요약에서 반복하지 않는다. 지금은 나이만 해당한다.
 */
const MISSING_INPUT_CHECKS: Record<string, (condition: ConditionResult) => boolean> = { age: isMissingAgeReason };
/** 상단 요약에서 항목 하나에 바로 보여 줄 사유 수. 나머지는 '외 N개 보기'로 접는다. */
const VISIBLE_DETAILS = 2;

/** 정책 하나의 추가 확인 사유를 항목(label)별로 모은다. 일반 공고 안내·입력 요청·중복 사유는 뺀다. */
function checkItems(conditions: ConditionResult[], infoRequests: Map<string, FollowUp>) {
  const byLabel = new Map<string, Set<string>>();
  for (const condition of conditions) {
    if (condition.status !== 'needs_check' || isGroupRow(condition)) continue;
    if (infoRequests.has(condition.field) && MISSING_INPUT_CHECKS[condition.field]?.(condition)) continue;
    const detail = conditionReasonForDisplay(condition);
    if (detail === OFFICIAL_ELIGIBILITY_NOTICE) continue;
    const details = byLabel.get(condition.label) ?? new Set<string>();
    details.add(detail);
    byLabel.set(condition.label, details);
  }
  return Array.from(byLabel, ([label, details]) => ({ label, details: [...details] }));
}

/** 그룹 구조가 AND로만 확인된 정책만 개별 적합·불일치를 배지로 보여 준다(lib/conditionGroups). */
function conditionBadge(status: ConditionStatus, showVerdict: boolean): [string, string] {
  return showVerdict || status === 'needs_check' ? CONDITION_LABEL[status] : ['b-muted', '개별 비교'];
}

/**
 * Checker 사유를 화면 문장으로 바꾼다. 사유 종류는 reason_code로, 없으면 문장으로 알아본다(config/checkerReasons).
 * 내부 보류 사유는 지우고 공식 공고 확인 안내를 붙인다. 지울 문장은 코드가 있어도 문구로 찾는다
 * (문구가 바뀌어 못 지우면 원래 사유를 그대로 두고 안내만 붙인다).
 */
function conditionReasonForDisplay(condition: ConditionResult) {
  const { reason } = condition;
  if (isMissingAgeReason(condition)) return '만 나이를 알려 주세요.';
  if (!hasHoldReason(condition)) return reason;
  const detail = CHECKER_HOLD_REASONS.reduce((text, hold) => text.replace(hold, ''), reason).trim();
  return [detail, OFFICIAL_ELIGIBILITY_NOTICE].filter(Boolean).join(' ');
}

/**
 * Checker 조건 결과를 화면용으로 묶는다(정책 카드·정책 비교 공용).
 * 그룹 종합 결과 행은 빼고, 같은 소득 안내는 한 번만 남기며, AND 그룹만 있을 때만 적합/불일치 판정을 그대로 보여 준다.
 */
export function summarizeConditions(conditions: ConditionResult[]) {
  const unjudged = isUnjudgedOnly(conditions);
  const incomeNotices = new Set<string>();
  // 그룹 종합 결과 행(…해야 합니다(종합 결과))은 계산 과정이라 화면에서 뺀다.
  const displayedConditions = conditions.filter((condition) => {
    const { field, status, label, reason } = condition;
    if (isGroupRow(condition)) return false;
    if (field !== 'income' || status !== 'needs_check') return true;
    const key = JSON.stringify([label, reason]);
    if (incomeNotices.has(key)) return false;
    incomeNotices.add(key);
    return true;
  });
  const showVerdict = hasOnlyAndGroups(conditions);
  // UNKNOWN 하위 그룹만 보류된 단일 AND 정책은 Checker가 확정한 미충족 행을 원인으로 바로 보여 준다(#40).
  const confirmedFailure = !showVerdict && hasConfirmedAndFailureWithUnknown(conditions);
  const badgeFor = (status: ConditionStatus): [string, string] =>
    confirmedFailure && status === 'ineligible' ? CONDITION_LABEL.ineligible : conditionBadge(status, showVerdict);
  const hidesVerdict = !showVerdict && !confirmedFailure && displayedConditions.some(({ status }) => status !== 'needs_check');
  const labelsByBadge = new Map<string, { cls: string; labels: Set<string> }>();
  // 원인 항목이 요약 맨 앞에 오도록 미충족 행부터 넣는다.
  const ordered = confirmedFailure
    ? [...displayedConditions.filter(({ status }) => status === 'ineligible'), ...displayedConditions.filter(({ status }) => status !== 'ineligible')]
    : displayedConditions;
  for (const { status, label } of ordered) {
    const [cls, badge] = badgeFor(status);
    const entry = labelsByBadge.get(badge) ?? { cls, labels: new Set<string>() };
    entry.labels.add(label);
    labelsByBadge.set(badge, entry);
  }
  return { unjudged, displayedConditions, showVerdict, hidesVerdict, confirmedFailure, badgeFor, labelsByBadge, excluded: matchesExclusion(conditions) };
}

export function PolicyCard({ p, group, period, stages, sample, onDemoApply, onAskPolicy, sources = [], onOpenMap, askAsPrimary = false }: {
  p: PolicyCheck; group: string; period: string; stages: string[]; sample: boolean; onDemoApply: () => void;
  onAskPolicy?: Props['onAskPolicy'];
  sources?: Citation[];
  /** 관계 지도로 넘어가기 직전에 부른다(돌아올 스크롤 위치 저장용) */
  onOpenMap?: () => void;
  /** 정책 둘러보기 카드: '내 조건으로 확인하기'를 주 버튼으로 크게 보여 준다 */
  askAsPrimary?: boolean;
}) {
  const savedState = useSavedPolicies();
  const isSaved = !sample && !!savedState?.saved.some(s => s.policy_id === p.policy_id);
  const { unjudged, displayedConditions, hidesVerdict, confirmedFailure, badgeFor, labelsByBadge } = summarizeConditions(p.conditions);
  const failureCause = labelsByBadge.has(CONDITION_LABEL.ineligible[1]);
  // 조건 불일치(확정된 미충족·제외 사유)인 정책은 '신청하기'를 주 버튼으로 권하지 않고 보조 버튼으로 낮춘다
  const ineligible = failureCause || confirmedFailure || !!p.exclusion_reasons?.length;
  // 목록 카드는 '내 조건으로 확인하기'가 주 버튼이라 '신청하기'를 테두리 버튼으로 둔다(한 카드에 진한 버튼 1개)
  const applyButtonClass = 'btn ' + (ineligible || askAsPrimary ? 'btn-o' : 'btn-p');
  const schedule = scheduleView(p, useScheduleDay());
  const rcls = RECEPTION_CLASS[schedule.status];
  const rlabel = schedule.label;
  const sourceHref = safeHttpUrl(p.source_url);
  const applyHref = safeHttpUrl(p.official_apply_url);
  const theme = useTheme();
  const detailHref = sample ? null : policyDetailHref(p.policy_id, undefined, theme);
  // 공식 기준(#76)이 있으면 그것을, 없으면 지원대상·선정기준 원문 발췌(#107)를 같은 자리에 보여 준다.
  const requirementRows: { label: string; value: string; document_id?: string | null; chunk_id?: string | null; source_url?: string | null }[] =
    p.official_requirements?.length ? p.official_requirements
      : (p.requirement_excerpts ?? []).map(e => ({ label: e.label, value: e.text, document_id: e.document_id, chunk_id: e.chunk_id, source_url: e.source_url }));
  // '신청하기'는 신청 주소가 확인됐고 출처 주소와 다를 때만 보여 준다.
  // 예시 응답은 실제 주소가 없으므로 버튼 모양만 보여 주고 알림을 띄운다.
  const hasApplyLink = sample
    ? !!p.official_apply_url && p.official_apply_url !== p.source_url
    : !!applyHref && applyHref !== sourceHref;
  const canApply = hasApplyLink && !!p.application_schedule && schedule.status === 'open';
  return (
    <details className="pcard" name={group}>
      <summary className="ptop">
        <b>{isSaved && <span className="saved-mark" aria-label="관심 정책">★ </span>}{p.policy_name}</b>
        {schedule.badge && <span className="schedule-countdown">{schedule.badge}</span>}
        <span className={'badge ' + rcls}>{rlabel}{sample ? ' (예시)' : ''}</span>
      </summary>
      <div className="policy-meta">
        {p.agency && <small>{p.agency}</small>}
      </div>
      <StageChips stages={stages} />
      <ul className="rows">
        <li>
          <span className="k">신청 기간</span>
          {/* 제목 옆 배지와 같은 '일정 확인 필요'를 두 번 쓰지 않고, 어디서 확인할지만 안내한다 */}
          <span className="why">{!period || period === rlabel ? NO_PERIOD_TEXT : period}
            <PolicyPersonalActions policy={p} sample={sample} show="calendar" /></span>
        </li>
        <li><span className="k">담당 기관</span><span className="why">{p.agency || '공식 원문에서 확인해 주세요.'}</span></li>
        {!p.required_documents?.length && <li><span className="k">필요 서류</span><span className="why">이 카드에는 확인된 서류 목록이 제공되지 않았어요.
          {sourceHref && <> <a href={sourceHref} target="_blank" rel="noopener noreferrer">공식 원문에서 서류 확인 ↗</a></>}
        </span></li>}
        {p.required_documents?.map((doc, i) => <li key={`${doc.document_id}-${doc.chunk_id}-${i}`}><span className="k">필요 서류</span><span className="why source-excerpt">{doc.text}
          {safeHttpUrl(doc.source_url) && <> · <a href={safeHttpUrl(doc.source_url)!} target="_blank" rel="noopener noreferrer">서류 원문 ↗</a></>}
          <small> 제출 대상별 추가 서류·전체 목록은 공식 원문에서 확인해 주세요.</small></span></li>)}
        {/* phone은 항상 깨끗한 전화번호 형식이 아닐 수 있다(예: "각 기관 120 센터"). 원문 그대로 보여 준다. */}
        {p.contacts?.map((c, i) => {
          const href = safeHttpUrl(c.source_url);
          return (
          <li key={`${c.agency}-${i}`}>
            <span className="k">문의처</span>
            <span className="why">
              {c.agency}{c.phone ? ` · ${c.phone}` : ''}
              {href && <> · <a href={href} target="_blank" rel="noopener noreferrer">문의처 원문 ↗</a></>}
            </span>
          </li>
          );
        })}
      </ul>
      {askAsPrimary && !sample && onAskPolicy && (
        <div className="catalog-ask">
          <button type="button" className="btn btn-p" onClick={(event) => onAskPolicy(policyQuestion(p.policy_name), event.currentTarget, p.policy_id)}>
            내 조건으로 확인하기
          </button>
        </div>
      )}
      {!!requirementRows.length && <section className="policy-official" aria-label="공식 자격기준">
        <h4>공식 자격기준</h4><p className="policy-condition-note">원문의 일부를 보여 드려요. 전체 조건·적용 연도는 원문에서 확인해 주세요. 내 신청 자격을 확정한 결과는 아니에요.</p>
        <ul className="rows">{requirementRows.map((requirement, i) => {
          // 대표 원문으로 대체하면 다른 문서의 기준을 가리킬 수 있다. 동일 문서 ID의 출처만 연결한다.
          const source = requirement.document_id ? sources.find(s => s.document_id === requirement.document_id && safeHttpUrl(s.url)) : null;
          const href = safeHttpUrl(requirement.source_url) ?? (source ? safeHttpUrl(source.url) : null);
          return <li key={`${requirement.document_id ?? ''}-${requirement.chunk_id ?? ''}-${i}`}><span className="k">{requirement.label}</span>
            <span className="why source-excerpt">{requirement.value}{href ? <> · <a href={href} target="_blank" rel="noopener noreferrer">기준 원문 ↗</a></> : <small> · 해당 기준의 출처 링크는 제공되지 않았어요.</small>}</span></li>;
        })}</ul>
      </section>}
      {(unjudged || displayedConditions.length > 0) && <h4 className="policy-check-heading">내 조건 확인</h4>}
      {!!p.exclusion_reasons?.length && <ul className="policy-exclusions" aria-label="지원 제외 사유">{p.exclusion_reasons.map((reason, i) => <li key={`${reason.field}-${i}`}><b>{reason.label}</b> · {reason.reason}</li>)}</ul>}
      {unjudged ? (
        // 비교할 조건이 없다는 사유만 있으면 '추가 확인 필요' 대신 미판정 상태와 기준을 볼 곳만 안내한다.
        // 원문을 인용했어도 답변이 신청 방법만 다룰 수 있어, 답변에 기준이 있다고 가정하지 않는다.
        <div className="policy-condition-summary">
          <div><span className="badge b-muted">자동 판정 안 함</span></div>
          <p className="policy-condition-note">이 상담에서는 신청 자격을 자동으로 확인하지 않았어요. 자세한 자격 요건은 공식 원문에서 확인해 주세요.</p>
        </div>
      ) : displayedConditions.length > 0 && (
        <>
          <div className="policy-condition-summary">
            {/* 미충족 행이 없는 예외 응답에서도 종합 미충족은 알린다 */}
            {confirmedFailure && !failureCause && (
              <div><span className="badge b-bad">조건 불일치</span><span>확인된 필수 조건을 충족하지 않아요.</span></div>
            )}
            {Array.from(labelsByBadge, ([badge, { cls, labels }]) => (
              <div key={badge}>
                <span className={`badge ${cls}`}>{badge}</span>
                <span>{Array.from(labels).join(' · ')}
                  {confirmedFailure && badge === CONDITION_LABEL.ineligible[1] && ' — 확인된 필수 조건을 충족하지 않아요.'}</span>
              </div>
            ))}
            {!p.exclusion_reasons?.length && matchesExclusion(p.conditions) && <p className="exclusion-warn">{EXCLUSION_NOTICE}</p>}
            {hidesVerdict && (
              <p className="policy-condition-note">
                조건이 어떻게 결합되는지 확인되지 않았어요. 각 조건의 비교 결과만으로 신청 자격을 판단할 수 없어요.
              </p>
            )}
          </div>
          <details className="policy-reasons">
            <summary>판정 사유 자세히 보기</summary>
            <ul className="rows">
              {displayedConditions.map((c, i) => {
            const [cls, label] = badgeFor(c.status);
            return (
              // 같은 field의 조건이 여러 개 올 수 있어(계약 §4) 순번을 함께 key로 쓴다
              <li key={`${c.field}-${i}`} style={{ animationDelay: `${0.25 + i * 0.14}s` }}>
                <span className="k">{c.label}</span><span className="why">{conditionReasonForDisplay(c)}</span><span className={'badge ' + cls}>{label}</span>
              </li>
            );
              })}
            </ul>
          </details>
        </>
      )}
      <div className="pfoot">
        {/* 비교한 조건이 없는 카드에는 맞지 않는 안내라 숨긴다 */}
        {!unjudged && displayedConditions.length > 0 && <span className="note">조건 하나하나의 충족이 최종 자격을 뜻하지는 않아요</span>}
        {/* 주요 행동(신청·질문)을 앞에, 저장·지도·원문은 뒤에 둔다. 예시 정책은 질문·관계 지도로 연결하지 않는다 */}
        {canApply && (sample
          ? <button type="button" className={applyButtonClass} onClick={onDemoApply}>신청하기</button>
          : <a className={applyButtonClass} href={applyHref!} target="_blank" rel="noopener noreferrer">신청하기 ↗</a>)}
        {!askAsPrimary && !sample && onAskPolicy && (
          <button type="button" className="btn btn-o" onClick={(event) => onAskPolicy(policyQuestion(p.policy_name), event.currentTarget, p.policy_id)}>
            이 정책 물어보기
          </button>
        )}
        {/* Django 정책 상세(SSR). 예시 정책은 실제 데이터가 없어 연결하지 않는다. 상담 기록을 지키려고 새 탭으로 연다 */}
        {detailHref && <a className="btn btn-o" href={detailHref} target="_blank" rel="noopener noreferrer"
          aria-label={`${p.policy_name} 정책 상세보기 (새 탭)`}>정책 상세보기 ↗</a>}
        {!sample && <a className="btn btn-o" href={mapHref(p.policy_id)} onClick={(event) => {
          if (!event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) onOpenMap?.();
        }}>관계 지도</a>}
        {sourceHref && <a className="btn btn-o" href={sourceHref} target="_blank" rel="noopener noreferrer">{SOURCE_LINK_LABEL}</a>}
        <PolicyPersonalActions policy={p} sample={sample} show="save" />
      </div>
    </details>
  );
}

export function NoticeBox({ kind, icon, title, text }: { kind: 'info' | 'warn' | 'bad'; icon: IconName; title: string; text: string }) {
  return (
    <div className={'notice ' + kind} role={kind === 'bad' ? 'alert' : undefined}>
      <Icon name={icon} />
      <div><b>{title}</b><AnswerText text={text} /></div>
    </div>
  );
}
