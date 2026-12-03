import type { UserProfile } from '../api/types';
import { AGE_MAX } from './validate';

export const REGIONS = ['서울', '부산', '대구', '인천', '광주', '대전', '울산', '세종', '경기', '강원', '충북', '충남', '전북', '전남', '경북', '경남', '제주'] as const;

/** 목록에 보여 줄 시·도 정식 이름(데이터 nodes_region과 같은 이름). 서버로 보내는 값과 좁은 칸·태그는 위 줄임 이름을 쓴다 */
export const REGION_FULL_NAME: Record<(typeof REGIONS)[number], string> = {
  서울: '서울특별시', 부산: '부산광역시', 대구: '대구광역시', 인천: '인천광역시', 광주: '광주광역시', 대전: '대전광역시', 울산: '울산광역시',
  세종: '세종특별자치시', 경기: '경기도', 강원: '강원특별자치도', 충북: '충청북도', 충남: '충청남도', 전북: '전북특별자치도', 전남: '전라남도',
  경북: '경상북도', 경남: '경상남도', 제주: '제주특별자치도',
};

/** 월 단위 금액 표현. 연 소득 칸에 넣으면 단위가 틀리므로 소득으로 읽지 않는다. */
const MONTHLY_INCOME = /월급|월\s*소득|월\s*수입|한\s*달|매달|매월|월\s*\d/;

const REGION_ALIASES: Record<string, string[]> = {
  충북: ['충북', '충청북'], 충남: ['충남', '충청남'], 전북: ['전북', '전라북'], 전남: ['전남', '전라남'], 경북: ['경북', '경상북'], 경남: ['경남', '경상남'],
};

/**
 * 사용자가 말로 적은 나이·지역·소득을 찾아낸다. (예: "26살, 서울, 소득은 4000만원이야")
 * 확실히 읽히는 값만 돌려주고, 나머지는 비워 둔다.
 * awaitingField: AI가 되물은 항목에 대한 대답이면 그 항목 키. 이때는 '26'이나 '4000만 원'처럼
 * 단위·'소득' 같은 말이 빠진 대답도 그 항목 값으로 읽는다.
 */
export function parseProfile(text: string, awaitingField?: string | null): Partial<UserProfile> {
  const out: Partial<UserProfile> = {};

  const age = text.match(/(\d{1,3})\s*(?:살|세)/) ?? (awaitingField === 'age' ? text.match(/^\s*(\d{1,3})\s*$/) : null);
  if (age && Number(age[1]) <= AGE_MAX) out.age = Number(age[1]);

  for (const region of REGIONS) {
    const names = REGION_ALIASES[region] ?? [region];
    if (names.some((n) => text.includes(n))) { out.region = region; break; }
  }

  // 내 조건의 소득은 연 소득(만 원)이다. 월급·월 소득처럼 월 단위 금액은 연으로 바꿔 추측하지 않고 읽지 않는다 (#64).
  const money = text.replace(/,/g, '').match(/(\d+(?:\.\d+)?)\s*(억|천만|만)\s*원?/);
  if (money && !MONTHLY_INCOME.test(text) && (awaitingField === 'income' || /소득|연봉|수입|벌/.test(text))) {
    const n = Number(money[1]);
    out.income = Math.round(money[2] === '억' ? n * 10000 : money[2] === '천만' ? n * 1000 : n);
  }
  return out;
}

export const hasProfileInfo = (p: Partial<UserProfile>) => p.age != null || !!p.region || p.income != null;

// 조건만 알려 주는 답에 붙는 말. 값과 이 말들을 빼고 아무 글자도 남지 않아야 조건 답으로 본다.
// "서울 월세"·"26살 취업"처럼 낱말 하나만 남아도 새 질문이므로 허용치는 0이다 (#64).
const REPLY_VALUE = /(?:만\s*)?\d+(?:[.,]\d+)?\s*(?:살|세|억|천만|만)\s*원?/g;
// 시·도 뒤에 붙은 시·군·구(두 글자 이상 + 시/군/구, 예: 강남구·수원시)와 남부·북부 같은 권역도 지역 답의 일부로 본다(값은 시·도만).
// 두 글자 이상만 보는 것은 "서울 가구"의 '가구'를 구 이름으로 읽지 않기 위해서다. 뒤가 띄어쓰기·'에'·끝일 때만 이름으로 본다.
const REPLY_REGION_SUBAREA = String.raw`(?:\s*(?:[가-힣]{2,4}(?:시|군|구)|남부|북부|동부|서부)(?=\s|에|[^가-힣]|$)){0,2}`;
const REPLY_REGION = new RegExp(
  `(?:${REGIONS.flatMap((r) => REGION_ALIASES[r] ?? [r]).join('|')})(?:특별자치시|특별자치도|특별시|광역시|도|시)?${REPLY_REGION_SUBAREA}`, 'g');
