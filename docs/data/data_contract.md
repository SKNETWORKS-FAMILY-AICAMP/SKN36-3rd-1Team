# SSOK — 최종 통합 데이터 계약서 (data_contract.md)

> **기준일시:** 2026-11-05 (KST)  
> **버전:** `v1.4.1` (2026-11-30 문서 정합. 이전 `v1.4.0`·`v1.3.0-final-contract`)  
> **개정 (2026-11-30, v1.4.1, 강민지 — 데이터·규칙 변경 없음, 문서를 실제 데이터에 맞춤):** ① `condition_id` 정규식이 실제 데이터(105건 중 38건이 `COND_HH_무주택세대`처럼 한글 포함)와 맞지 않아 `가-힣`를 허용하도록 고치고, 데이터에 없는 예시(`COND_INC_MEDIAN_50`, `COND_MRG_기혼`)를 실제 ID로 바꿨다(`data/README.md`·`data/handoff/data_contract.md`와 같은 기준). ② §2.1 필수 필드가 정제 레코드(`data/processed/*.jsonl`) 기준임을 적고, 릴리스 그래프 노드의 필수 필드(`database/neo4j/load_graph.py` `REQUIRED_NODE_STRING_FIELDS`)를 함께 적었다. ③ §4 출처 표기와 §6 조건 유형·연산자에 v1.4.0-candidate의 실제 값을 덧붙였다. 데이터 파일·기준값은 바꾸지 않았다.  
> **개정 (2026-11-29):** `chunk_id` 설명의 청크 수를 버전별로 나눠 적음(v1.3.2 인계본 557건·`CHK_` 0건, v1.4.0 릴리스 672건 중 `CHK_` 42건). 규칙 자체는 바꾸지 않음.  
> **정본:** 이 파일이 현재 데이터 계약의 정본이다. `data/handoff/data_contract.md`는 v1.3.2 인계 패키지에 포함돼 manifest 해시로 고정된 당시 사본이라 수정하지 않는다.  
> **개정 (2026-11-09~11-10, v1.4.0):** 정책 노드에 소득·가구 원문 확인 필드(`income_source_review` 등)와 신청 기간 필드(`application_start`·`application_end`·`application_is_ongoing`·`application_status_note`)를 추가하고, `chunk_id` 규칙에 `CHK_` 형식을 허용했다. 2026-11-29에는 내용 변경 없이 헤더 버전 표기만 본문에 맞췄다.  
> **개정 (2026-11-06):** `Policy.official_apply_url`을 선택(Nullable)으로 변경 — 신청 주소가 확인된 경우에만 값이 있다. `Document`의 `doc_type`·`law_article`·`effective_date`·`version` 등 선택 속성 명시. v1.3.2 데이터 자체는 변경 없음(기존 값은 모두 채워져 있어 호환).  
> **당사자:** 데이터 엔지니어링 파이프라인(생성) ↔ Neo4j Graph DB & Qdrant Vector DB(소비)  
> **목적:** 데이터 파이프라인과 다운스트림 데이터베이스(Graph/Vector) 간의 무결성, 필드 타입, 제약조건 및 생명주기를 규정하는 공식 법적/기술적 계약

---

## 1. 식별자(ID) 체계 및 상호 참조 계약

모든 식별자는 대소문자를 구분(Case-sensitive)하며, 시스템 전역에서 유일(Globally Unique)해야 합니다.

