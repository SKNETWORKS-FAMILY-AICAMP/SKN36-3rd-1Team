/**
 * 화면 ↔ 백엔드 질문 API 계약.
 *
 * PRD §8.1·D-07의 전달 항목(answer, citations, status, follow_up_question, error)과
 * 조건 확인 결과(충족·불일치·미확인, 이유, 부족 항목, 모집 상태)를 담는다.
 * 기준: docs/api/ask_contract.md(최신 버전, 2026-11-29 기준 v1.16). 필드별 도입 버전은 각 주석의 (v1.x) 표시를 본다.
 * 백엔드 backend/api/schemas.py와 필드 이름·값이 같다. 계약이 바뀌면 이 파일부터 맞춘다. JSON 필드는 snake_case.
 */

/** 사용자 조건. 실사용자 개인정보가 아니라 화면에서 입력한 선택 값이다. */
export interface UserProfile {
  age: number | null;
  region: string; // '' = 미입력. 시·도 약칭(서울, 경기 …)
  income: number | null; // 연 소득, 만 원 단위. 화면에는 표시만 하고 판정은 백엔드가 한다
  /**
   * 자녀 월령(개월), ask_contract v1.8(#39). 신청 여부를 확인하려는 자녀 한 명의 값이다.
   * 신청자 나이(age)와 별개이며 서로 바꿔 쓰지 않는다. null·생략 = 미입력, 0은 유효한 값이다.
   */
  child_age_months?: number | null;
}

export interface ChatTurnMessage {
  role: 'user' | 'assistant';
  text: string;
}

export interface AskRequest {
  selected_policy_id?: string | null;
  question: string;
  profile: UserProfile;
  /** 이어지는 대화를 위해 앞선 질문·답변을 함께 보낸다 (최근 HISTORY_MAX_ITEMS개까지). */
  history: ChatTurnMessage[];
  /**
   * AI가 되물은 항목에 대한 대답일 때 그 항목 키 (FollowUp.field: age, region, income).
   * 서버는 이 값으로 문장을 해석하지 않는다. 화면이 전용 입력칸에서 받은 값을 profile에 넣어 보낸다.
   */
  awaiting_field?: string | null;
}

/** PRD §2.1: 조건상 적합 / 추가 확인 필요 / 조건 불일치 */
export type ConditionStatus = 'eligible' | 'needs_check' | 'ineligible';

/** PRD §2.1: 접수 전 / 접수 중 / 마감 / 미확인 (조건 결과와 따로 반환) */
export type ReceptionStatus = 'before' | 'open' | 'closed' | 'unknown';

export interface ConditionResult {
  field: string; // 'age' | 'region' | 'income' …
  label: string; // 화면 표시 이름: 나이, 지역, 소득
  reason: string;
  status: ConditionStatus;
  /**
   * 사유 종류 코드(계약 v1.18 §8.3). 화면이 구분하는 사유(config/checkerReasons CHECKER_REASON_CODE)에만 값이 있다.
   * null·생략이면 옛 서버·예시 응답일 수 있어 화면은 사유 문장 비교로 판단한다(fallback).
   */
  reason_code?: string | null;
}

/** 정책 원문의 [문의처] 항목 하나. phone은 항상 깨끗한 전화번호 형식이 아닐 수 있다(예: "각 기관 120 센터"). */
export interface Contact {
  agency: string;
  phone: string | null;
  document_id?: string | null;
  chunk_id?: string | null;
  source_url?: string | null;
}

/** NOT 제외 조건 중 사용자가 실제로 걸린 사유 하나. #77 계약에서 자리만 예약, 값은 #78이 채운다(아직 항상 null). */
export interface ExclusionReason {
  field: string;
  label: string;
  reason: string;
}

/** 정책이 요구하는 공식 자격 기준 하나(값·단위·연도, "내 조건 판정"과는 분리). #77 계약에서 자리만 예약, 값은 #76-A가 채운다(아직 항상 null). */
export interface OfficialRequirement {
  label: string;
  value: string;
  document_id?: string | null;
  chunk_id?: string | null;
}

export interface SourceExcerpt {
  text: string;
  document_id: string;
  chunk_id: string;
  source_url: string;
}

/** [지원대상]·[선정기준] 원문 블록 발췌(#107). 검수된 공식 기준이나 개인 자격 확정으로 해석하지 않는다. */
export interface RequirementExcerpt extends SourceExcerpt {
  label: string;
}