// 한 글자 말(난·전·저·나 / 에·요·야·임)과 소득 낱말은 다른 낱말의 일부일 때 지우지 않는다(#197).
// 경계 없이 지우면 "26살 난임"(난+임)·"서울 저소득"(저+소득)의 정책 주제어가 통째로 사라져 조건 답으로 읽힌다.
// 난·전·저·나는 따로 떨어진 낱말일 때만, 에·요·야·임은 낱말 끝일 때만, 소득 낱말은 낱말 처음일 때만 지운다.
const REPLY_FILLER = /나이는?|(?<![가-힣])(?:연\s*소득은?|소득은?|연봉은?|월급은?|수입은?)|살고\s*있어요?|살아요?|사는|거주(?:해요|하고\s*있어요|중)?|자취(?:해요?|하고\s*있어요?|중)?|이에요|이예요|예요|에요|입니다|이구요|이구|이고|이며|이랑|하고|그리고|이야|이요|정도|쯤|나는|저는|제가|(?<![가-힣])(?:난|전|저|나)(?![가-힣])|에서|(?:에|요|야|임)(?![가-힣])/g;
// 서비스가 조건으로 쓰지 않는 자기소개(성별·학생·구직·재직·혼인 여부). 값으로 읽지 않고, 남는 글자로만 세지 않는다.
// "난 26살 여성이야"가 새 질문으로 검색돼 엉뚱한 정책이 나오던 문제(#64 후속). "여성청소년"처럼 붙은 말은 나머지가 남아 새 질문이다.
// 신혼부부·임산부·장애인·한부모·무주택·수급자·1인 가구는 정책 대상 자체라 넣지 않는다(버리면 앞 질문만 다시 보내 정보를 잃음).
const REPLY_UNUSED_SELF = /여성|남성|여자|남자|대학생|취업준비생|취준생|직장인|미혼|구직\s*중/g;
const REPLY_LEFTOVER_MAX = 0;

/**
 * "난 26살이야", "서울 살아요"처럼 나이·지역·소득만 알려 주는 답이면 읽은 값을, 새 질문이 섞여 있으면 null을 돌려준다.
 * 물음표가 있거나 값·조사를 빼고도 말이 남으면(예: "26살인데 청년월세 받을 수 있어?") 새 질문으로 본다.
 * 성별·학생·구직처럼 조건으로 쓰지 않는 자기소개와 시·군·구 이름은 함께 적어도 조건 답으로 본다(값은 버리고 지역은 시·도만).
 */
export function readProfileReply(text: string): Partial<UserProfile> | null {
  if (/[?？]/.test(text)) return null;
  const found = parseProfile(text);
  if (!hasProfileInfo(found)) return null;
  // 값·지역·자기소개는 빈칸으로 바꾼다. 그냥 지우면 "난26살이야"의 '난'이 뒤 말과 붙어 낱말 경계를 잃는다.
  const leftover = text.replace(REPLY_VALUE, ' ').replace(REPLY_REGION, ' ').replace(REPLY_UNUSED_SELF, ' ').replace(REPLY_FILLER, '').replace(/[^\p{L}\p{N}]/gu, '');
  return leftover.length <= REPLY_LEFTOVER_MAX ? found : null;
}

export function describeProfile(p: Partial<UserProfile>): string {
  return [
    p.age != null ? `${p.age}세` : null,
    p.region || null,
    p.income != null ? `연 ${p.income.toLocaleString('ko-KR')}만 원` : null,
    // #39: 0개월도 입력된 값이라 != null로 본다. 신청자 나이(세)와 섞이지 않게 '자녀'를 붙인다.
    p.child_age_months != null ? `자녀 ${p.child_age_months}개월` : null,
  ].filter(Boolean).join(' · ');
}