| 식별자 명칭 | 정규식 패턴 | 설명 및 예시 | 소유 및 참조 주체 |
|---|---|---|---|
| **`policy_id`** | `^POL_[A-Z0-9_]+$` | 프로젝트 전역 정책 기본 키 (PK)<br>예: `POL_001`, `POL_BOK_001`, `POL_GOV_001`, `POL_YC_001` | Neo4j `(:Policy)` PK, Qdrant Payload FK |
| **`official_id`** | `^[A-Za-z0-9_-]+$` | 원천 기관/공식 API의 원본 서비스 식별자<br>예: `161300000099`, `WLF00004656`, `20261103005400214707` | 원천 기관 대조 및 실시간 갱신용 |
| **`document_id`** | `^DOC_[A-Z0-9_]+$` | 공식 근거 문서 기본 키 (PK)<br>예: `DOC_LH_001`, `DOC_BOK_001`, `DOC_GOV_001`, `DOC_YC_001` | Neo4j `(:Document)` PK, Qdrant Payload FK |
| **`chunk_id`** | `^(DOC_[A-Za-z0-9_]+_(P[0-9]+_)?C[0-9]+|CHK_[A-Za-z0-9_]+)$` | Qdrant 벡터 검색용 청크 기본 키 (PK)<br>예: `DOC_LH_001_P01_C01`, `DOC_GOV_001_C01`<br>v1.3.2 인계본 557건은 모두 `DOC_…_C…` 형식(`CHK_` 0건). v1.4.0 릴리스는 672건 중 42건이 `CHK_DOC_STG_*` 형식 | Qdrant Payload 식별자, `point_id` = UUIDv5(`chunk_id`) |
| **`group_id`** | `^GRP_[A-Za-z0-9_]+$` | 복합 조건 그룹 기본 키 (PK)<br>예: `GRP_POL_001_ROOT`, `GRP_POL_001_AND_01` | Neo4j `(:ConditionGroup)` PK |
| **`condition_id`** | `^COND_[A-Za-z0-9_가-힣]+$` | 원자 자격 조건 기본 키 (PK)<br>예: `COND_AGE_19_39`, `COND_HH_무주택세대`, `COND_INC_중위소득_0_50_`<br>(v1.4.1) v1.4.0 릴리스 105건 중 38건이 한글을 포함한다 | Neo4j `(:EligibilityCondition)` PK |

---

## 2. 공통 필드 및 자료형 계약

### 2.1 필수 필드와 선택 필드 구분

> (v1.4.1) 아래 목록은 **정제 레코드**(`data/processed/policies.jsonl`·`documents.jsonl`·`chunks.jsonl`) 기준이다. 릴리스 그래프 노드(`data/releases/v1.4.0-candidate/neo4j/nodes_*.jsonl`)는 이 중 일부만 담는다. 그래프 적재 시 필수로 검사하는 필드는 `database/neo4j/load_graph.py`의 `REQUIRED_NODE_STRING_FIELDS`다. 예: `Policy`는 `policy_id`·`official_id`·`policy_name`·`source_type`·`category`·`agency`·`organization`·`region`·`eligibility`·`benefit`·`application_period`·`application_method`·`source_url`·`verification_status`·`collected_at`(+ 리스트 `life_stages`), `Document`는 `document_id`·`policy_id`·`title`·`source_type`·`source_url`·`local_raw_path`·`content_hash`·`verification_status`. 그래프 노드에는 `regions`·`requirements`·`required_documents`·`source_document_ids`·`reception_status`·Document `text`가 없다(본문은 Qdrant 청크에 있다).

- **정책(`Policy`):**
  - **필수(NOT NULL):** `policy_id`, `official_id`, `policy_name`, `source_type`, `category`, `agency`, `organization`, `regions`, `life_stages`, `eligibility_attributes`, `requirements`, `eligibility`, `benefit`, `application_period`, `application_method`, `required_documents`, `source_url`, `source_document_ids`, `verification_status`, `reception_status`, `collected_at`
  - **선택(Nullable):** `application_start`, `application_end`, `lastMdfcnDt`, `review_flags`, `official_apply_url`
    - `official_apply_url`: **실제 신청 주소가 확인된 경우에만 값이 있다.** 법령·서비스 안내(정부24·복지로 상세 등) 페이지만 있으면 `null`이며, 해당 주소는 `source_url`에 둔다. 소비 측(UI)은 값이 있을 때만 '신청하기'를 노출한다. (2026-11-06 개정)
  - **선택(원문 확인 결과, v1.4.0):** `income_source_review`, `household_source_review`는 v1.4.0 후보의 모든 정책에 있다. 값은 `not_specified`(공고에 별도 기준 명시 없음, 다시 묻지 않고 나머지 조건 확인. 제한 없음 확정은 아님), `specified`(원문 기준과 그래프 조건 일치), `needs_review`(기준이 있으나 구조화되지 않았거나 불명확), `not_reviewed`(정책별 원문 대조 안 함, 기존 조건 그대로 사용).
    - `income_source_note`, `household_source_note`: 원문에서 확인한 내용 (대조한 정책만).
    - `income_followup`, `household_followup`: `needs_review`일 때만 있다. `ask_user`는 사용자 정보를 더 받으면 판정 가능, `check_notice`는 공고 확인 안내.
    - `income_check_point`, `household_check_point`: `needs_review`일 때 공고에서 볼 항목. 링크는 `source_url`을 쓴다.
    - `application_start`, `application_end`: 공식 원문에 날짜가 분명할 때만 ISO 날짜(`YYYY-MM-DD`)로 넣는다. 종료일이 없으면 `application_end`는 비운다.
    - `application_is_ongoing`: 공식 원문에서 상시 접수가 확인된 경우에만 `true`. 미설정이면 확인되지 않은 것이며 `false`나 `null`을 넣지 않고 키를 생략한다. 종료일과 함께 쓰지 않는다. 이 값과 `application_start`·`application_end`는 판정 코드(checker)가 해석하며, pipeline은 checker의 판정 결과만 사용한다.
    - `application_status_note`: 날짜로 쓸 수 없는 신청 기간의 확인 내용. 후속 사업 안내나 종료일 미기재처럼 날짜와 함께 필요한 예외(`POL_002`, `POL_009`)에도 쓴다.
