import { describe, expect, it } from 'vitest';
import { describeProfile, hasProfileInfo, parseProfile, readProfileReply } from './parseProfile';

describe('readProfileReply', () => {
  it('조건만 알려 주는 답은 읽은 값을 돌려준다', () => {
    expect(readProfileReply('난 26살이야')).toEqual({ age: 26 });
    expect(readProfileReply('저 26살이에요')).toEqual({ age: 26 });
    expect(readProfileReply('만 29세입니다')).toEqual({ age: 29 });
    expect(readProfileReply('서울 살아요')).toEqual({ region: '서울' });
    expect(readProfileReply('26살이고 경기도에 살아')).toEqual({ age: 26, region: '경기' });
    expect(readProfileReply('소득은 3000만원이야')).toEqual({ income: 3000 });
  });

  it('성별처럼 조건으로 쓰지 않는 자기소개가 붙어도 조건 답으로 본다 (성별은 값으로 읽지 않음)', () => {
    expect(readProfileReply('난 26살 여성이야')).toEqual({ age: 26 });
    expect(readProfileReply('26살 여자입니다')).toEqual({ age: 26 });
    expect(readProfileReply('저는 서울 사는 29살 남자예요')).toEqual({ age: 29, region: '서울' });
    expect(readProfileReply('남성이고 31세')).toEqual({ age: 31 });
    // 학생·구직·재직·혼인 같은 신분도 조건 칸이 없어 값으로 쓰지 않는다
    expect(readProfileReply('26살 대학생이야')).toEqual({ age: 26 });
    expect(readProfileReply('26살 취준생이야')).toEqual({ age: 26 });
    expect(readProfileReply('26살 취업준비생입니다')).toEqual({ age: 26 });
    expect(readProfileReply('26살 직장인이에요')).toEqual({ age: 26 });
    expect(readProfileReply('26살 미혼이야')).toEqual({ age: 26 });
    expect(readProfileReply('26살 구직중이야')).toEqual({ age: 26 });
    expect(readProfileReply('난 서울 사는 26살 취준생이야')).toEqual({ age: 26, region: '서울' });
  });

  it('흔한 말투(연 소득·나이는·이구·자취)도 조건 답으로 본다', () => {
    expect(readProfileReply('연 소득 3000만원')).toEqual({ income: 3000 });
    expect(readProfileReply('29세 경기도 거주 연소득 3000만원입니다')).toEqual({ age: 29, region: '경기', income: 3000 });
    expect(readProfileReply('나이 26살')).toEqual({ age: 26 });
    expect(readProfileReply('나이는 26살이야')).toEqual({ age: 26 });
    expect(readProfileReply('26살이구 여자야')).toEqual({ age: 26 });
    expect(readProfileReply('서울에서 자취해')).toEqual({ region: '서울' });
  });

  it('시·도 뒤의 시·군·구와 남부·북부는 지역 답의 일부로 본다 (값은 시·도만)', () => {
    expect(readProfileReply('서울 강남구 살아요')).toEqual({ region: '서울' });
    expect(readProfileReply('경기도 수원시에 살아')).toEqual({ region: '경기' });
    expect(readProfileReply('경기도 수원시 장안구 거주')).toEqual({ region: '경기' });
    expect(readProfileReply('경기 남부 살아요')).toEqual({ region: '경기' });
  });

  it('자기소개 말이 있어도 다른 낱말이 남으면 새 질문이다', () => {
    expect(readProfileReply('26살 여성 지원 알려줘')).toBeNull();
    expect(readProfileReply('여성청소년 26살')).toBeNull();
    expect(readProfileReply('26살 여자친구 선물')).toBeNull();
    expect(readProfileReply('26살 여성인데 받을 수 있어?')).toBeNull();
    expect(readProfileReply('26살 대학생 장학금')).toBeNull();
    expect(readProfileReply('서울 강남구 청년 월세')).toBeNull();
    expect(readProfileReply('연 소득 3000만원 이하 정책')).toBeNull();
  });

  it('자격과 바로 이어지는 신분은 버리지 않고 새 질문으로 둔다', () => {
    // 신혼부부·임산부·장애인·한부모·무주택·수급·1인 가구는 정책 대상 자체라 앞 질문만 다시 보내면 정보를 잃는다
    expect(readProfileReply('26살 신혼부부야')).toBeNull();
    expect(readProfileReply('26살 임산부예요')).toBeNull();
    expect(readProfileReply('26살 장애인이에요')).toBeNull();
    expect(readProfileReply('26살 한부모예요')).toBeNull();
    expect(readProfileReply('26살 무주택자예요')).toBeNull();
    expect(readProfileReply('26살 기초생활수급자야')).toBeNull();
    expect(readProfileReply('서울 1인가구야')).toBeNull();
    expect(readProfileReply('서울 가구')).toBeNull(); // '가구'를 시·군·구 이름으로 읽지 않는다
  });

  it('새 질문이 섞여 있으면 null', () => {
    expect(readProfileReply('26살인데 청년월세 받을 수 있어?')).toBeNull();
    expect(readProfileReply('26살 청년 지원 알려줘')).toBeNull();
    expect(readProfileReply('서울 청년 정책 알려줘')).toBeNull();
    expect(readProfileReply('전세 대출 알려줘')).toBeNull();
    // 지역·나이에 낱말 하나만 붙어도 새 질문이다
    expect(readProfileReply('서울 월세')).toBeNull();
    expect(readProfileReply('서울 전세')).toBeNull();
    expect(readProfileReply('부산 대출')).toBeNull();
    expect(readProfileReply('26살 취업')).toBeNull();
    expect(readProfileReply('청년 26살')).toBeNull();
  });

  it('한 글자 말·소득 낱말로 이루어진 정책 주제어는 지우지 않고 새 질문으로 둔다 (#197)', () => {
    // 난임 = 난+임, 저소득 = 저+소득. 경계 없이 지우면 남는 글자가 0이 돼 조건 답으로 읽혔다.
    expect(readProfileReply('26살 난임')).toBeNull();
    expect(readProfileReply('26살 난임이야')).toBeNull();
    expect(readProfileReply('인천 난임')).toBeNull();
    expect(readProfileReply('26살 저소득이야')).toBeNull();
    expect(readProfileReply('서울 저소득')).toBeNull();
    expect(readProfileReply('26살 임대')).toBeNull();
    expect(readProfileReply('26살 전세')).toBeNull();
  });

  it('한 글자 말이 따로 떨어져 있거나 값에 붙어 있으면 지금처럼 조건 답으로 본다', () => {
    expect(readProfileReply('난26살이야')).toEqual({ age: 26 });
    expect(readProfileReply('전 26살임')).toEqual({ age: 26 });
    expect(readProfileReply('나 서울에 살아')).toEqual({ region: '서울' });
    expect(readProfileReply('저는요 26살이요')).toEqual({ age: 26 });
    expect(readProfileReply('연소득 3000만원이야')).toEqual({ income: 3000 });
  });

  it('월 단위 금액은 연 소득으로 넣지 않는다', () => {
    expect(readProfileReply('월급 200만원이야')).toBeNull();
    expect(readProfileReply('26살이고 월급 200만원이야')).toEqual({ age: 26 }); // 나이만 넣고 월 금액은 버린다
  });

  it('조건이 없으면 null', () => {
    expect(readProfileReply('신청 서류는 뭐가 필요해요')).toBeNull();
    expect(readProfileReply('햄버거 먹고 싶어')).toBeNull();
    expect(readProfileReply('난 여성이야')).toBeNull(); // 성별만으로는 넣을 조건이 없다
  });
});