export interface ApplicationSchedule {
  evaluated_on: string;
  start_date: string | null;
  end_date: string | null;
  is_ongoing: boolean;
  days_to_start: number | null;
  days_to_end: number | null;
  /** v1.13: 접수 중·상시 아님·마감까지 7일 이하. 서버(Checker)가 계산한다. */
  closing_soon?: boolean;
}

export interface PolicyCheck {
  required_documents?: SourceExcerpt[] | null;
  application_schedule?: ApplicationSchedule | null;
  /** v1.13: 마감순 정렬 순위(0 마감일 있는 접수 중, 1 예정, 2 상시 등 접수 중, 3 미확인, 4 마감). 서버가 계산한다. */
  deadline_rank?: number | null;
  policy_id: string;
  policy_name: string;
  agency: string;
  reception_status: ReceptionStatus;
  conditions: ConditionResult[];
  source_url: string;
  /** 신청 주소가 확인된 경우에만 값이 있다(null이면 '신청하기'를 숨긴다). */
  official_apply_url: string | null;
  /** 원문에 [문의처]가 없으면 null(빈 배열이 아니다). */
  contacts?: Contact[] | null;
  /** Checker가 확정한 제외 사유. 이 응답에서 확정된 사유가 없으면 null/생략. */
  exclusion_reasons?: ExclusionReason[] | null;
  /** 같은 정책의 지원대상·선정기준 원문 발췌가 있을 때만 제공. 없으면 null/생략. */
  requirement_excerpts?: RequirementExcerpt[] | null;
  /** 같은 정책의 채택 근거에서 확인한 공식 기준. 확인 가능한 기준이 없으면 null/생략. */
  official_requirements?: OfficialRequirement[] | null;
}

export interface PolicyListResponse {
  items: (Omit<PolicyCheck, 'conditions'> & { regions: string[]; categories: string[] })[];
  total: number;
  offset: number;
  limit: number;
  dataset_version: string;
  manifest_sha256: string;
  evaluated_on: string;
  source_kind: 'release_files';
  regions: string[];
  categories: string[];
}

export interface Citation {
  title: string;
  url: string;
  document_id?: string;
  page_number?: number | null;
}

/**
 * 답변 아래 추가 질문 버튼.
 * - question: 누르면 text를 그대로 질문으로 보낸다
 * - ask_info: 누르면 화면이 field 항목을 되묻고, 사용자의 대답을 다음 요청에 awaiting_field와 함께 보낸다
 * PRD의 follow_up_question(문장 하나)을 버튼 여러 개로 넓힌 형식이다.
 * 계약: ask_info의 field는 age, region, income 중 하나. 그 밖의 정보 요청은 답변 본문에서 안내한다.
 */
export interface FollowUp {
  kind: 'question' | 'ask_info';
  text: string;
  field?: string | null; // ask_info일 때: age | region | income
}

/** notice 종류(계약 v1.13). 화면은 문장 대신 이 값으로 안내를 알아본다. 예전 응답·예시 응답에는 없을 수 있다. */
export type NoticeCode = 'unknown_region' | 'condition_hold' | 'answer_aligned';

export interface Notice {
  kind: 'info' | 'warn';
  title: string;
  text: string;
  code?: NoticeCode | null;
}

/**
 * answered: 출처 검증을 통과한 답변 / info: 근거가 부족해 안내만
 * no_evidence: 근거 없음. 검색 결과가 없으면 서버 고정 문장이고, #180 이후로는 LLM이 no_evidence를 고르고
 *   직접 쓴 본문(인용 없음)을 돌려주기도 한다(backend/llm/generator.py). 어느 쪽이든 화면은 answer 대신 고정 안내(NO_EVIDENCE_GUIDE)를 쓴다.
 * 화면은 answered의 answer를 답변 본문으로, info의 answer는 안내 상자 아래 근거 설명으로 보여 준다 (lib/answerView.ts, TurnView).
 */
export type AnswerStatus = 'answered' | 'no_evidence' | 'info';

export interface AskResponse {
  status: AnswerStatus;
  answer: string; // 본문 속 [1], [2]는 citations 순번
  citations: Citation[];
  policy_checks: PolicyCheck[];
  follow_up_questions: FollowUp[];
  /** 공식 원문 수집·확인 시점 (PRD §7.1 최신성) */
  checked_at: string | null;
  notice?: Notice | null;
  /** 예시 응답(시연용 가상 데이터)인지. 화면에 '예시 응답'으로 표시한다. */
  is_sample: boolean;
}