- **근거 문서(`Document`):**
  - **필수(NOT NULL):** `document_id`, `policy_id`, `title`, `source_type`, `source_url`, `local_raw_path`, `content_hash`, `text`, `verification_status`, `collected_at`
  - **선택(Nullable):** `published_at`, `effective_at`, `doc_type`, `law_article`, `effective_date`, `version`, `extracted_text_path`, `official_id`
    - `law_article`·`effective_date`·`version`은 법령·조례·공고에만 의미가 있어 서비스 안내·FAQ 문서는 `null`이다. (2026-11-06 개정, v1.4.0-candidate 신규 문서 속성)
- **벡터 청크(`Chunk`):**
  - **필수(NOT NULL):** `chunk_id`, `policy_id`, `document_id`, `policy_name`, `category`, `region`, `life_stages`, `section_title`, `text`, `source_url`, `verification_status`

---

## 3. Null 및 미확인(Unknown) 값 처리 원칙

1. **임의 추측 금지:**
   - 공식 문서나 원천 API에 명시되지 않은 조건(소득 상한, 자산 기준, 성별 등)은 `null` 또는 `미확인`으로 명시하며, 임의로 '조건 없음'이나 가상의 숫자로 채우지 않는다.
2. **0~0세 이상치 처리 계약:**
   - 원천 API에 연령이 `0~0세`로 기재된 경우:
     * 연령제한여부(`age_limit_yn`)가 'N'이면: `min_age: null, max_age: null, age_limit: false` (연령제한없음)
     * 연령제한여부가 'Y'이면: `min_age: null, max_age: null, age_limit: true, age_review_needed: true` (입력 오류 및 공고문 확인 대상)
3. **3값 논리(3-Valued Logic) 준수:**
   - 조건 평가 시 `TRUE`(충족), `FALSE`(미충족), `UNKNOWN`(원문 미기재로 심사 필요)의 3가지 상태를 엄격히 구분한다.

---

## 4. 원천 출처 정보 및 메타데이터 계약

1. **기관별 출처 표기 표준:**
   - `bokjiro_api`: 한국사회보장정보원 중앙부처복지서비스 API v2.2
   - `gov24_api`: 행정안전부 공공서비스(혜택) Open API
   - `youthcenter_api`: 국무조정실/한국고용정보원 온통청년 청년정책 API
   - `nhuf_html` / `lh_pdf`: 국토교통부 주택도시기금 포털 및 LH 한국토지주택공사 공고문
   - (v1.4.1) 위 표기는 설계 당시 표준이다. v1.4.0-candidate 실제 `source_type` 값은 정책 `api` 233 · `gov24_api` 7 · `html` 4 · `pdf/html` 2 · `html/api` 1 · `law_and_hometax` 1 · `youthcenter_api` 1, 문서 `api` 235 · `html` 11 · `gov24_api` 7 · `browser_text` 6 · `pdf` 5 · `law_text` 4 · `ordinance_text` 2 · `hwp` 1 · `hwpx` 1 · `youthcenter_api` 1이다(기관 구분은 `policy_id`·`document_id` 접두어로 한다). 데이터 동결 중이라 값은 바꾸지 않는다.
2. **로컬 원본 파일 보존 (`local_raw_path`):**
   - 모든 문서는 디스크 상의 원본 실재 파일(`data/raw/...`)을 1:1로 가리켜야 하며, 파일이 누락되어서는 안 된다.
3. **무결성 검증 (`content_hash`):**
   - 모든 문서 본문 텍스트는 SHA-256 해시값을 보유하여 원문 변조 여부를 상시 검증할 수 있어야 한다.

---

## 5. 생애단계(LifeStage) 분류 표준 계약

Neo4j 노드 레이블 및 Qdrant 필터 필드는 **`LifeStage`**로 단일화하며 다음 6대 표준 구간을 사용합니다:

| 생애단계 코드 | 표준 명칭 | 연령 정의 | 주요 판별 규칙 |
|---|---|---|---|
| `LIFESTAGE_영유아` | `영유아` | 만 0세 ~ 5세 | 취학 전 아동, 보육, 신생아, 첫만남이용권 등 |
| `LIFESTAGE_아동` | `아동` | 만 6세 ~ 12세 | 초등학생 연령, 아동수당, 방과후 돌봄 등 |
| `LIFESTAGE_청소년` | `청소년` | 만 13세 \~ 18세 (확장 9\~24세) | 중·고등학생 연령, 청소년기본법 지원 등 |
| `LIFESTAGE_청년` | `청년` | 만 19세 \~ 39세 | 청년기본법(19\~34) 및 지자체 청년조례(19\~39) |
| **`LIFESTAGE_중장년`** | **`중장년`** | **만 40세 ~ 64세** | **고용상 연령차별금지법, 고용노동부·통계청 중장년 일자리 기준** |
| `LIFESTAGE_노년` | `노년` | 만 65세 이상 | 노인복지법, 기초연금, 노인맞춤돌봄 등 |
| `unknown` | `unknown` | 미확정 | 원문 연령 근거 부재 시 임의 배정 금지 |

---

## 6. 자격 조건 자료형 및 비교 연산자 계약

`EligibilityCondition` 노드 및 `requirements` 객체에서 지원하는 공식 연산자 규격입니다.

> (v1.4.1) 아래 표는 설계 당시 규격이다. v1.4.0-candidate 그래프에 실제로 있는 값은 유형 `AGE` 36 · `SPECIAL_TARGET` 36 · `EMPLOYMENT` 11 · `HOUSING_HOUSEHOLD` 9 · `EDUCATION` 8 · `INCOME` 5, 연산자 `BETWEEN` 43 · `IN` 36 · `EQUAL` 9 · `LT` 8 · `IN_RANGE` 5 · `GTE` 3 · `LTE` 1이다. 제외 조건은 별도 연산자가 아니라 `NOT` 조건 그룹(`ConditionGroup.logic`)으로 표현한다. 판정 규칙은 `backend/eligibility/checker.py`가 정본이다.

| 조건 분류 | 비교 연산자 | 값 단위 | 예시 |
|---|---|---|---|
| **연령 (`AGE`)** | `>=`, `<=`, `BETWEEN` | 정수 (세) | `AGE BETWEEN 19 AND 34` |
| **소득 비율 (`INCOME_MEDIAN`)** | `<=`, `>` | 백분율 (%) | `INCOME_MEDIAN <= 50` |
| **소득 금액 (`INCOME_AMOUNT`)** | `<=`, `>` | 원 (KRW) | `INCOME_AMOUNT <= 50000000` |
| **혼인 상태 (`MARRIAGE`)** | `==`, `IN` | 코드/명칭 | `MARRIAGE IN ['기혼', '신혼부부']` |
| **취업 상태 (`EMPLOYMENT`)** | `==`, `IN` | 코드/명칭 | `EMPLOYMENT == '구직자·취업준비생'` |
| **주택 소유 (`HOUSING`)** | `==` | 상태명 | `HOUSING == '무주택자'` |
| **특수 자격 (`SPECIAL`)** | `==`, `IN` | 특수대상명 | `SPECIAL == '장애인'` |
| **배제 조건 (`EXCLUSION`)** | `NOT IN`, `!=` | 제외대상명 | `NOT IN ['타 디딤돌 대출 기수혜자']` |

---

## 7. 중복 정책 식별 및 병합 계약

1. **병합 기준:**
   - 서로 다른 기관(예: 복지로, 정부24, 온통청년)에서 수집되었더라도 소관 부처, 사업 목적, 지원 내용이 동일한 경우(예: 청년월세 한시 특별지원, 국민취업지원제도, 국민내일배움카드) 단일 `policy_id`로 통합한다.
   - 단, 단순 정책명의 유사성만으로는 병합하지 않으며 소관부처 및 지원대상 기준이 일치할 때만 병합한다.
2. **근거 문서 보존:**
   - 정책은 하나로 병합되더라도 각 기관의 원본 문서는 각각 고유한 `document_id`로 생성되어 `[:SUPPORTED_BY]` 관계로 다중 연결된다.
3. **매핑 추적성:**
   - 모든 병합 이력은 `data/metadata/id_mapping.csv` 및 `data/metadata/dedup_candidates.json`에 영구 보존된다.