describe('parseProfile', () => {
  it('나이·지역·소득을 한 문장에서 읽는다', () => {
    expect(parseProfile('26살, 서울, 소득은 4000만원이야')).toEqual({ age: 26, region: '서울', income: 4000 });
  });

  it('여러 표현을 읽는다', () => {
    expect(parseProfile('만 29세 충청남도 살아요')).toEqual({ age: 29, region: '충남' });
    expect(parseProfile('연봉 3,500만 원 받아요').income).toBe(3500);
    expect(parseProfile('소득은 1.2억이에요').income).toBe(12000);
  });

  it('소득 관련 말이 없으면 금액을 소득으로 보지 않는다', () => {
    expect(parseProfile('보증금 3000만원 전세').income).toBeUndefined();
  });

  it('월 단위 금액은 연 소득으로 읽지 않는다', () => {
    expect(parseProfile('월급 200만원이야').income).toBeUndefined();
    expect(parseProfile('한 달에 200만원 벌어요').income).toBeUndefined();
    expect(parseProfile('월 소득 250만 원', 'income').income).toBeUndefined();
    expect(parseProfile('26살, 월급 200만원').age).toBe(26);
  });

  it('AI가 되물은 항목의 대답은 단위·소득 같은 말이 빠져도 읽는다', () => {
    expect(parseProfile('4000만 원', 'income').income).toBe(4000);
    expect(parseProfile('26', 'age').age).toBe(26);
    expect(parseProfile('26').age).toBeUndefined(); // 되묻지 않았으면 숫자만으로 나이를 정하지 않는다
    expect(parseProfile('보증금 3000만원', 'age').income).toBeUndefined();
  });

  it('범위를 넘는 나이는 버린다', () => {
    expect(parseProfile('200살').age).toBeUndefined();
  });

  it('아무 정보가 없으면 빈 결과', () => {
    const found = parseProfile('신청 서류는 뭐가 필요해요?');
    expect(found).toEqual({});
    expect(hasProfileInfo(found)).toBe(false);
  });

  it('조건 요약 문구', () => {
    expect(describeProfile({ age: 26, region: '서울', income: 4000 })).toBe('26세 · 서울 · 연 4,000만 원');
    expect(describeProfile({})).toBe('');
  });

  it('자녀 월령은 신청자 나이와 구분해 적고, 0개월도 빠뜨리지 않는다 (#39)', () => {
    expect(describeProfile({ age: 32, region: '전북', income: null, child_age_months: 10 })).toBe('32세 · 전북 · 자녀 10개월');
    expect(describeProfile({ age: null, region: '', income: null, child_age_months: 0 })).toBe('자녀 0개월');
    expect(describeProfile({ age: 2, region: '', income: null, child_age_months: null })).toBe('2세');
  });

  it('"N개월" 표현은 신청자 나이로 읽지 않는다 (#39)', () => {
    expect(parseProfile('아기가 10개월이에요').age).toBeUndefined();
    expect(readProfileReply('10개월이에요')).toBeNull();
  });
});
