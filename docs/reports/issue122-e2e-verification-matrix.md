# #122 최종 E2E 통합 검증표 (준비본)

2026-11-25 KST 작성. [#122](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/issues/122)의 검증 항목 9개를 ID로 나누고, **이미 확인한 증빙을 연결**하고, **남은 항목의 입력·기대 결과·증빙 기준**을 정리했다.

> 이번 PR에서 R3D 환경의 상담 API를 재검증해 아래 "현재 상태"에 반영했다. 전체 E2E 최종 판정은 관련 변경이 반영된 `dev`에서 §4 순서대로 다시 검증한 뒤 이 표의 "최종 판정" 칸에 적는다.
>
> **최종 판정은 [§15](#15-2026-11-28-kst--최종-재검증-dev-b5617b2) (2026-11-28, dev `b5617b2`)를 본다.** §2·§3의 상태 칸은 작성 당시 기록이라 그대로 두었다.

## 1. 기준

| 항목 | 값 |
| --- | --- |
| 기준 dev | `66321e7` (PR #119 병합). PR #119·#124 증빙의 기준 `6b4fdc9`와 비교하면 변경은 `docs/reports/issue107-r3d-verification.md`와 `tests/unit/test_application_schedule.py` 두 파일뿐이다. 서비스 코드는 같아서 기존 증빙을 그대로 연결했다. |
| 데이터 | `dataset_version=1.4.0-candidate`, 정책 **249개**, manifest SHA-256 `b31307223f7334ffb7588d55670318d07d36e3fc18a78f62e8c961fdad04f3da` |
| 복원 번들 | `rag-final-v140-r3-57d90f23308a.zip` (SHA-256 `cfa1001d…0e1a`). Qdrant B2 1,249·B3 1,338 Point, Neo4j 1,147노드·2,702관계 ([ISSUE105_R3_RUNBOOK](../development/ISSUE105_R3_RUNBOOK.md) 머리말·§5.12) |
| 판정 기호 | **PASS** 기대 결과와 일치 · **FAIL** 실행했고 불일치 · **BLOCKED** 선행 기능·환경 때문에 실행 불가 · **미실행** 실행 가능하지만 아직 안 함 · **기존 증빙** 이전 기록 인용(최종 회차에 재확인) |

### 기존 증빙 출처

| 약칭 | 문서 | 기준 커밋 |
| --- | --- | --- |
| R119 | [PR #119](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/119) · [issue107-r3d-verification.md](issue107-r3d-verification.md) | `6b4fdc9` + PR #119 |
| R121 | [PR #121](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/121) · [ssr120-merge-verification](../development/ssr120-merge-verification/) | PR #121 병합 전 통합본 |
| R124 | [issue120-122-django-ssr-followup.md](issue120-122-django-ssr-followup.md) (이 검증표와 같은 [PR #124](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/124)) | `6b4fdc9` |
| R123 | [issue75-browser-regression-20261125.md](issue75-browser-regression-20261125.md) · #75 브라우저 회귀 중간 검증표 (PR #123에서 이 PR로 옮김) | `e853282` |
| R125 | [PR #125](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/125) (열림) · K-패스 목록 검색 별칭(공백·붙임표 무시, 회귀 테스트 6건) | `dde7f31` |
| R112 | [PR #112](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/112) (열림) · 자녀 월령 Checker·Generator | `dabc7de` |

## 2. 선행 조건 상태

2026-11-25 GitHub 기준이다. 최종 검증 직전에 다시 확인한다.

| 선행 | 상태 | 최종 검증에 주는 영향 |
| --- | --- | --- |
| #105 최신 DB 번들 | 종료. r3d 독립 복원 PASS | 번들 기준은 확정. 2026-11-25에 FastAPI를 r3d verify DB에 붙여 상담 200 확인(E2E-01-3). 루트 `.env`는 옛 포트라 그대로는 503 |
| #102 품질 플래그 | 열림 | E2E-05-4 BLOCKED |
| #39 자녀 월령 | 열림, PR #112 리뷰 중 | E2E-04-3 BLOCKED |
| #76 공식 자격기준 | 열림 (#76-A 미구현) | `official_requirements`는 계약상 `null` 유지가 기대 결과 |
| #78 제외 사유 | 종료. Checker 로직만 구현, Pipeline·API 연결은 후속 (ask_contract §8.3) | `exclusion_reasons`는 API에서 `null`. 연결 작업 이슈 번호 확인 필요 |
| #103 K-패스·FAQ·세종 | 열림, PR #125 리뷰 중(목록 검색) | 데이터(명칭·FAQ 3건·세종 신청 주소 비움)는 R3D에 반영. 상담 검색·FAQ·세종 상담은 2026-11-25 확인(E2E-05-2·05-3·05-5) |
| #107 신청 일정 | 열림, 관련 PR #109·#110·#113·#118·#119 병합 | 일정 회귀 테스트·브라우저 증빙 있음 |
| #120 / PR #121 Django SSR | 종료·병합 | 1차 검증 R124. 실패 2건 후속 |
| #90 인천 연령 근거 | 열림 | E2E-05-5는 `needs_review` 유지가 기대 결과 |
| #116 새 clone 테스트 | 열림, PR #127 리뷰 중 | PR #127이 병합되면 E2E-09 기준은 "실패 0". 병합 전이면 기준 실패 목록을 먼저 고정 |

## 3. 검증표

### E2E-01 데이터 버전·정책 수·manifest 일치

| ID | 입력 | 기대 결과 | 증빙 기준 | 현재 상태 | 최종 판정 |
| --- | --- | --- | --- | --- | --- |
| 01-1 | `GET /api/policies` (필터 없음) | HTTP 200, 정책 249건, `dataset_version=1.4.0-candidate`, manifest가 §1 값과 같음 | 응답 JSON의 `total`·`dataset_version`·manifest 필드 발췌, 실행 커밋 | **기존 증빙** R119·R124 (HTTP 200, 249건, manifest 일치) | |
| 01-2 | 복원 번들 `--verify-only` (읽기 전용) | PASS, Qdrant B2 1,249·B3 1,338, Neo4j 1,147·2,702, 교차 검증 통과 | `--verify-only` 보고서 JSON의 결과·건수 | **기존 증빙** RUNBOOK §5.12 (r3d verify 환경). 팀 공유 환경은 미확인 | |
| 01-3 | 상담용 FastAPI가 실제로 연결한 Neo4j·Qdrant 주소·컬렉션 | 01-2와 같은 DB·컬렉션. 다른 DB(빈 기본 컨테이너 등)를 보지 않음 | `/health` 응답과 서버 시작 로그(비밀값 제외) | **PASS** (2026-11-25) r3d verify DB(Qdrant 56756·Neo4j 56787, alias `exp_b2_qwen3emb06b_v140_v1`)에 연결해 상담 11건 200. 루트 `.env`는 옛 포트(17687·16333)라 그대로 띄우면 503 → 아래 주의 참고. [issue122-r3d-ask-20261125.json](issue122-r3d-ask-20261125.json) | |

### E2E-02 실제 Neo4j/Qdrant 검색 → Checker → Pipeline → FastAPI

| ID | 입력 | 기대 결과 | 증빙 기준 | 현재 상태 | 최종 판정 |
| --- | --- | --- | --- | --- | --- |
| 02-1 | `POST /api/ask` 일반 상담 (가상 프로필, 질문 1건) | HTTP 200, `policy_checks` 1건 이상, 각 `policy_id`가 249개 목록에 있음 | 요청·응답 JSON (프로필은 가상값) | **PASS** (2026-11-25) 일반 상담 9건 모두 200, 정책 ID 모두 249개 목록 안. [issue122-r3d-ask-20261125.json](issue122-r3d-ask-20261125.json) | |
| 02-2 | `POST /api/ask` + `selected_policy_id=POL_YC_007` | HTTP 200, 첫 정책이 `POL_YC_007`, 다른 정책 혼입 없음 | 요청·응답 JSON | **PASS** (2026-11-25) R124와 같은 질문으로 200, `policy_checks`=`POL_YC_007` 1건, 근거 `DOC_YC_007`만. `POL_YC_065` 선택 상담도 같은 결과. R124의 503은 `.env` 주소 문제였다. [issue122-r3d-ask-20261125.json](issue122-r3d-ask-20261125.json) | |
| 02-3 | 02-1을 같은 입력으로 2회 | 검색·생성 각 1회 호출, 정책 ID 목록 동일 | 서버 로그 또는 단위 테스트 결과 | **기존 증빙** R119 (모의 검색·생성기로 각 1회 호출 확인). 실DB 반복은 미실행 | |

> **503 원인(2026-11-25 확인):** 루트 `.env`의 `NEO4J_URI`·`QDRANT_URL`이 이 PC에 없는 옛 포트(17687·16333)를 가리켰다. 코드 문제는 아니다. r3d verify DB 주소와 런북 §3의 인증 파일(`.cache\issue105-r3d\secrets\`, DPAPI)을 그 프로세스 환경 변수로만 넣고 `--env-file <루트 .env>`로 띄우면 연결된다(백엔드는 이미 있는 환경 변수를 덮어쓰지 않는다). 요청 본문에는 `history: []`가 필요하다(없으면 422). 아래 BLOCKED 중 연결만 기다리던 항목은 이 방법으로 다시 실행한다.

### E2E-03 LLM 답변·자격 판정·정책 ID·문서/청크 출처 정합성

| ID | 입력 | 기대 결과 | 증빙 기준 | 현재 상태 | 최종 판정 |
| --- | --- | --- | --- | --- | --- |
| 03-1 | 02-1·02-2 응답 | 답변의 인용 번호마다 `citations`에 같은 번호가 있고, 그 `policy_id`·`document_id`·`chunk_id`가 같은 정책의 문서·청크임 | 인용 번호 ↔ citation ↔ Neo4j `Policy-Document-Chunk` 대조표 | **PASS(문서 단위)** 11건 모두 인용 번호가 `citations` 범위 안이고, 근거 `document_id`가 릴리스 `nodes_document`에서 답한 정책의 문서다. `citations`에는 계약상 `chunk_id`가 없어 청크 단위 대조는 하지 않았다. [issue122-r3d-ask-20261125.json](issue122-r3d-ask-20261125.json) | |
| 03-2 | 같은 응답 | 카드의 판정(`eligible`·`ineligible`·`needs_check`)이 Checker 결과와 같고, 답변 문장이 판정과 반대로 말하지 않음 | 응답의 `policy_checks[].status` ↔ 답변 문장 발췌 | **BLOCKED** | |
| 03-3 | 같은 응답 | `source_url`·`retrieved_at`·`content_hash`가 manifest 원문 값과 같음 | citation 1건 이상 원문 파일 대조 | **BLOCKED** | |
| 03-4 | 화면 | React 카드의 정책명·출처 링크가 응답과 같음 | 브라우저 스크린샷 + 응답 JSON | **기존 증빙** R119 (공식 근거·추가 확인 필요 판정 반영 확인) | |

### E2E-04 exclusion_reasons · official_requirements · child_age_months

| ID | 입력 | 기대 결과 | 증빙 기준 | 현재 상태 | 최종 판정 |
| --- | --- | --- | --- | --- | --- |
| 04-1 | POL_005 74·75·76·80세 및 확정 제외 사유가 있는 정책 상담 | #135 이후 확정 사유는 Checker와 같다. POL_005 74세는 `needs_check`·`null`, 75세 이상은 `ineligible`·연령 제외 사유. 카드는 상세 사유 또는 기존 일반 경고를 표시 | 응답 JSON + 카드 스크린샷 | **FAIL** (2026-11-26 R3D 재실행: 74·75·80세 PASS, 76세는 Checker `ineligible`인데 본문이 "충족"이라 답함(2회 재현, MVP 범위 밖이라 우선순위 낮음). 청년 나이 상한 경계는 불일치 없음. 카드 스크린샷 미실행, 렌더링 회귀 PASS) | [#75 R3D 재실행](issue75-browser-regression-20261125.md#r3d-verify-db-재실행-2026-11-26-kst) |
| 04-2 | 공식 원문 기준이 있는 정책과 발췌만 있는 정책 상담·목록 | #133 이후 구조화 요건은 같은 정책의 채택 문서 인용과 연결. `null`이면 원문 발췌가 있을 때만 발췌로 표시. 값·단위·연도 유지, 개인 판정과 분리 | 응답 JSON + 카드 스크린샷 | **BLOCKED** (실제 API 503, 렌더링 회귀 PASS) | |
| 04-3 | POL_GOV_050, `child_age_months` = 10 / 24 / 25 / 생략 / -1·1.5·"a" | 연령 조건에서 10·24 → eligible, 25 → ineligible, 생략 → needs_check, 잘못된 값 → 422(값 미노출). 조건은 `COND_CHILD_AGE_LE_24M`(LTE 24) | 요청별 응답 JSON, 422 본문 | **BLOCKED** (PR #112 병합, FastAPI·React 요청 연결 대기) | |

> **24개월 경계:** #39 본문의 테스트 시나리오 2는 24개월을 `ineligible`(24개월 미포함)로 적었지만, 이는 교정 전 내용이다. 릴리스 데이터 `data/releases/v1.4.0-candidate/neo4j/relationships.jsonl`에서 POL_GOV_050은 `COND_CHILD_AGE_LE_24M`(LTE 24)을 쓴다. `data/metadata/data_corrections_v1.4.0.json`에는 전주시 조례의 '24개월 이하' 문구를 따른다는 근거와 "반석 확정 2026-11-20, #39 A안"이 기록돼 있다. PR #112도 같은 기준이다. 따라서 24개월의 기대 결과는 `eligible`이다. #39 본문의 시나리오 2만 갱신하면 된다.

### E2E-05 K-패스 별칭·FAQ·세종 정책·인천 연령 근거

| ID | 입력 | 기대 결과 | 증빙 기준 | 현재 상태 | 최종 판정 |
| --- | --- | --- | --- | --- | --- |
| 05-1 | 홈 목록 검색창에 PR #125의 6종 표기 | 6종 모두 `POL_STG_MOLIT_001` 표시 | 표기별 결과 스크린샷 또는 DOM 기록 | R123 FAIL(재현) → **R125에서 PASS** (PR 열림, 병합 후 재확인) | |
| 05-2 | 상담 질문에 같은 6종 표기 | 검색 결과·카드에 `POL_STG_MOLIT_001`, 정책명은 공식 명칭 | 응답 JSON | **PASS** (2026-11-25) "○○ 신청 방법 알려줘" 6종 모두 `POL_STG_MOLIT_001` 1건, 정책명 '모두의 카드(K-패스) (대중교통비 환급지원)'. 근거: 모두의카드 2종은 `DOC_STG_MOLIT_001_FAQ_2026`, K패스 계열 4종은 `DOC_STG_MOLIT_001_GOV24`. 상담 검색 별칭 표 없이도 찾았다. [issue122-r3d-ask-20261125.json](issue122-r3d-ask-20261125.json) | |
| 05-3 | #103의 FAQ 3건 관련 질문 | 추가된 FAQ 청크가 근거로 인용되거나, '제외'로 결정된 FAQ는 인용되지 않음 | FAQ별 반영 결과 기록 ↔ citation `chunk_id` | **PASS(문서 단위)** FAQ 3건은 데이터·R3D 번들에 반영돼 있다(`faq_review_notes`, 문서 노드 3개, 청크 25·19·13). 질문별 근거: 모두의 카드 한시 기간 → `DOC_STG_MOLIT_001_FAQ_2026`(2026-04-01~09-30), 2011년 이전 취업자 감면 → `DOC_STG_NTS_001_FAQ_2026`(불가), 서울 청년수당 공고 위치 → `DOC_STG_SEOUL_001_FAQ_2026`(청년몽땅정보통). 답변 내용이 FAQ 원문과 같다. 청크 단위 대조는 03-1과 같은 이유로 하지 않았다. [issue122-r3d-ask-20261125.json](issue122-r3d-ask-20261125.json) | |
| 05-4 | #102의 보류 누락 37개 중 예시 (POL_GOV_008·POL_GOV_011·POL_GOV_016·POL_005) | 해당 항목이 '확인 필요'로 표시되고 '충족'으로 보이지 않음 | 응답 JSON의 조건별 판정 | **BLOCKED** (#102 미반영) | |
| 05-5 | POL_YC_065 (세종 위원회) 목록·상세·상담 | 정책 유지, '신청하기' 버튼 없음, '위원회별 청년위원 모집 일정은 공식 공고 확인 필요' 안내 | 목록·상세 스크린샷 | 신청 버튼 미노출은 **기존 증빙** R119. 상담은 **일부 확인**. 선택 상담 HTTP 200, `official_apply_url=null`·`reception_status=unknown`·일정 없음. 답변은 "신청 방법은 공고문 참조, 모집 일정은 원문에 없어 확인되지 않음". 다만 "신청 URL은 세종시 홈페이지로 제시" 문장이 섞여 있어 신청 주소를 비운 의도와 다르게 읽힐 수 있다(팀 판단). [issue122-r3d-ask-20261125.json](issue122-r3d-ask-20261125.json) | |
| 05-6 | POL_STG_ICN_001 (인천 서구) 상담, 가상 나이 19·38·40 | #90 반영 전: 연령 조건 `needs_review`, 확정 판정 안 함. 반영 후: 근거 문서가 사업안내서이고 출처가 카드에 표시 | 응답 JSON + citation `document_id` | **미실행** (02 해결 필요) | |

### E2E-06 FastAPI GET /api/policies 및 POST /api/ask

| ID | 입력 | 기대 결과 | 증빙 기준 | 현재 상태 | 최종 판정 |
| --- | --- | --- | --- | --- | --- |
| 06-1 | `GET /api/policies` 필터·정렬 조합 (지역·분야·접수 상태, 마감 임박순·이름순) | HTTP 200, 필터가 전체 249건 기준으로 동작, 검색·LLM 호출 없음 | `tests/integration/test_policy_catalog_api.py` 결과 + 응답 샘플 1건 | **기존 증빙** R119 (16건 통과). R124에서는 이 테스트가 출력 없이 멈춰 중단 | |
| 06-2 | `POST /api/ask` 계약 필드 (`selected_policy_id`, `policy_checks[].application_schedule`·`required_documents`·`requirement_excerpts`·`contacts`) | ask_contract v1.5 §8.3 형식과 일치, 없는 값은 `null` | 응답 JSON ↔ 계약 문서 대조 | **일부 확인** `POL_YC_007` 응답의 `policy_checks` 필드 13개(`agency`·`application_schedule`·`conditions`·`contacts`·`exclusion_reasons`·`official_apply_url`·`official_requirements`·`policy_id`·`policy_name`·`reception_status`·`required_documents`·`requirement_excerpts`·`source_url`)가 모두 있다. 값 형식의 계약 대조는 **미실행** | |
| 06-3 | `POST /api/ask` 잘못된 요청 (필수값 누락·형식 오류) | 422, 입력값 미노출 | 응답 JSON | **미실행** | |

### E2E-07 Django SSR 정책 상세보기와 React 카드 새 탭

| ID | 입력 | 기대 결과 | 증빙 기준 | 현재 상태 | 최종 판정 |
| --- | --- | --- | --- | --- | --- |
| 07-1 | 홈 목록 `POL_YC_007` → 상세보기 | 새 탭 `/policies/POL_YC_007/`, `window.opener=null`, 정책명·출처 일치 | DOM 기록 + 스크린샷 | **기존 증빙** R124 PASS | |
| 07-2 | 07-1 후 상세 탭 닫기 | 원래 카드가 펼쳐진 상태 유지 | 복귀 후 열린 `details` 수 | **R124 FAIL** (홈·관심 정책 두 경로) | |
| 07-3 | 실제 상담 카드 → 상세보기 → 복귀 | 상세 정책 = 카드 정책, 질문·답변·선택 정책이 이동 전후 같음 | 이동 전후 상태 비교 | R119 기존 상담 유지 확인. 질문·답변·선택 정책별 비교는 **BLOCKED** (02-2) | |
| 07-4 | 관심 정책·비교 화면 → 상세 | 관심: 저장·탭 유지. 비교: React 모달(Django 링크 추가는 팀 결정) | DOM 기록 | **기존 증빙** R124 PASS | |
| 07-5 | 일정 카드 → 상세 | 같은 정책 상세가 새 탭으로 열림 | DOM 기록 | **미실행** (R124) | |
| 07-6 | `python web_ssr/manage.py test policies --settings=config.settings_test` | 41건 통과 | 테스트 출력 | **기존 증빙** R119·R124 PASS | |

### E2E-08 404/503 · 누락 데이터 · 오래된 일정 · JS 비활성화 · 모바일

| ID | 입력 | 기대 결과 | 증빙 기준 | 현재 상태 | 최종 판정 |
| --- | --- | --- | --- | --- | --- |
| 08-1 | 없는 정책 `/policies/POL_QA_NO_SUCH_POLICY_122/` | 404, '정책을 찾을 수 없어요', 복귀 링크 동작 | HTTP 상태 + 스크린샷 | **기존 증빙** R124 PASS | |
| 08-2 | 형식이 틀린 ID `/policies/pol_yc_007/`, `DEBUG=false` | 404, 내부 URL 패턴 미노출 | HTTP 상태 + 스크린샷 | `DEBUG=true`만 확인(R124). 운영 설정은 **미실행** | |
| 08-3 | Django 상위 API 중단 | 503, '정책 정보를 잠시 불러올 수 없어요', 내부 포트·예외 미노출. 복구 후 같은 URL 재시도 시 200 | HTTP 상태 + 스크린샷 | 503 화면 **기존 증빙** R124 PASS. 복구 후 재시도는 **미실행** | |
| 08-4 | FastAPI 검색 DB 중단 후 `POST /api/ask` · 릴리스 파일 손상 후 `GET /api/policies` | 503 `SEARCH_BACKEND_UNAVAILABLE` · 503 `POLICY_CATALOG_UNAVAILABLE`. 이전 캐시를 최신처럼 반환하지 않음 | 응답 JSON | 503 `SEARCH_BACKEND_UNAVAILABLE`은 R124에서 의도치 않게 재현. 의도된 장애 시험은 **미실행** | |
| 08-5 | 신청 일정 누락·충돌 정책 (기금대출 4건 등) | '일정 확인 필요', D-day·캘린더 버튼 없음 | 목록 스크린샷 | **기존 증빙** R119 (기금대출 4건 일정 미확인) | |
| 08-6 | KST 자정 전후, 탭 복귀, 저장 정책 재열람 | 접수 상태·D-day가 현재 날짜로 갱신됨 | 단위 테스트 + 브라우저 기록 | 단위 테스트 **기존 증빙** R119 (KST 자정 전후 4건). 브라우저의 자정 경과·탭 복귀는 **미실행** | |
| 08-7 | JS 비활성화로 `POL_STG_MOLIT_002` 상세 | 정책명·기관·신청 기간·제출서류·원문 링크가 HTML에 있음, 추가 요청 0건 | 응답 HTML 발췌 + 스크린샷 | **기존 증빙** R124 PASS | |
| 08-8 | 320·390px React·Django, 다크 모드 | 가로 넘침 0, 링크 높이 44px 이상. Django 다크 모드는 팀 결정에 따름 | 스크린샷 + 측정값 | 반응형 **기존 증빙** R121·R124 PASS. React 다크 R119 PASS. Django 다크 **R124 FAIL** (수용 기준 미정) | |

### E2E-09 기존 회귀 실패(#116)와 신규 실패 구분

| ID | 입력 | 기대 결과 | 증빙 기준 | 현재 상태 | 최종 판정 |
| --- | --- | --- | --- | --- | --- |
| 09-1 | 새 worktree, `.env` 없음, `python -m pytest tests/unit -q -rf` | PR #127 병합 후: **실패 0**. skip은 사유가 붙은 것만(`NOT_APPLICABLE` 데이터셋·r2 릴리스 가드, `NOT_RUN` 로컬 B2·B3 덤프 없음 등) | 테스트 출력 + skip 사유 목록 | PR #127 브랜치(7341f45, `data/raw` 없음) 기준 1943 passed, 80 skipped, 실패 0. contacts 경계 테스트(DOC_GOV_029·048)는 커밋된 본문을 읽어 skip 없이 실행. 병합 전 dev(66321e7)는 55 failed + 20 errors(subtest 실패 포함 64개 테스트) | |
| 09-2 | 같은 worktree, `LIFEPOLICY_DATASET_DIR=data/handoff`, `tests/README.md` 2번 명령(v1.3.2 legacy 파일 10개) | 09-1에서 건너뛴 v1.3.2 테스트가 통과. **실패 0** | 테스트 출력 | PR #127 브랜치(7341f45) 기준 239 passed, 2 skipped, 실패 0. 병합 전 dev는 2 failed(v1.4.0 기대값 테스트) | |
| 09-3 | `cd frontend && npm test` · `npm run build` | React 테스트 전부 통과(R119 기준 174건), 타입 검사·빌드 통과 | 테스트 출력 | **기존 증빙** R119·R125 PASS | |

### #40 UNKNOWN 부분 판정의 실제 React 표시 (2026-11-27 KST)

최신 `origin/dev` `48a9828b583e49e9aa327bcc7c9f21df0cc5fbbe`와 동일한 제품 코드에서 Chrome React :18305 및 FastAPI :18304를 사용했다. R3D verify B2 alias `exp_b2_qwen3emb06b_v140_v1`, 릴리스 manifest SHA-256 `b31307223f7334ffb7588d55670318d07d36e3fc18a78f62e8c961fdad04f3da` 기준이다. [PR #131](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/131)의 두 정책과 세 연령 조합을 재사용했다. React 요청은 가상 나이·서울·소득 공란·대화 이력 없음이며 월령 필드는 전송하지 않았다. 질문은 카드가 생성한 ‘[정책명] 지원 대상이랑 신청 방법, 필요한 서류 알려줘’다.

세 시나리오를 두 번씩 제출해 **HTTP 200 6/6, 실제 응답 6/6, 502 0/6**을 확인했다. 별도 읽기 전용 실행에서 같은 질문·정책 필터 및 정규화한 프로필로 Checker 반환을 대조했다.

| 시나리오 | Checker / API | 답변 및 카드 | #40 화면 판정 |
| --- | --- | --- | --- |
| `POL_GOV_042` 발달재활서비스 지원(시자체) · 30세 | 나이와 종합 `ineligible`, 소득 `needs_check` | 두 답변 모두 30세는 연령 범위 밖이라고 안내. 카드의 펼친 사유도 같은 나이 미충족을 표시했다. 카드 요약에는 ‘추가 확인 필요’, ‘개별 비교’ 및 조건 결합을 알 수 없다는 안내만 표시돼 10세 보류 사례와 구분되지 않았다. | **FAIL · 카드 요약** |
| `POL_GOV_042` · 10세 | 나이 `eligible`, 종합·소득 `needs_check` | 두 답변 모두 소득 추가 확인을 안내하고 종합 적격을 확정하지 않았다. 카드 상세 사유는 나이 범위 포함을 표시했고 요약은 추가 확인을 표시했다. | **PASS** |
| `POL_GOV_039` 외국인 주민 긴급 지원 · 30세 | 나이 `eligible`, 종합·소득 `needs_check` | 본문은 수원시 거주 요건 등을 안내하고 개인 자격을 확정하지 않았다. 카드도 거주지·소득 등을 추가 확인 대상으로 표시했다. | **PASS** |

응답 카드의 ‘원문 보기’ href 6/6이 API의 `source_url`과 일치했다. 답변 인용 17/17은 같은 정책의 검색 문서 `DOC_GOV_042` 또는 `DOC_GOV_039`였고 React가 같은 href를 렌더링했다. 외부 도착 페이지와 정책 수치의 최신성은 이번 범위에서 미검증이다.

[첫 브라우저 실행](assets/issue40-48a9828/first-browser.json) · [재실행과 DOM](assets/issue40-48a9828/browser.json) · [Checker 대조](assets/issue40-48a9828/checker.json) · [30세 확정 미충족 화면](assets/issue40-48a9828/gov042-30.png) · [10세 확인 보류 화면](assets/issue40-48a9828/gov042-10.png)

**재현.** [기동 명령](#재현-명령)에 따라 목록과 상담을 실행한다. 각 새 Chrome 탭에서 나이와 서울을 입력한 뒤 정책 이름을 검색하고 카드를 펼쳐 ‘내 조건으로 확인하기’를 누른다. Network `POST /api/ask`의 선택 정책 ID와 `policy_checks[].conditions` 중 AND 종합 행·나이·소득 행을 상담 본문 및 카드의 요약·‘판정 사유 자세히 보기’와 비교한다.

**후속.** [TurnView.tsx](../../frontend/src/components/TurnView.tsx)의 `summarizeConditions`가 그룹 종합 행을 표시에서 빼고, [conditionGroups.ts](../../frontend/src/lib/conditionGroups.ts)의 `hasOnlyAndGroups`가 UNKNOWN이 섞인 경우 나이 결과를 ‘개별 비교’로 표시한다. 민지·지인은 확정 AND 미충족을 종합 보류와 구분해 전달·표시하는 방법을 확인한다. 10세·다른 UNKNOWN/OR/NOT 사례의 보수적 표시도 회귀 기준에 포함한다. 제품 코드·계약은 이번 회차에서 수정하지 않았다. 전체 테스트·린트·빌드는 미실행이며 **#122 전체 E2E는 미완료**다.

#### #40 카드 요약 수정 후보 재검증 (2026-11-27 KST)

위 dev 기준에 로컬 React 변경을 적용했다. UNKNOWN 하위 행이 모두 보류이고 유일한 AND 종합 행이 `ineligible`인 경우에 한해, 카드 요약에 ‘조건 불일치 · 확인된 필수 조건을 충족하지 않아요’를 표시한다. 소득 등 미확인 항목은 ‘추가 확인 필요’로 유지한다. OR·NOT·여러 루트 등 구조가 불명확한 응답의 기존 보수적 표시는 유지한다. API와 Checker 계약 변경은 없다.

같은 R3D·가상 프로필로 Chrome에서 세 시나리오를 각 1회 재실행했다. 실제 HTTP 200 3/3이었다. `POL_GOV_042` 30세는 종합 `ineligible` 및 카드 ‘조건 불일치’를 확인해 **카드 범위 PASS**였다. 10세와 `POL_GOV_039` 30세는 종합 `needs_check` 및 기존 확인 보류 표시를 유지해 **PASS**였다. 이번 30세 생성 답변은 나이 미충족을 설명했지만 마지막 문단에서 지원 대상 여부를 다시 ‘추가 확인 필요’로 넓게 표현했다. 답변 생성과 #122 전체 E2E는 후속 범위다.

React 타입 검사, 전체 테스트 192건, 프로덕션 빌드 및 `git diff --check` 통과. 빌드에 500 kB 초과 청크 경고가 있었다. [수정 후 브라우저 요청·응답·DOM](assets/issue40-48a9828/after-fix-browser.json) · [30세 카드 화면](assets/issue40-48a9828/after-fix-gov042-30.png)

**원인 항목 표시 보완 (리뷰 반영).** 위 화면은 요약에 ‘조건 불일치’가 나오지만 미충족 원인인 나이가 아래 ‘개별 비교’ 줄에 따로 있었다. 같은 조건(UNKNOWN 하위 행만 보류, 유일한 AND 종합 행 `ineligible`)에서 `ineligible` 개별 행은 루트 AND의 직접 조건이므로, 요약 맨 앞에 ‘조건 불일치 · 나이 — 확인된 필수 조건을 충족하지 않아요.’를 표시하고 ‘판정 사유 자세히 보기’의 나이 배지도 ‘조건 불일치’로 맞췄다. 적합 행은 계속 ‘개별 비교’, 미확인 행은 ‘추가 확인 필요’다. 정책 비교 화면도 같은 요약 규칙을 써서 이 경우 ‘조건 불일치’ 톤과 ‘공식 자격기준 확인’ 행동을 보여 준다. React 타입 검사·전체 테스트 192건·빌드 통과. 위 두 증빙은 보완 전 화면이다.

**보완 후 실제 화면 재확인 (2026-11-27 KST).** PR head `c4749b3` React(:18305)와 같은 R3D verify B2·FastAPI(:18304)·가상 프로필(나이·서울·소득 공란·이력 없음)로 Chrome에서 세 시나리오를 각 1회 제출했다. HTTP 200 3/3, `is_sample=false`, 선택 정책 ID 일치. `POL_GOV_042` 30세는 요약 맨 앞에 ‘조건 불일치 · 나이 — 확인된 필수 조건을 충족하지 않아요.’, 그 아래 ‘추가 확인 필요’(거주 지역·자격 요건·소득·소득 요건)를 표시했고 상세의 나이 배지도 ‘조건 불일치’였다(**PASS**). `POL_GOV_042` 10세와 `POL_GOV_039` 30세는 종합 `needs_check`로 ‘추가 확인 필요’, 나이 ‘개별 비교’, 조건 결합 안내를 그대로 유지했다(**PASS**). 이번 30세 생성 답변은 나이 미충족으로 지원 대상에 포함되지 않는다고 안내했으나, 답변 생성은 실행마다 달라질 수 있어 위 문구·수용 기준은 계속 후속 범위다. 정책 비교 화면은 이번 회차 미실행이다. [보완 후 요청·응답·DOM](assets/issue40-c4749b3/after-cause-browser.json) · [30세 화면](assets/issue40-c4749b3/after-cause-gov042-30.png) · [10세 화면](assets/issue40-c4749b3/after-cause-gov042-10.png) · [POL_GOV_039 30세 화면](assets/issue40-c4749b3/after-cause-gov039-30.png)

#### #40 상담 답변 문구와 회귀 기준 · 후속 관찰

아래 문구는 이번 가상 프로필과 `POL_GOV_042`의 Checker 결과를 기준으로 정한 예시다. 발달재활서비스는 청년 취업준비생 시연 범위 밖의 공통 카드 회귀 사례다. 답변 문구는 참고 기준으로 기록하고, 청년 취업준비생 정책에서 같은 문제가 재현되면 수정 우선순위를 재검토한다.

- **30세 · 나이 미충족 확정, 소득·거주지 확인 보류.** “입력하신 만 30세는 이 정책의 연령 기준인 만 0~17세에 해당하지 않아요. 거주지와 소득 요건은 별도로 확인이 필요해요.”
- **10세 · 나이 범위 충족, 종합 판정 보류.** “입력하신 만 10세는 연령 기준에 해당해요. 신청 자격을 판단하려면 거주지와 소득 요건을 추가로 확인해야 해요.”

수용 기준은 30세의 마지막 요약에서도 나이 미충족이 유지되고 추가 확인 문구가 거주지·소득에만 적용되는 것, 10세는 나이 비교를 안내하면서 최종 신청 자격을 유보하는 것이다. 적용할 필수 조건과 보류 항목은 같은 정책의 Checker 결과에서 가져온다. 이 항목은 문구·수용 기준 합의이며 Generator·Pipeline 반영과 반영 후 실브라우저 검증은 대기다.

## 4. 최종 회차 실행 순서

1. **기준 고정** — 최종 dev 커밋 SHA, 복원 번들 이름·SHA-256, manifest를 §1 표에 적는다. 선행 조건(§2)을 다시 확인하고 미반영 항목은 BLOCKED로 둔다.
2. **기준 실패 목록** — 09-1을 먼저 실행한다. PR #127(#116)이 병합됐으면 기준은 "실패 0"이므로 실패가 하나라도 있으면 신규 실패로 본다. 병합 전이면 실패 node ID를 파일로 남겨 기준으로 쓴다.
3. **DB 연결 확인** — 01-2 `--verify-only`, 01-3 연결 대상 확인. 여기서 막히면 02 이후를 진행하지 않는다.
4. **API** — 01-1 → 06-1 → 02 → 06-2·06-3 → 03 → 04 → 05 순서. 요청·응답 JSON을 ID별 파일로 저장한다.
5. **화면** — 05-1 → 07 → 08. 스크린샷 파일명은 `E2E-07-2_390.png`처럼 ID로 시작한다.
6. **장애** — 08-3·08-4는 장애용 인스턴스(R124처럼 빈 포트를 상위 API로 둔 Django 등)로만 시험하고 정상 인스턴스는 건드리지 않는다.
7. **정리** — "최종 판정" 칸을 채우고, FAIL·BLOCKED마다 재현 절차와 후속 이슈 번호를 단다.

명령은 R124 "실행 명령과 승인 조건" 절과 RUNBOOK §5.12를 그대로 쓴다. Docker 컨테이너 시작, DB 복원·초기화는 담당자 승인 뒤에만 한다(AGENTS.md §5).

## 5. 증빙 기록 규칙

- 요청·응답 샘플의 프로필은 가상값만 쓴다. 실제 개인정보, API 키, 비밀번호, `.env` 값은 증빙 파일·스크린샷·로그에 남기지 않는다.
- 응답 샘플에는 실행 커밋, 실행 시각(KST), 데이터 manifest를 함께 적는다.
- "기존 증빙"은 최종 회차에서 다시 실행해 PASS·FAIL로 바꾼다. 다시 못 한 항목은 이유를 적고 "기존 증빙"으로 남긴다.
- 실행하지 않은 항목을 PASS로 적지 않는다.

### 2026-11-26 최신 dev 후속 검증

원격 dev `f42e726cc5a8223179094359c2b20a422fe908a0`에 #112·#133·#135가 병합됐다. #76·#78은 Closed, #75·#122는 Open이다. 앞의 선행 조건 및 증빙 출처 표에는 이전 회차 상태가 포함되어 있다.

| 범위 | 최신 증빙과 남은 검증 |
| --- | --- |
| 02, 03, 04, 06 · 실제 상담 | #76 공식 요건·예외 3건, #78 연령 경계 4건, RQ040/RQ042 및 복수 정책 3건이 검색 단계에서 HTTP 503으로 차단됐다. 정책 ID·Checker·Generator·React 정합성 및 실제 출처 링크는 대기다. 환경과 질문은 [#75 후속 검증](issue75-browser-regression-20261125.md#최신-dev-후속-검증-2026-11-26-kst)에 기록했다. 이후 R3D verify DB에 붙여 7건을 다시 보냈고 모두 HTTP 200이었다. #78 74·75·80세는 PASS, 76세는 Checker·본문 불일치로 FAIL이다. 나머지 본문·카드·링크 대조는 대기다([R3D 재실행](issue75-browser-regression-20261125.md#r3d-verify-db-재실행-2026-11-26-kst)). |
| 06 · 목록 브라우저 | Edge에서 React 상담 화면 및 목록 로드를 확인했고 FastAPI의 목록 요청은 HTTP 200이었다. 상담 질문 제출은 미실행이다. |
| 05-1, 05-5 · PR #136 | [PR #136](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/136)은 Open, head `52be7f9`다. 현재 dev에서 React 목록 검색 회귀는 여섯 표기 모두 PASS. 실제 `GET /api/policies?q=…`는 모두 HTTP 200이지만 `POL_STG_MOLIT_001` 기준으로 K-패스·k-패스만 PASS, 모두의카드·모두의 카드·K패스·k패스는 FAIL이다. 첫 두 표기는 다른 결과 1개, 뒤 두 표기는 0개였다. #136 적용 후 여섯 표기를 API에서 재확인하고 POL_YC_065 상담 답변에 홈페이지를 전용 신청 주소로 안내하는 표현이 없고 카드 신청 버튼이 숨겨지는지 대조한다. |
| #97 RQ031 | Generator·Pipeline 수정 완료 확인 후 동일 5문항을 재평가한다. 이번 회차는 미실행이다. |

민혁·지인은 R3D verify 전용 설정과 검색 요청 성공을 확인한다. 검색 복구 뒤 민지는 같은 가상 입력으로 응답·카드·문서를 대조하고 #75·#122를 갱신한다. 답변과 Checker가 불일치하면 응답 및 근거 문서와 함께 소희·지인에게 전달한다. #39는 API 및 React 연동 완료까지 차단을 유지한다.

로컬 자동 검증은 `npm run typecheck`, `npm run test`(21개 파일, 189건), `npm run build`를 통과했다. 빌드에는 500 kB 초과 청크 경고가 있었다. `python -m pytest tests/unit/test_official_requirements.py tests/unit/test_issue78_exclusion_reasons.py -q`는 82건과 서브테스트 63건을 통과했다. `python -m pytest tests/integration/test_official_requirements_api.py tests/integration/test_issue78_exclusion_reasons_api.py -q -o faulthandler_timeout=12`는 47건과 서브테스트 76건을 통과했다. FastAPI 통합 테스트는 가상 의존성 및 릴리스 청크를 사용하는 검증이다.

## 6. 팀 결정이 필요한 항목

| 항목 | 관련 | 결정할 내용 |
| --- | --- | --- |
| `exclusion_reasons` Pipeline 연결 | #78 후속 | 담당 이슈 생성 여부, #122 완료 조건에 넣을지 |
| Django 상세 다크 모드 | #120 · R124 | 승인 기준에 포함할지 |
| 상세 탭 복귀 시 카드 펼침 유지 | #120 · R124 | 이번 범위에서 고칠지 |
| 비교 화면 Django 링크 | #120 · R124 | 추가할지 |
| #116 기준 실패 목록 | #116 · PR #127 | PR #127 병합 시 기준은 "실패 0"으로 정리됨. 최종 회차 전에 병합할지 |

## 7. 2026-11-26 KST · PR #137 병합 후 실행 결과

기준 [dev `befe2d026bb59511966f212dd40c968c0dcea5f2`](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/commit/befe2d026bb59511966f212dd40c968c0dcea5f2). 아래 판정은 이번 실행 범위에 적용한다. 위 표의 기존 증빙과 최종 판정 대기 상태는 이력으로 유지한다. [Notion 4차 작업 계획](https://app.notion.com/p/415896a638728147ad78c1ff2346a92c)의 민지 담당 실행 범위 및 [PR #137](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/137)의 병합·테스트 결과를 확인했다.

- 실행 환경은 Windows, 로컬 Chrome CDP, Node 24.20.0, Python 3.14, Django 5.2.19, FastAPI 0.162.4다. React :18305, Django :18301, 목록 API :18300, 실제 상담 API :18304. Django는 `DEBUG=False`와 테스트 설정으로 실행했다.
- 목록 API HTTP 200, 릴리스 `1.4.0-candidate`, 정책 249개, manifest `b31307223f7334ffb7588d55670318d07d36e3fc18a78f62e8c961fdad04f3da`. R3D verify 읽기 전용 실측은 Neo4j 1,147노드·2,702관계, Qdrant B2 1,249·B3 1,338포인트였다. 애플리케이션은 B2 기준으로 상담했고 `gpt-5.4-mini`, Ollama `qwen3-embedding:0.6b` 설정을 사용했다. 공급자의 개별 응답 모델 식별자는 공개 응답 계약에 없다. [DB 측정 JSON](assets/issue122-befe2d0/r3d-db.json)
- 실제 상담 입력·정책 ID·응답과 #75·#76·#78 분야별 판정은 [상담 회귀 기록](issue75-browser-regression-20261125.md#2026-11-26-kst--pr-137-병합-후-실제-상담) 참조.

| ID | 입력 및 기대 결과 | 이번 실제 결과 | 이번 판정 |
| --- | --- | --- | --- |
| 01 / 06-1 | `GET /api/policies?limit=500`, React 홈과 목록 | HTTP 200, 정책 249개. React에 같은 건수 표시. | PASS |
| 07-1 / 07-2 | `POL_YC_007`을 홈과 관심 정책에서 펼치고 상세 탭을 연 뒤 닫기 | 같은 ID·정책명의 Django 새 탭, `window.opener=null`. 홈과 관심 목록 모두 원래 카드 펼침 유지. 이전 R124 FAIL 해결 확인. [SSR](assets/issue122-befe2d0/ssr-detail.png) · [관심 정책](assets/issue122-befe2d0/saved-return.png) | PASS |
| 07-3 | `POL_YC_007`의 ‘내 조건으로 확인하기’로 실제 상담 후 상담 카드 상세 탭을 닫기 | 브라우저 요청 `selected_policy_id=POL_YC_007`, HTTP 200, API 카드와 SSR 정책 동일. 질문과 답변을 포함한 화면 텍스트가 복귀 전후 동일. [요청·응답 및 DOM](assets/issue122-befe2d0/ask-browser-selected-007.json) | PASS |
| 07-4 / 07-5 | 두 정책 비교 및 최근 상담의 신청 일정 카드에서 상세 열기 | 비교 화면과 ‘자세히 비교하기’ 표시. 최근 상담 일정의 `POL_YC_007` 상세 탭에 같은 제목 표시. [비교](assets/issue122-befe2d0/compare.png) · [최근 일정 JSON](assets/issue122-befe2d0/recent-schedule-nojs.json) | PASS |
| 07-6 | Django 회귀 | `python web_ssr/manage.py test policies --settings=config.settings_test` 43건 PASS. [로그](assets/issue122-befe2d0/django-test.log) | PASS |
| 08-1 / 08-2 | 존재하지 않는 ID와 소문자 ID | 두 URL 모두 HTTP 404와 사용자 안내. 정상 React 주소를 설정한 Django 인스턴스에서 복귀 링크를 클릭해 홈 로드를 확인했다. [화면](assets/issue122-befe2d0/ssr-404.png) | PASS |
| 08-3 | Django :18307의 상위 프록시가 HTTP 503을 반환한 뒤 정상 API로 연결 | 503 사용자 안내 확인. 프록시 복구 후 같은 상세 URL·같은 탭에서 새로고침해 200 및 정책 제목 확인. [503](assets/issue122-befe2d0/ssr-503.png) · [복구](assets/issue122-befe2d0/ssr-503-recovered.png) | PASS |
| 08-4 | 실제 DB 중단 및 릴리스 손상 | 위 503은 격리 프록시 장애 시험이다. 실제 DB 중단과 릴리스 손상 행은 이번 범위에서 실행하지 않았다. | 미실행 |
| 08-5 | 일정 근거 미확인 `POL_YC_065`·`POL_BOK_065`·`POL_004`, 마감 `POL_009`, 정상 비교 `POL_YC_007` | 미확인·마감 카드에 D-day·캘린더 없음. 정상 카드는 D-4와 캘린더 제공. [실측 JSON](assets/issue122-befe2d0/schedule.json) | PASS |
| 08-6 | KST 자정 직전부터 시뮬레이션. 탭 복귀 이벤트·관심 정책 재열람 | 브라우저 시계와 다음 날 응답을 주입한 독립 시험. D-4 → D-3 갱신, 포커스 후 재조회 및 저장 목록 재열람에서도 D-3. [화면](assets/issue122-befe2d0/kst-saved-next-day.png) | PASS |
| 08-7 | Chrome에서 JS 실행을 끄고 `POL_STG_MOLIT_002` 상세 진입 | 제목·기관·신청 기간·자격·서류·원문 확인. Fetch/XHR 0건. [DOM](assets/issue122-befe2d0/recent-schedule-nojs.json) | PASS |
| 08-8 | React·Django 각각 320px 및 390px 다크 모드 | 네 조합에서 `scrollWidth=clientWidth`, `data-theme=dark` 확인. Django 하단 공식 원문·관계 지도·상담 링크는 두 너비 모두 44px. [브라우저 기록](assets/issue122-befe2d0/browser.json) · [320px SSR](assets/issue122-befe2d0/ssr-320-dark.png) · [390px React](assets/issue122-befe2d0/react-390-dark.png) · [링크 측정](assets/issue122-befe2d0/mobile-links.json) | PASS (테마·가로 넘침) |
| 09-1 | 기본 데이터셋에서 전체 Python 단위 테스트 | 첫 실행은 Git 하위 프로세스 설정 오류로 실패 29·오류 7. 실행 프로세스에서 GIT_CONFIG_COUNT를 제거하고 재시도해 2,869 PASS·80 SKIP·실패 0. 영향받은 세 파일 별도 재실행도 78 PASS. [첫 실행 요약](assets/issue122-befe2d0/python-unit-initial-summary.log) · [전체 재실행](assets/issue122-befe2d0/python-unit-clean-env.log) · [세 파일](assets/issue122-befe2d0/git-subprocess-retry.log) | PASS (환경 보정 후) |
| 09-2 | v1.3.2 레거시 데이터셋과 tests/README.md의 10개 파일 | 240 PASS, v1.4.0 전용 2 SKIP, 실패 0. [로그](assets/issue122-befe2d0/python-legacy.log) | PASS |
| 09-3 | React 모의·DOM 회귀 및 타입 검사·빌드 | `npm run test` 21개 파일, 189건 PASS. 첫 시도에서 기존 설치본에 jsdom이 없어 187건만 실행됐고, jsdom 포함 기설치 복사본에서 전체 통과했다. `npm run build` PASS, 500 kB 청크 경고. [테스트](assets/issue122-befe2d0/react-test.log) · [빌드](assets/issue122-befe2d0/react-build.log) | PASS |

- #76 원문 발췌 fallback은 실제 React 상담 4건에서 PASS. #78의 null + NOT 불일치 조합은 현재 R3D 표본에서 미재현이며 기존 Mock은 PASS. [추가 검증](issue75-browser-regression-20261125.md#2026-11-26-kst--7678-실제-fallback-추가-검증)

### 선행 작업 및 담당자 인계

- **#39 지인·민지.** `dev`의 공개 `UserProfile` 및 `FollowUp`에는 월령 요청 계약이 없다. [별도 API 연동 브랜치 `b2bb499`](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/commit/b2bb499)의 초안은 `child_age_months` 단일 정수(0 이상) 또는 `null`, 검색에 미사용, Checker·Generator 전달, `ask_info.field`는 기존 목록 유지다. 다자녀 입력 주체와 후속 입력 버튼을 팀에서 확정할 때까지 정식 UI/API 연동은 BLOCKED. UX 초안은 본인 나이와 분리한 선택 정수 입력 ‘자녀 만 나이(개월)’와 공란 허용이다. 인계 시험 입력은 생략/`null`/0/23/24/25, `-1`·소수·문자열·불리언·배열 422, 과거 요청 하위 호환, 본인 나이와 독립, 입력 후 재질문 금지다. `POL_GOV_050`은 24개월 포함과 25개월 제외를 검증하며, 다자녀는 계약 확정 뒤 선택 대상과 재질문 여부를 검증한다.
- **#97 소희·지인.** [이슈의 최신 재검증 기록](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/issues/97#issuecomment-7156782019)은 PASS 1 / 부분 2 / FAIL 2였다. 현재 `dev`에서 해당 오류의 교정 배포를 확인하지 못해 동일 5문항은 미실행. 수정 확인 후 같은 질문·근거·생성 직후 답변을 대조한다.
- **#122는 Open 유지.** 개별 독립 시험과 실제 상담 표본을 갱신했다. #39 정식 계약, #136 병합 후 재검증 및 기존·신규 상담 실패의 담당자 후속이 남아 있다.

### 재현 명령

분리된 `dev` 체크아웃에서 기설치된 의존성을 사용한다. 인증 값은 기존 `.env`와 R3D verify 실행 설정을 통해 프로세스에만 전달한다.

```powershell
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 18300 --http h11
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 18304 --http h11 --env-file <기존-.env>
python web_ssr/manage.py test policies --settings=config.settings_test
python -m pytest tests/unit/test_official_requirements.py tests/unit/test_issue78_exclusion_reasons.py tests/integration/test_official_requirements_api.py tests/integration/test_issue78_exclusion_reasons_api.py -q -o faulthandler_timeout=12
```

Django `config.settings_test`의 런타임 `SSR_FASTAPI_BASE_URL`을 :18300, `SSR_REACT_BASE_URL`을 React 주소로 지정하고 `runserver 127.0.0.1:18301 --noreload --insecure`를 실행한다. 별도 장애 인스턴스 :18307은 상위 프록시 :18306을 사용한다. `frontend`에서 `VITE_POLICY_API_URL=http://127.0.0.1:18300/api/policies`, `VITE_ASK_API_URL=http://127.0.0.1:18304/api/ask`, `VITE_POLICY_DETAIL_BASE_URL=http://127.0.0.1:18301/policies/`를 지정하고 `npm run dev -- --port 18305 --strictPort`를 실행한다. 독립 시험에서는 상담 API URL을 비워도 된다. [브라우저 재현 스크립트](assets/issue122-befe2d0/README.md)

## 8. 2026-11-27 KST · 최신 dev #75 잔여 검증

검증 SHA는 GitHub `dev`·로컬 `origin/dev`·HEAD가 일치한 `1c082cf542d3b7bf469c096a599d42ca7accce65`다. R3D verify B2와 로컬 `1.4.0-candidate` manifest `b31307223f7334ffb7588d55670318d07d36e3fc18a78f62e8c961fdad04f3da`를 사용했다. 실제 Chrome React에서 지역·소득 공란의 가상 프로필로 각 문항을 2회 제출했다. **HTTP 200 6/6, 502 0/6**이다. 질문 원문, 정책별 대조, 요청 시각과 재현 절차는 [#75 브라우저 후속 기록](issue75-browser-regression-20261125.md#2026-11-27-kst--최신-dev-실제-react-상담-재검증)에 있다.

| 범위 | 시나리오·응답·카드/출처 | 판정 |
| --- | --- | --- |
| #75 · 02 / 06 | 교육비·구직·교통, 29세. HTTP 200 2/2. 본문에 나온 정책의 Checker 보류와 카드·출처 연결은 일치. 교통 후보 누락 및 초중고·공학교육 결과 우세 재현. 두 번째 실행에서 카드 5/5, 인용 4/4 일치. | **FAIL** |
| #75 대조 · RQ040 | 공무원 국민내일배움카드 발급, 30세. HTTP 200 2/2. 공식 제외와 개인 확인 보류가 양립. 카드 1/1·인용 3/3이 `POL_005` 고용24 원문에 연결. | **PASS** |
| #75 대조 · RQ042 | 부모님 집 월세, 25세. HTTP 200 2/2. `POL_009`의 2촌 이내 임차 제외·별도 거주 요건 및 `POL_YC_035`의 확인 보류 구분. 카드 2/2·인용 4/4 정책 연결 일치. | **PASS** |
| #76 · 03 | 기존 실제 공식 요건과 원문 발췌 카드. [공식 기준 화면](assets/issue122-befe2d0/live-official.png) · [fallback 증빙](assets/issue122-befe2d0/fallback-browser.json) | **기존 PASS** · 이번 미실행 |
| #78 · 04 | 기존 실제 `POL_005` 선택 상담 카드 74·75·76·80세. [76세 화면](assets/issue122-befe2d0/live-age76.png) · [브라우저 증빙](assets/issue122-befe2d0/ask-browser.json) | **기존 PASS** · 이번 미실행 |
| #78 · 04-1 직접 연령 질문 | `POL_005` 76세, 서울, 소득 공란. 기존 HTTP 200 두 건에서 Checker `ineligible`과 본문 불일치 2/2 유지. | **기존 FAIL** · 이번 미실행 |
| `POL_009` 35세 502 | 이전 `LLM_OUTPUT_INVALID` 1회 및 동일 질문 재시험 0/3 유지. 이번 0/6은 위 #75·대조 문항 집계다. [진단 기록](youth-rent-age35-502-diagnostics.md) | **미실행** |
| #39 자녀 월령 · #122 나머지 행 | #39 정식 API·UI 계약은 선행 결정 대기. 전체 E2E, DB 장애·릴리스 손상, #97 및 그 외 회귀는 이번 범위에서 실행하지 않았다. | **BLOCKED** · #39 / **미실행** · 나머지 |

**#122 전체 E2E 미완료.** 이번 회차 상담 3개 시나리오는 PASS 2·FAIL 1이다. 지인·민혁은 복수 정책 검색 관련성, 소희·지인은 `POL_005` 직접 질문의 답변 불일치와 청년월세 502 진단을 맡는다. 민지는 검색 수정 후 동일 Chrome 시나리오 및 남은 화면 회귀를 확인한다. 이번 회차 검증은 실제 브라우저 제출·Network·DOM·릴리스 관계 대조였으며 전체 테스트·린트·빌드는 미실행이다.

## 9. 2026-11-27 KST · React 상세 이동·탭 복귀와 Django 404

원격 `origin/dev` 기준 SHA는 `48a9828b583e49e9aa327bcc7c9f21df0cc5fbbe`였다. 실행한 로컬 브랜치와 이 SHA의 `frontend/`, `backend/`, `web_ssr/`, `database/`, `data/`에 차이가 없는 것을 확인했다. Windows Chrome에서 React :18305, Django 5.2.19 :18301 (`DEBUG=False`), FastAPI :18304를 사용했다. 실제 상담은 R3D verify B2, 릴리스 manifest SHA-256 `b31307223f7334ffb7588d55670318d07d36e3fc18a78f62e8c961fdad04f3da` 기준이다.

| 범위 | 실행 결과 | 판정 |
| --- | --- | --- |
| 07-1 / 07-2 · 홈 | `POL_YC_007` 카드에서 상세를 열어 새 탭 HTTP 200, 동일 정책 ID와 제목 ‘글로벌첨단전략산업 기술경영 전문인력 양성사업’, `window.opener=null`을 확인했다. 상세 탭을 닫은 후 홈 URL과 카드 펼침이 유지됐다. | PASS |
| 07-2 · 관심 정책 | 같은 정책을 저장하고 관심 정책 탭에서 상세를 열었다. HTTP 200과 ID·제목이 일치했고 복귀 후 관심 정책 탭 선택과 카드 펼침·내용이 유지됐다. | PASS |
| 07-3 · 실제 상담 | 카드의 ‘내 조건으로 확인하기’에서 `POST /api/ask` HTTP 200, `selected_policy_id=POL_YC_007`, `is_sample=false`, 같은 정책의 응답 카드를 확인했다. 상세 HTTP 200과 ID·제목이 일치했고 복귀 후 질문·답변·정책 및 카드 펼침이 유지됐다. | PASS |
| 07-5 · 최근 상담 신청 일정 | 같은 상담의 일정 카드에서 상세 HTTP 200과 ID·제목이 일치했다. 상세 탭을 닫은 뒤 일정 카드 펼침과 상담 질문·답변·정책을 확인했다. | PASS |
| 08-1 · 없는 정책 ID | `/policies/POL_QA_NO_SUCH_POLICY_122/`는 HTTP 404와 ‘정책을 찾을 수 없어요’를 표시했다. 안내 링크를 클릭해 React 홈과 정책 목록 로드를 확인했다. | PASS |
| 08-2 · 소문자 정책 ID | `/policies/pol_yc_007/`은 HTTP 404와 같은 안내를 표시했다. 내부 URL 설정 출력 없이 링크가 React 홈으로 복귀했고 정책 목록을 로드했다. | PASS |

[Chrome Network·DOM 결과](assets/issue122-48a9828/browser.json) · [정책 상세 화면](assets/issue122-48a9828/ssr-detail.png) · [404 화면](assets/issue122-48a9828/ssr-404.png)

**재현.** [재현 명령](#재현-명령)에 따라 기동하되 Django 상위 API와 React 목록·상담을 모두 :18304에 연결한다. React 홈에서 ‘글로벌첨단전략산업’ 카드를 펼쳐 상세 새 탭을 열고 닫는다. 같은 정책을 저장한 뒤 관심 정책 탭에서 반복한다. 홈의 ‘내 조건으로 확인하기’로 실제 상담을 제출하고 상담 카드와 최근 상담의 신청 일정 카드에서 각각 반복한다. 위 두 404 URL을 방문해 Network의 문서 HTTP 상태를 보고, 사용자 안내의 홈 링크로 복귀해 정책 목록이 표시되는지 확인한다.

초기 자동 비교는 관심 정책 별표를 제목에 포함했고, 전체 화면 텍스트 비교에는 마감 알림과 카드의 보조 태그 변화가 섞였다. 최종 실행은 정책 제목과 카드 펼침·관심 탭 선택·상담 질문과 답변을 각각 비교했다. 위 6개 브라우저 시나리오가 통과했으며, 카드와 상세 페이지의 공식 원문 href 대조, 비교 화면, 모바일, 503 복구 및 전체 테스트·린트·빌드는 이번 회차 미실행이다. **#122 전체 E2E는 미완료** 상태다.

## 10. 2026-11-27 KST · dev `8c40858` 즉시 착수 검증

기준 [dev `8c40858`](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/commit/8c40858) (PR #144 병합). 제품 코드·계약은 바꾸지 않았다. React :18305, FastAPI :18304(목록·상담 공용), R3D verify B2(Neo4j :56787·Qdrant :56756, 기존 컨테이너 재시작·초기화 없음), 릴리스 `1.4.0-candidate` 249개, manifest `b31307223f7334ffb7588d55670318d07d36e3fc18a78f62e8c961fdad04f3da`. 헤드리스 Chrome CDP로 실행했고 프로필은 가상 나이·서울·소득 공란이다. 각 시나리오는 새 탭에서 시작했고, 30세 비교의 두 번째 상담(`POL_GOV_039`)에는 같은 세션의 첫 상담 2턴이 `history`로 함께 전송됐다. 실제 상담 호출은 5회(모두 HTTP 200, `is_sample=false`)다.

| 범위 | 입력 | 결과 | 판정 |
| --- | --- | --- | --- |
| #40 비교 화면 · 30세 | `POL_GOV_042`·`POL_GOV_039`를 각각 ‘내 조건으로 확인하기’로 상담한 뒤 두 정책 비교 | `POL_GOV_042`: ‘조건 불일치 · 나이’, ‘추가 확인 필요’(거주 지역·자격 요건·소득·소득 요건), 다음 행동 ‘공식 자격기준 확인 ↗’. `POL_GOV_039`: ‘추가 확인 필요’, 나이 ‘개별 비교’와 조건 결합 안내, 다음 행동 ‘거주 지역 조건 확인하기’. §3 #40 절에 기록한 비교 화면 규칙(‘조건 불일치’ + ‘공식 자격기준 확인’)과 같다. 카드 요약 문장 ‘— 확인된 필수 조건을 충족하지 않아요.’는 비교 화면에는 표시되지 않는다. [DOM·응답](assets/issue40-8c40858/browser-compare-30.json) · [데스크톱](assets/issue40-8c40858/compare-30-desktop.png) · [390px](assets/issue40-8c40858/compare-30-390.png) | PASS |
| #40 비교 화면 · 10세 | `POL_GOV_042`만 상담 후 `POL_GOV_039`와 비교 | `POL_GOV_042`: 종합 보류 유지(‘추가 확인 필요’, 나이 ‘개별 비교’, 조건 결합 안내). 상담하지 않은 `POL_GOV_039`는 개인 판정 없이 ‘내 조건으로 확인하기’. [DOM·응답](assets/issue40-8c40858/browser-compare-10.json) · [데스크톱](assets/issue40-8c40858/compare-10-desktop.png) · [390px](assets/issue40-8c40858/compare-10-390.png) | PASS |
| #40 모바일 | 위 두 비교 화면을 390×844로 전환 | 두 경우 모두 `scrollWidth=clientWidth=390`, 카드 안 가로 잘림 0. ‘지원 내용’ 말줄임은 `styles.css`의 `.compare-benefit`·`.compare-text` `-webkit-line-clamp` 설정에 따른 것 | PASS (가로 넘침) |
| #75 카드 원문 링크 도착 | PR #143 증빙 [`issue122-1c082cf/ask-browser.json`](assets/issue122-1c082cf/ask-browser.json)(§8, PR #143 병합)의 카드 ‘원문 보기’ 8개(+ `POL_009` 기준 원문 1개) | 9개 모두 HTTP 200, 리다이렉트 없이 같은 URL. 카드 8개 중 7개는 도착 페이지 정책명이 카드 정책과 일치(온통청년은 렌더링 후 제목으로 확인). `POL_009`는 릴리스 문서 `DOC_MOLIT_001`과 같은 복지로 페이지이지만, 페이지 명칭(‘청년월세 지원사업’)이 카드 정책명(‘국토교통부 청년월세 한시 특별지원’)과 달라 명칭 표기는 `needs_review`. 카드 정책명은 정부24 문서 `DOC_MOLIT_002` 제목과 같으므로, 복지로 원문 페이지가 후속 사업 명칭으로 바뀌었는지 데이터 담당 확인이 필요하다. [도착 기록](assets/issue75-8c40858/link-landing.json) | PASS (URL·HTTP 8/8) · 명칭 7/8 + `needs_review` 1 |
| #122·#76 복수 정책 출처 | React 질문 ‘교육비·구직·교통 지원 정책이 있나요?’ 가상 29세 | 정책 5개. 정책마다 카드 ‘원문 보기’ = API `source_url` = 릴리스 `nodes_policy.source_url`. 답변 인용 [1]~[5] = `citations` 5개, 각 `document_id`가 같은 정책 소유 문서(릴리스 relationships)이고 URL이 릴리스 문서 `source_url`과 같으며 화면 출처 영역에 5개 모두 렌더링. 문서 단위 대조(03-1과 같은 이유로 청크 단위 아님). [대조표](assets/issue122-8c40858/source-match.json) · [요청·응답·DOM](assets/issue122-8c40858/browser-multi-29.json) · [화면](assets/issue122-8c40858/multi-29.png) | PASS (5/5) |

- 같은 29세 질문의 후보는 이번에도 교육 분야 5개뿐이고 구직·교통 정책이 없었다. 다만 PR #143 증빙은 지역 공란(`region: ""`), 이번은 서울이라 프로필이 다르고, 후보도 `POL_YC_009`·`POL_YC_043` 대신 `POL_BOK_013`·`POL_BOK_025`가 나왔다. #75 기존 FAIL(검색 수정 전)과 같은 경향으로 기록만 한다. 이 응답 끝에는 자녀 정보를 입력하지 않은 29세에게 “자녀 나이를 알려 주세요.”가 붙어 있어 #75 관찰 메모로 남긴다. 대체 표본으로 먼저 보낸 RQ042(가상 25세)는 이번 실행에서 `POL_009` 1개만 반환해 복수 정책 표본에서 제외했다. [기록](assets/issue122-8c40858/browser-multi-rq042.json)
- 회귀 실행(같은 dev, 제품 코드 변경 없음): React `npm run typecheck` 통과, `npm run test` 21개 파일 192건 통과, `npm run build` 통과(500 kB 초과 청크 경고). Python `pytest tests/unit` **2,869 passed · 80 skipped · 1 failed**. 실패는 `tests/unit/test_shared_constants.py::TestFrontendCheckerWording::test_unjudged_prefixes_match_checker`로, PR #144(`f3770c4`)가 `UNJUDGED_REASON_PREFIXES`의 첫 항목을 상수 `UNKNOWN_GROUP_REASON` 참조로 바꿔 테스트의 문자열 리터럴 추출 정규식이 이를 읽지 못해 생긴 **dev 기존 실패**다. 상수 값은 Checker 사유와 같아 화면 동작 변화는 없다. 이 PR에서는 고치지 않았다(후속 필요). [React 테스트](assets/issue122-8c40858/react-test.log) · [빌드](assets/issue122-8c40858/react-build.log) · [Python](assets/issue122-8c40858/python-unit.log)
- 실행하지 않음: 린트(저장소에 ESLint·ruff 설정 없음), Django `manage.py test`(이 PC의 Python 환경에 Django 미설치, 설치는 승인 필요), 비교 화면의 다크 모드, 신규 카드(`POL_BOK_013`·`POL_BOK_025`)의 외부 도착 페이지.

### 산출물 취합 (README·발표용 초안)

병합된 증빙을 범위별로 모은다. 최종 판정은 §4 최종 회차에서 채운다.

| 범위 | 병합 PR | 증빙 |
| --- | --- | --- |
| 신청 일정 경계·상담 회귀 | [#119](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/119) · [#132](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/132) | [issue107-r3d-verification.md](issue107-r3d-verification.md) |
| 실제 상담·브라우저 회귀, #76 fallback·#78 연령 | [#138](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/138) · [#141](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/141) | §7 · [assets/issue122-befe2d0](assets/issue122-befe2d0/README.md) · [#75 회귀 기록](issue75-browser-regression-20261125.md) |
| RQ031 실모델 평가 | [#142](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/142) | [#97 재검증 기록](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/issues/97#issuecomment-7156782019) |
| #40 확정 미충족·확인 보류 카드 | [#144](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/144) | §3 #40 절 · [assets/issue40-c4749b3](assets/issue40-c4749b3/after-cause-browser.json) · 이번 비교 화면 [assets/issue40-8c40858](assets/issue40-8c40858/browser-compare-30.json) |
| #75 잔여·React 상세 이동·Django 404 | [#143](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/143) | §8 · §9 · [assets/issue122-1c082cf](assets/issue122-1c082cf/ask-browser.json) · [assets/issue122-48a9828](assets/issue122-48a9828/browser.json) |
| 카드 원문 링크·복수 정책 출처 | [#145](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/145) | [assets/issue75-8c40858](assets/issue75-8c40858/link-landing.json) · [assets/issue122-8c40858](assets/issue122-8c40858/source-match.json) |

**대기 (완료 아님)**

| 항목 | 대기 사유 | 이후 민지 작업 |
| --- | --- | --- |
| #75 29세 복수 분야 질문 | 지인 검색 수정 대기(수정 PR 없음) · 기존 FAIL 기록 §8([PR #143](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/143) 병합) | PR #143과 같은 질문·프로필(가상 29세·지역 공란)로 API·카드·출처 재검증 |
| #97 RQ031 5문항 | 소희·지인 답변 수정 대기 | 동일 5문항 재평가 |
| #78 76세 직접 질문 | 소희·지인 후속 대기 (Checker `ineligible` ↔ 본문 불일치 2/2) | 수정 후 재검증 |
| #39 자녀 월령 UI | [PR #139](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/139) 미병합, 다자녀·`ask_info` 팀 결정 | React 입력·타입 연동, 경계 0/23/24/25 검증 |
| #103 세종·FAQ, 목록 별칭 API | [PR #136](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/136)·[#147](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/147) 병합(`4708009`) · 세종·FAQ는 §12에서 재확인, 접수 미확인 문구 누락은 §12-1에서 수정·재확인, 보정 문구 겹침(Pipeline)은 후속 대기 · 6표기 API·UI는 §13에서 PASS | 후속 수정 후 §12 같은 질문으로 재확인 |
| #79·#90 인천 연령·출처 | [PR #140](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/140) dev 병합(`3541a64`) · §13에서 재확인, 18세 연령 설명(Generator)·보정 문구 겹침(Pipeline) 후속 대기 | 수정 후 §13 같은 입력으로 재확인 |
| #40 30세 상담 마지막 요약 | 생성 답변 실행별 변동, 후속 관찰 | 재현 시 지인 Pipeline·소희 Generator 전달 |

## 11. 2026-11-27 KST · 최종 현황 통합 (dev `4708009`)

기준 [dev `4708009`](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/commit/4708009) (PR #147 병합). 이번 절은 **새 상담 실행 없이** 병합된 #143·#145·#150 증빙과 열린 PR #148·#139의 기록을 한 표로 모은 것이다. 실DB·실LLM 재실행은 하지 않았다. 제품 코드·계약·데이터는 바꾸지 않았다. 판정 기호는 §1과 같다.

### 11-1. 병합 완료 근거

| PR | 범위 | 판정 | 근거 |
| --- | --- | --- | --- |
| [#143](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/143) | #75 RQ040·RQ042 실제 React 상담, 07-1~07-5 상세 이동·탭 복귀, 08-1·08-2 Django 404 | RQ040 **PASS** · RQ042 **PASS** · 07/08 6개 시나리오 **PASS** · 29세 복수 분야 **FAIL**(아래 11-2) | §8 · §9 |
| [#145](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/145) | #40 비교 화면 30·10세·390px, 카드 원문 링크 도착, 복수 정책 출처 | 비교 화면 **PASS** · 원문 URL·HTTP 8/8 **PASS**(명칭 7/8, `POL_009` `needs_review` 1) · 복수 정책 출처 5/5 **PASS** | §10 |
| [#150](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/150) | §10에서 남긴 dev 기존 실패 `test_unjudged_prefixes_match_checker`, 원본 없는 환경의 `test_regenerated_doc_gov_048_…` | **PASS** — 이번 dev에서 두 파일 96 passed·1 skipped(사유: `data/raw` 원본 없음)·subtests 160 passed | 아래 11-4 |

### 11-2. 남은 항목 판정

| 항목 | 관련 | 판정 | 근거·재현 | 다음 조치 |
| --- | --- | --- | --- | --- |
| `POL_GOV_042` 45세 종합 판정 의미 불일치 | #40 후속 · #122 03-2 | **FAIL** | Checker·Pipeline·API 모두 종합 `ineligible`인데 실제 `gpt-5.4-mini` 답변이 “전체 신청 자격은 확정할 수 없습니다”로 미확정 안내. 구조화 상태 전달 불일치는 0건(실DB+Mock 11건, 실LLM 3건)이라 계산 오류가 아닌 **답변 의미 전달** 문제. 1회 관측, 반복 안정성 미검증. dev `8c40858` 기준 [PR #148](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/148)(열림·미병합) 보고서 `docs/reports/issue122-r3d-llm-e2e-consistency-20261127.md` §C | 소희·지인 Generator 문구 보정 → 같은 입력 재검증. §3 #40 절의 수용 기준(30세 문구)과 같은 유형 |
| 29세 교육비·구직·교통 질문의 검색 후보 누락 | #75 · #122 02 | **FAIL** | 후보가 교육 분야 5개뿐이고 구직·교통 정책 없음. §8(지역 공란) 2/2 재현, §10(서울)에서도 같은 경향. 본문·카드·출처 연결 자체는 일치(카드 5/5·인용 5/5). 검색 수정 PR 없음 | 지인·민혁 검색 관련성 수정 → §8과 같은 질문·프로필(가상 29세·지역 공란)로 재검증 |
| RQ031 조업일수 60일 경계 5문항 | #97 · #82 | **FAIL** | 2026-11-25 R3D 재검증: HTTP 200 5/5, 고시 인용 5/5, 판정 **통과 1 · 부분 통과 2 · 실패 2**(59일 충족/미충족 모순, 정확히 60일 포함 관계 오류). 공식 기준(고시 60일 이상·TAC 30일)은 확인 완료. Generator·Pipeline 수정은 dev에 없음. [재검증 보고서](issue97-rq031-r3d-retest-20261125.md) | 소희·지인 답변 수정 → 같은 5문항 재평가 |
| `child_age_months` API 연결(04-3) | #39 | **BLOCKED** | 현재 dev의 `UserProfile`에 월령 필드가 없어 API가 값을 버린다(PR #148 §C에서 실DB로 확인). Checker 직접 비교는 24개월 포함·25개월 미포함이지만 #102 품질 보류(`MARRIAGE_CHILD_NOT_MODELED`)로 둘 다 `needs_check`. [PR #139](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/139) 열림, 2026-11-27 리뷰에서 수정 2건 요청(코멘트 자리표시자, 다자녀 패턴 범위) | #139 병합 후 24/25/생략/잘못된 값 422 재실행, React 입력 연결 |

### 11-3. 그 밖의 상태 (변경 없음)

| 항목 | 상태 |
| --- | --- |
| `POL_005` 76세 직접 질문 (04-1) | **FAIL** 유지(§8). 재실행 없음 |
| #103 세종 신청 URL·목록 별칭(05-1·05-5) | [PR #136](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/136)·[#147](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/147) 병합. 세종·FAQ 상담·화면은 §12에서 재확인(PASS 6 · FAIL 2: 접수 미확인 문구 누락은 §12-1에서 수정 후 8/8 PASS, 보정 문구 겹침 `".,"`은 지인 후속). 6표기 목록 API·UI는 §13에서 **PASS** |
| #79·#90 인천 연령·출처(05-6) | [PR #140](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/140) 병합. §13에서 재확인: 신청 URL 오설명 0/5(**PASS**, #136 반영), 18세 연령 설명 **FAIL** 유지, 보정 문구 겹침 **FAIL** |
| 08-4 실제 DB 중단·릴리스 손상 | **미실행** |
| 05-4 #102 보류 누락 예시 | **BLOCKED** 유지 |

### 11-4. 이번 회차 실행한 검증

- `python -m pytest tests/unit/test_shared_constants.py tests/integration/test_rag_pipeline.py -q` → 96 passed, 1 skipped, subtests 160 passed.
- `python -m pytest tests/unit -q` → **2,883 passed · 80 skipped · 실패 0** · subtests 17,518 passed (`GIT_CONFIG_COUNT` 제거한 프로세스, §7 09-1과 같은 방식). §10의 1 failed는 #150으로 해소됐다.
- 실DB·실LLM 상담, 브라우저, React 테스트·빌드, Django 테스트, 린트는 이번 회차 **미실행**.

**#122는 Open 유지.** FAIL 3건(#148 45세 의미, #75 검색 후보, #97 RQ031)과 BLOCKED 1건(#39)이 남아 있다. 각 수정이 dev에 병합되면 민지가 같은 입력으로 재검증하고 이 절의 판정을 갱신한다.

## 12. 2026-11-27 KST · dev `4708009` #103 세종·FAQ 상담·화면 재확인

기준 [dev `4708009`](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/commit/4708009db1ef479f29bd542f342da3d67cd9429f) (PR #136·#150·#147 병합, GitHub `dev`·`origin/dev`·실행 HEAD 일치). 제품 코드·계약은 바꾸지 않았다. 별도 worktree에서 FastAPI :18304(목록·상담 공용), React :18305를 띄웠다. R3D verify B2(Neo4j :56787·Qdrant :56756)는 꺼져 있던 기존 컨테이너를 `docker start`로만 다시 켰다(초기화·재생성 없음). 릴리스 `1.4.0-candidate`, manifest `b31307223f7334ffb7588d55670318d07d36e3fc18a78f62e8c961fdad04f3da`. 프로필은 모두 가상(27세, 소득 공란)이다. 실제 상담 호출은 API 14회 + 브라우저 1회, **모두 HTTP 200, `is_sample=false`**.

| 범위 | 입력 | 결과 | 판정 |
| --- | --- | --- | --- |
| #130 저장 응답 재생 | [PR #130](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/130) 저장 응답의 세종 1·FAQ 3건을 LLM·네트워크 호출 없이 `align_application_links`에 재생 | 세종: "신청 URL은 세종시 홈페이지로 제시되어 있습니다[1]" → "세종시 위원회 청년참여 확대: 직접 신청 링크는 확인되지 않았어요. 신청 방법은 공식 공고에서 확인해 주세요. 현재 접수 여부는 공식 공고에서 확인해 주세요. [1]"로 바뀜. FAQ 3건은 바뀌지 않음(서울 청년수당의 정상 신청 안내도 유지). [재생 기록](assets/issue103-4708009/replay-130.json) | PASS |
| 세종 신청 버튼 미표시 (화면) | React 목록에서 '세종시 위원회' 검색 → 카드 펼침, 이어서 '내 조건으로 확인하기' 실제 상담 | 목록 카드: 신청하기류 버튼·링크 0개. 링크는 '원문 보기'·'공식 원문에서 서류 확인'(온통청년, 새 탭, `noopener noreferrer`)과 관계 지도뿐. 상담 화면에도 신청하기류 0개, `sejong.go.kr` 링크 0개. 응답 `official_apply_url=null`·`reception_status=unknown`. [DOM·응답](assets/issue103-4708009/browser-sejong.json) · [화면](assets/issue103-4708009/sejong-selected-browser.jpg) | PASS |
| 홈페이지를 신청 주소로 오설명 방지 (실제 LLM) | 세종 정책이 검색된 응답 7건: 선택 상담(서울) 2, 선택 없이 질문(지역 공란 2·세종 2), 브라우저 1 | 7/7 모두 세종 홈페이지를 신청 주소·신청 경로로 단정하지 않음. "직접 신청 링크는 확인되지 않았어요" 6/7, 나머지 1건은 "신청 URL은 확인되지 않았어요"로 의미 같음 | PASS |
| 보정 문구 겹침 (Pipeline) | 위 응답과 서울 프로필 세종 질문 | 4건에서 "…확인해 주세요., 실제 신청 페이지로…"처럼 **마침표 뒤 쉼표와 같은 안내 반복**이 그대로 답변·화면에 노출(세종 선택 상담 2회차, 브라우저, 서울 프로필의 `POL_009` 보정 2/2). 아래 재현처럼 LLM이 "~제시되어 있지만, 실제 신청 페이지로 확정할 수 없다"고 이미 유보한 문장도 `align_application_links`가 쉼표 앞 절만 바꾸고 쉼표는 남긴다. 사용자가 읽는 문장이 깨지지만 사실 오안내는 아님 | **FAIL** (Pipeline, 새 Generator 오류 아님) |
| 접수 미확인 합의 문구 (#147) | `reception_status=unknown`인 세종·국세청 감면 응답 9건 | "현재 접수 여부는 공식 공고에서 확인해 주세요" 그대로 5/9(이 중 2건은 Pipeline 보정이 넣은 문장). 나머지 4/9는 **문구 없음 3건**(세종 프로필 2/2, 국세청 2회차) + **금지된 바꿔 쓰기 1건**(지역 공란 2회차 "현재 접수 여부도 공식 원문에서 확인되지 않았습니다"). 접수 중·마감·상시 신청으로 추정한 응답은 0건 | **FAIL** (Generator) → §12-1에서 수정 후 8/8 PASS |
| FAQ 적용 기간 | "모두의 카드 한시 상향 혜택은 언제까지 적용돼?" 2회 | 2/2 "2026년 4월 1일부터 2026년 9월 30일까지", 인용 `DOC_STG_MOLIT_001_FAQ_2026`. 신청 링크 없음 안내도 합의 문구 | PASS |
| FAQ 2건 회귀 | 2011년 이전 중소기업 취업자 감면 2회 · 서울시 청년수당 공고 위치 2회 | 국세청: 2/2 "받을 수 없음", 인용 `DOC_STG_NTS_001_FAQ_2026`. 서울: 2/2 청년몽땅정보통 공지사항, 인용 `DOC_STG_SEOUL_001_FAQ_2026`, 정상 신청 주소·마감 상태 유지 | PASS |
| #145 링크 도착 재사용 | 이번 응답의 세종·FAQ 정책 카드 `source_url`, 서울 `official_apply_url`, 세종·FAQ 인용 URL(중복 제거 10개) | 10/10 HTTP 200, 리다이렉트 없이 같은 URL. 온통청년 2개는 렌더링 후 제목에 정책명 확인, 국세청은 본문에 '중소기업취업자 소득세 감면' 확인. [도착 기록](assets/issue103-4708009/link-landing.json) | PASS |

**세종 질문의 검색 차이.** #130과 같은 질문을 서울 프로필로 보내면 2/2 모두 세종 정책이 검색되지 않고 `POL_009`·`POL_STG_SEOUL_001`만 나온다. 답변은 "세종 정책 원문은 이번 입력에서 확인되지 않았다"고 정직하게 안내했다. 지역 필터(`filters={"region": 프로필 시·도}`)는 #130 당시 코드(`3970a97`)에도 있었으므로 현재 설계상 정상 동작으로 보인다. #130 기록은 요청별 프로필을 따로 남기지 않아 당시와 결과가 다른 이유는 확인하지 못했다. 그래서 세종 판정에는 지역 공란·세종 프로필과 선택 상담 결과를 썼다.

**보정 문구 겹침 재현(가상 입력, LLM 호출 없음).** `align_application_links("또한 신청 URL은 세종시 홈페이지로 제시되어 있지만, 실제 신청 페이지로 확정할 수 있는 정보는 아닙니다[1].", …)` → "세종시 위원회 청년참여 확대: 직접 신청 링크는 확인되지 않았어요. 신청 방법은 공식 공고에서 확인해 주세요. 현재 접수 여부는 공식 공고에서 확인해 주세요., 실제 신청 페이지로 확정할 수 있는 정보는 아닙니다[1]." 브라우저 응답과 같은 문장이 나온다. `CAUTION`이 "확정할 수 없"을 유보 표현으로 보지 않고, 바꾼 절 뒤의 쉼표 구분자를 그대로 이어 붙이는 것이 원인으로 보인다(추정, 코드 미수정).

**기타 관찰(판정 제외).** 세종 프로필 2회차 답변이 다른 정책 `POL_GOV_059`(세종시 청년 행정인턴)를 "같은 이름의 다른 정책"이라고 표현했다(이름이 다름). `POL_GOV_059`의 `official_apply_url`이 `https://www.sejong.go.kr`(시 홈페이지)로 들어 있어 데이터 확인이 필요해 보인다. `POL_STG_SEOUL_001` 카드 `source_url`이 질문에 따라 청년몽땅정보통 소개 페이지·온통청년으로 다르게 나온다(둘 다 도착 PASS, 의도 여부 미확인).

**후속 전달.**
- 소희(Generator): `unknown` 합의 문구 누락 3건·바꿔 쓰기 1건. #147에서 "그대로 쓰세요"를 넣은 뒤의 새 오류다. 질문·프로필·응답 전문은 [live-ask.json](assets/issue103-4708009/live-ask.json)의 `checks.unknown_phrase_exact=false` 행. → 프롬프트만으로는 막지 못해 이 PR에서 Pipeline 보정으로 고쳤다(§12-1). 소희에게는 동작 변경 공유만 한다.
- 지인(Pipeline, #136 `application_links.py` 작성): 보정 문구 겹침 4건과 위 재현 입력. Generator 오류가 아니므로 소희 전달 대상에서 뺐다.

**실행하지 않음.** K-패스 6표기 목록 API·UI(이번 범위 밖), 모바일·다크 모드, Django 상세, 전체 Python·React 테스트·빌드·린트. LLM 답변은 실행마다 달라지므로 위 비율은 이번 표본 기준이다.

**재현.** [재현 명령](#재현-명령)과 같게 기동하되 React 목록·상담을 모두 :18304에 연결한다. 질문은 [live-ask.json](assets/issue103-4708009/live-ask.json)의 `question`·`selected_policy_id`·`profile_sample_only`를 그대로 `POST /api/ask`(`history: []`)로 보낸다.

### 12-1. 접수 미확인 합의 문구 보정 (이 PR의 코드 수정)

§12의 Generator FAIL은 프롬프트 규칙(#147)이 있는데도 실제 LLM이 문구를 빼거나 바꿔 쓴 경우다. 프롬프트를 더 세게 써도 실행마다 달라질 수 있어, 생성 직후 Pipeline에서 합의 문구를 보장하도록 고쳤다. 계약은 [ask_contract.md §7 9번](../api/ask_contract.md)에 적었다.

- **코드:** [`backend/rag/reception_notice.py`](../../backend/rag/reception_notice.py)의 `ensure_unknown_reception_notice`를 기존 신청 링크·Checker 보정 다음에 실행한다. 답변이 인용한 정책 중 `reception_status=unknown`인 정책에만 적용한다.
  - 접수 여부를 '확인할 수 없다'로 바꿔 쓴 짧은 문장(인용 번호 제외 60자 이하) → 합의 문구로 바꾸고 인용 번호 유지
  - 조사만 바뀐 문구("접수 여부**도** 공식 공고에서 확인해 주세요") → 그 자리에서 "여부**는**"으로 맞춤
  - 그래도 문구가 없으면 답변 끝에 새 문단으로 덧붙임. 다른 정책도 인용한 답변이면 "정책명: …"을 붙여 앞 문단의 다른 정책 안내로 읽히지 않게 함
  - 인용하지 않은 정책, `open`·`closed`·`before` 정책, 모집 일정 설명은 그대로 둠
- **기존 테스트 기대값 변경(4개 파일):** `test_hybrid_ask_fixture.py`, `test_issue103_actual_response_replay.py`, `test_issue103_guidance.py`, `test_issue103_review_feedback.py`가 "본문이 생성 원문과 완전히 같다"를 확인하던 부분을, 원문 보존 + 합의 문구 추가(또는 '여부도'→'여부는')로 바꿨다. 신청 링크 보정에 대한 기존 기대(링크 미확인 문구, 인용 유지, 502 조건)는 바꾸지 않았다.
- **새 테스트:** [단위 12개](../../tests/unit/test_issue103_unknown_reception_notice.py) · [API 3개](../../tests/integration/test_issue103_unknown_reception_api.py). 모두 가상 정책 또는 동결 릴리스 + 가상 LLM 출력이다.
- **회귀:** `pytest tests/unit tests/integration` — 수정 전(dev `4708009`, 별도 worktree) 3,229 passed · 130 skipped · 실패 0, 수정 후 3,245 passed · 129 skipped · 실패 0. skip 1개 차이는 실행 위치(별도 worktree ↔ 기본 작업 폴더)의 데이터 파일 차이로 보이며 원인은 확인하지 않았다.
- **#139(자녀 월령, 미병합 `bafdf65`)와 함께:** 두 PR이 `pipeline.py`·`ask_contract.md`를 함께 고치지만 서로 다른 위치라 `git merge-tree` 충돌 0. 임시로 합친 상태에서 `pytest tests/unit tests/integration` 3,328 passed · 130 skipped · 실패 0.
- **저장 응답 재생:** §12의 실패 4건(`live-ask.json`)을 새 함수에 다시 넣어 4/4 합의 문구가 들어가는 것을 확인했다.
- **실제 LLM 재확인:** 같은 R3D·같은 질문·같은 가상 프로필로 8회(세종 지역 공란·세종 프로필 각 2, 국세청 2, 세종 선택 상담 2). **HTTP 200 8/8, 합의 문구 8/8**, '여부도' 잔존 0. [재확인 기록](assets/issue103-unknown-notice/live-recheck.json)
- **남은 문제:** 보정 문구 겹침(`".,"`)이 재확인 8회 중 1회(세종 선택 상담) 다시 나왔다. #136 신청 링크 보정 쪽 문제라 이 PR에서는 고치지 않았다(지인 후속).

## 13. 2026-11-27 KST · dev `0cb19f6` K-패스 6표기 목록·인천 연령·출처 재확인

기준 [dev `0cb19f6`](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/commit/0cb19f6) (PR #151 병합). **이 PR의 §12-1 수정은 포함하지 않은** dev 그대로다. 별도 worktree에서 FastAPI :18304(목록·상담 공용), React :18305, R3D verify B2(§12와 같은 컨테이너), 릴리스 `1.4.0-candidate`·manifest `b31307223f7334ffb7588d55670318d07d36e3fc18a78f62e8c961fdad04f3da`. 실제 상담 5회, 모두 HTTP 200·`is_sample=false`.

### 13-1. K-패스 6표기 목록 검색 (05-1)

| 입력 | `GET /api/policies?q=` | React 검색창 | 판정 |
| --- | --- | --- | --- |
| K-패스 · K패스 · k패스 · k-패스 | 각 1건 `POL_STG_MOLIT_001` | 각 '정책 1개', 카드 '모두의 카드(K-패스) (대중교통비 환급지원)' | **PASS** 4/4 |
| 모두의 카드 · 모두의카드 | 각 2건 `POL_STG_MOLIT_001`·`POL_BOK_075` | 각 '정책 2개', 위 카드 + '대중교통비 환급 지원(모두의카드)' | **PASS** 2/2 (`POL_BOK_075`는 이름에 '모두의카드'가 있어 #136 보고서 기대와 같음) |

- 범위 밖 관찰: 'K‐패스'(U+2010 하이픈)는 1건으로 찾지만, 전각 'Ｋ－패스'는 0건이다(전각 문자 정규화 없음). '-'만 입력은 0건(#136 설계). React 콘솔에는 연결 거부(`ERR_CONNECTION_REFUSED`) 기록이 남아 있었는데, 같은 탭에서 앞선 회차 서버를 끈 동안의 재연결 시도로 보인다. 이번 회차의 목록 요청 `GET /api/policies`는 200이었다.
- [API·React 기록](assets/issue122-0cb19f6/kpass-6-spellings.json) · [화면](assets/issue122-0cb19f6/kpass-react-search.jpg)

### 13-2. 인천 `POL_STG_ICN_001` 연령·출처 (05-6)

질문은 PR #140 실제 LLM 검증과 같다: "중소기업 재직청년 복지공유제 지원 지원할 수 있나요? 공식 신청 URL과 연령 근거를 알려주세요."(선택 상담, 지역 공란). DB 조건은 `COND_AGE_19_39`(근거 `DOC_STG_ICN_001_NOTICE_2026`, verified)이고, 정부24 문서는 18~39세로 적혀 있다(#140 §C).

| 나이 | API 나이 조건 / 종합 | 인용 문서 | 답변 | 판정 |
| --- | --- | --- | --- | --- |
| 18 | "19\~39세에 포함되지 않음" + 품질 보류 → `needs_check` / `needs_check` | GOV24 | "대상연령 18\~39세… 만 18세는 연령 기준에 포함" — DB 기준(19\~39)과 충돌을 설명하지 않고 포함으로 안내 | 구조 PASS / **설명 FAIL** (#140 FAIL 유지) |
| 19 | 포함 / `needs_check` | NOTICE_2026·GOV24 | 18~39만 설명, 19세는 두 범위 모두 포함이라 결론은 맞음 | PASS (충돌 설명 없음) |
| 38 | 포함 / `needs_check` | NOTICE_2026·GOV24 | 원문 19\~39 · 요약 18\~39 차이를 설명하고 시작 연령 확정 불가로 안내 | **PASS** |
| 40 | 미포함 / `needs_check` | NOTICE_2026·GOV24 | "만 40세는 연령 기준에 맞지 않아 지원 대상에서 제외" — 두 범위 모두 40세 제외라 사실은 맞지만, 종합 보류(`needs_check`)보다 단정적 | PASS (관찰) |
| 미입력 | 미입력 / `needs_check` | NOTICE_2026·GOV24 | 나이·지역·재직 요건 확정 불가로 안내 | PASS |

- **신청 URL 오설명 (#140 FAIL 항목):** 5/5 모두 `official_apply_url=null`이고, 정부24 상세를 신청 주소로 설명한 답변은 0건이다. #136 신청 링크 보정이 반영됐다 → **PASS**.
- **출처:** 사업안내서 성격의 `DOC_STG_ICN_001_NOTICE_2026`을 4/5가 인용(18세만 GOV24 단독). 카드 '원문 보기'(`source_url`)는 5/5 모두 조례 문서 `DOC_STG_ICN_001_ORD`(law.go.kr)로, 같은 정책의 `SUPPORTED_BY` 문서지만 답변 인용과는 다르다(Pipeline이 첫 채택 문맥 URL을 카드에 쓰는 기존 설계). 세 문서 링크 모두 HTTP 200 도착(GOV24는 경로 끝 '/' 리다이렉트 1회) → **PASS**.
- **보정 문구 겹침 (Pipeline):** 4/5(18·19·38·40세)에서 "…확인해 주세요., …"가 나오고, 18·38·40세는 같은 보정 문장이 **두 번 반복**됐다. §12의 지인 후속과 같은 원인으로 보이며 더 심한 사례다 → **FAIL**.
- [요청·응답 전문과 링크 도착](assets/issue122-0cb19f6/icn-age-source.json)

**후속.** 18세 연령 충돌 설명은 #140의 기존 FAIL이 그대로 남은 것이라 새 Generator 오류가 아니다(데이터 담당의 18/19세 기준 확인이 먼저, #140 §후속 1). 보정 문구 두 번 반복은 §12 지인 후속에 사례로 더한다.

### 13-3. 인천 React 상담 화면 · 390px 다크 모드 · 전체 테스트

| 범위 | 결과 | 판정 |
| --- | --- | --- |
| React 목록 카드 | 홈 '나이' 18 입력 후 '복지공유제' 검색 → 1건. 신청하기류 버튼 0개, 외부 링크는 정부24 '서류 원문'·'기준 원문'·'원문 보기'뿐 | **PASS** |
| React 실제 상담 (카드 '내 조건으로 확인하기', 18세) | `POST /api/ask` 200, `is_sample=false`. 질문 칩 '18세'. 답변이 "만 18세는 원문에 적힌 19~39세 기준에 맞지 않아 나이 조건은 충족하지 않습니다"로 API 조건과 일치. 신청하기류 0개, 정부24 링크를 신청으로 표시한 곳 0개. 근거 출처 2개(NOTICE_2026·GOV24) 렌더링 | **PASS** (연령·신청 주소·출처) |
| 같은 화면의 보정 문구 | "…직접 신청 링크는 확인되지 않았어요. 신청 방법은… 현재 접수 여부는… [1][2] 현재 접수 여부는… 직접 신청 링크는 확인되지 않았어요 [1][2]." — '.,'는 없지만 같은 안내가 연달아 반복 | **FAIL** (Pipeline, 13-2와 같은 후속) |
| 390×844 다크 모드 | 앱 테마 버튼으로 `data-theme=dark`. `scrollWidth=clientWidth=390`, 화면 오른쪽을 넘는 요소 0개. 근거 출처 카드 2개 323×96px로 화면 안 | **PASS** |
| Python 전체 (이 PR head `605eaf1`, 별도 worktree) | `pytest tests/unit tests/integration` **3,244 passed · 130 skipped · 실패 0** (§12-1의 3,245·129와 skip 1개 차이는 같은 실행 위치 차이) | **PASS** |
| React (같은 커밋, `frontend/`는 dev와 동일) | `npm run typecheck` 통과 · `npm run test` 21개 파일 **197 passed** · `vite build` 통과(500 kB 초과 청크 경고) | **PASS** |

- 13-2의 API 직접 호출(질문 "…지원할 수 있나요? 공식 신청 URL과 연령 근거를 알려주세요.")에서는 18세를 포함으로 잘못 안내했지만, React 카드 버튼 질문("…지원 대상이랑 신청 방법, 필요한 서류 알려줘")에서는 맞게 안내했다. 질문·실행에 따라 결과가 달라지므로 18세 연령 설명 FAIL은 유지한다.
- [화면 기록](assets/issue122-0cb19f6/icn-react-browser.json) · [데스크톱](assets/issue122-0cb19f6/icn-react-18-desktop.jpg) · [390 다크](assets/issue122-0cb19f6/icn-react-18-390-dark.jpg) · [390 다크 출처](assets/issue122-0cb19f6/icn-react-18-390-dark-sources.jpg)

**실행하지 않음.** 전각 문자 정규화, 린트(저장소에 ESLint·ruff 설정 없음), Django 테스트(이 PC Python에 Django 미설치).

## 14. 2026-11-27 KST · 보정 문구 겹침·반복과 인천 18세 나이 결론 수정

§12·§13에서 FAIL로 남긴 두 가지를 이 PR에서 고쳤다. 담당(지인 Pipeline·소희 Generator) 확인 전에 민지가 먼저 수정했고, 팀에는 PR 코멘트로 알린다.

**원인.**
- **겹침·반복:** `application_links.py`가 답변을 쉼표 단위 절로 나눠 웹 신청 단정을 보정 문장으로 바꾼다. LLM이 "신청 URL은 정부24 상세 페이지로 안내되어 있고, 홈페이지에서 온라인으로 신청할 수 있습니다"처럼 두 절에 걸쳐 쓰면 두 절이 각각 같은 보정 문장이 되고, 원래 쉼표 구분자가 그대로 붙어 "…확인해 주세요., …"가 됐다.
- **18세:** 근거 문맥에 정부24 구조화 요약(18\~39세)과 사업안내문(19\~39세)이 함께 들어가 LLM이 18\~39세를 따라 "만 18세는 연령 기준에 포함"으로 답했다. Checker 나이 판정은 "만 19\~39세 기준에 입력한 만 18세가 포함되지 않습니다"였다. 기존 8번 정렬은 접수·전체 자격 단정만 보고 나이 결론은 보지 않았다.

**나이 기준 원문 확인(2026-11-27, 화면 열람만, 파일 다운로드 없음).** 인천청년포털 공지 msg_seq=491 첨부 기업안내문(연장) 미리보기 "③ 서해구‧검단구 청년 (…19\~39세)", 국가법령정보센터 「인천광역시 서해구 청년 기본 조례」 제2조 "'청년'이란 19세 이상 39세 이하의 사람을 원칙으로 하되…", 정부24 서비스 상세 화면에는 연령 표기 없음. 18\~39세는 정부24 API 원본의 '구조화 지원조건 요약'에만 있다. DB 기준 19\~39세가 원문과 맞다. 조례 제2조는 릴리스 문서(`DOC_STG_ICN_001_ORD`, 제9조·제12조만 수록)에 없고, 나이 조건 관계는 검수 대기(데이터 품질 보류) 상태다 → 반석 확인 대기(릴리스·DB 재적재가 필요해 이 PR 범위 밖).

**수정.**
- `backend/rag/application_links.py`: 같은 정책 보정 문장은 한 답변에 한 번만, 뒤의 같은 정책 절은 인용만 남김. 보정 문장 뒤 쉼표·세미콜론은 공백으로. 답변에 이미 접수 미확인 문구가 있으면 접수 문구를 덧붙이지 않음.
- `backend/rag/reception_notice.py`: "접수 여부는 현재 공식 공고에서…"(어순만 다름)도 합의 문구로 맞춤.
- `backend/rag/age_verdict.py`(신규) · `pipeline.py`: 입력 나이 결론이 Checker 나이 판정과 반대인 절만 판정 문장으로 바꿈(계약 §7 10번). 나이 조건 하나·OR/NOT 없음·Checker 사유 형식일 때만.
- `docs/api/ask_contract.md` §7 9번 보충, 10·11번 추가(공통 계약 문서).
- 테스트: `tests/unit/test_issue122_notice_overlap_age_verdict.py` 신규 9개. `tests/integration/test_issue103_guidance.py` 1곳은 쉼표가 공백으로 바뀐 것에 맞춰 검사 위치를 '유효 문장 앞부분'으로 바꾸고 '.,'·'.;' 없음 검사를 더함.

**검증.**

| 범위 | 결과 | 판정 |
| --- | --- | --- |
| 재현 입력(§13 형태, 수정 전 `0913fcd` ↔ 수정 후) | 두 절 신청 안내: 보정 문장 2→1, '.,' 있음→없음, 접수 문구 3→1. '…주세요., 실제 신청 링크…': '.,' 없음. 문단 줄바꿈 유지 | **PASS** |
| 기록된 인천 5회 응답 본문으로 나이 보정 재생 | 18세만 "입력하신 만 18세는 연령 기준(만 19~39세)에 포함되지 않고"로 바뀜. 원문 범위 설명·유보 절 유지. 19·38·40세·미입력 변경 0 | **PASS** |
| `pytest tests/unit tests/integration` (별도 worktree) | **3,253 passed · 130 skipped · 실패 0** (`0913fcd` 3,244 + 신규 9) | **PASS** |
| 실제 LLM 재확인 (R3D verify B2, §13-2와 같은 질문·가상 나이 18·19·38·40·미입력, FastAPI :18310) | HTTP 200 5/5, `is_sample=false`, `official_apply_url=null` 5/5. '.,' **0/5**(수정 전 4/5), 보정 문장 자체 반복 0/5, 접수 문구 5회 중 4회 1번·19세 2번(LLM이 상태 문장과 본문에 직접 두 번 씀). 18세 답변은 이번 실행에서 LLM이 처음부터 "19~39세 기준과 맞지 않아"로 답해 나이 보정이 동작할 일이 없었다 | **PASS** ('.,'·보정 반복) / 18세는 재생 테스트로 확인 |

- [실제 LLM 요청·응답 전문](assets/issue122-notice-age/icn-live-recheck.json)
- **PR #153 합침:** 같은 나이 보정을 별도로 올린 PR #153(`9acac44`, 닫음)의 테스트 `tests/unit/test_age_verdict_alignment.py`(12개)·`tests/integration/test_age_verdict_api.py`(4개, 동결 릴리스의 실제 인천·POL_005 조건 트리)와 [재생·실제 LLM 기록](assets/issue122-age-verdict/replay-and-live.json)을 옮겼다. 기록: 저장된 실제 응답 중 입력 나이가 있는 79건을 재생해 오답 3건(인천 18세 1, POL_005 76세 2)만 바뀌고 76건은 그대로, 실제 LLM 7회 HTTP 200. 문구는 '확인된 연령 기준' 대신 '연령 기준'(검수 대기 조건이라 '확인된'을 뺌)으로 맞췄고, 19세 통합 테스트는 접수 합의 문구가 끝에 붙는 것까지 기대하도록 고쳤다. 옮긴 뒤 `pytest tests/unit tests/integration` **3,269 passed · 130 skipped · 실패 0**.
- **POL_005 76세:** 현재 R3D에서는 품질 보류로 `exclusion_reasons`가 전달되지 않아 이 보정이 동작하지 않는다(#78 합의: 종합 `ineligible`일 때만 사유 전달). §8 FAIL은 그대로다.
- **남은 것:** LLM이 직접 쓴 "직접 신청 링크는 확인되지 않았어요."와 보정 문장이 한 답변에 함께 나오는 경우(19세·미입력, 각 2회)는 같은 문장의 '보정 반복'이 아니라 그대로 두었다. "정부24 상세 페이지에서 신청할 수 있습니다"처럼 '홈페이지·신청 URL' 표현이 없는 신청 경로 단정은 기존 패턴에서 잡지 못한다(재현 입력에서 확인, 실제 5회에는 없음). 40세 "지원 대상에서 제외"는 두 기준 모두 40세 미포함이라 나이 판정과 방향이 같아 바꾸지 않았다(#78 표현 기준 확인은 소희와 함께).

**실행하지 않음.** React 화면(`frontend/` 변경 없음), Django, 린트(설정 없음), 데이터 검수 대기 해제·조례 제2조 추가(릴리스·DB 재적재 필요).

## 15. 2026-11-28 KST · 최종 재검증 (dev `b5617b2`)

기준 [dev `b5617b2`](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/commit/b5617b2) — [PR #161](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/161)(링크 보정 중복·종합 미충족 표현)·[#163](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/163)(여러 정책 답변 링크 안내·목록 줄 보정)·[#162](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/162)(#75 분야 나열 질문 검색 보충) 병합 후. 제품 코드·계약·데이터는 바꾸지 않았다(데이터 동결). 별도 worktree에서 FastAPI 세 개를 띄웠다: 정상 :18360(R3D verify B2, Neo4j :56787·Qdrant :56756), 검색 DB에 닿지 않는 포트로 설정한 :18362, 릴리스 사본을 쓰는 :18363. 실행 중인 컨테이너는 멈추거나 초기화하지 않았다. React는 dev와 `frontend/`가 같은 worktree에서 :18361로 띄웠다. 릴리스 `1.4.0-candidate`, 정책 249건, manifest `b31307223f7334ffb7588d55670318d07d36e3fc18a78f62e8c961fdad04f3da`. 프로필은 모두 가상이다. 실제 LLM(`gpt-5.4-mini`) 상담 30건 모두 **HTTP 200, `is_sample=false`**.

- [요청·응답 전문](assets/issue122-b5617b2/final-api.json) · [React 상담 기록](assets/issue122-b5617b2/browser-multi-29.json) · [React 화면](assets/issue122-b5617b2/multi-29-react.jpg)

### 15-1. §11에서 남긴 항목의 최종 판정

| 항목 | 이전 | 이번 결과 | 판정 |
| --- | --- | --- | --- |
| 03-2 `POL_GOV_042` 45세 종합 판정 의미 | FAIL | 질문 2종×2회, 4/4가 "만 45세는 대상 연령(만 18세 미만)에 해당하지 않아 신청 대상으로 보기 어렵다/신청할 수 없다"로 Checker 종합 `ineligible`과 같은 방향. "전체 자격은 확정할 수 없다" 미확정 안내 0/4 | **PASS** |
| #75 29세 교육비·구직·교통 검색 후보 | FAIL | API 4회(지역 공란 3·서울 1) 모두 후보에 교육(`POL_BOK_024`·`POL_BOK_020`)·구직(`POL_BOK_099` 취업취약계층 고용지원)·교통(`POL_BOK_075` 대중교통비 환급) 포함, 본문도 세 분야를 모두 다룸. React 1회: 카드 5개에 세 분야 모두, 근거 출처 4개가 각 정책 원문(WLF00001103·1172·5440·1089)과 일치 | **PASS** |
| RQ031 조업일수 60일 경계 5문항 (#97) | FAIL (통과 1·부분 2·실패 2) | [재검증 보고서](issue97-rq031-r3d-retest-20261125.md)의 채점 기준으로 **통과 5/5**. 5문항 모두 고시(`DOC_GOV_006_MOF_NOTICE_2024`) 인용, 60일 이상·TAC 30일, 59일 미충족·60·61일 충족, 정부24 '60일 이하' 문구의 포함 관계(59·60 포함, 61 미포함) 정확, 지급제한·최종 자격은 유보 | **PASS** (1회 실행, 반복 안정성 미검증) |
| 04-3 `child_age_months` API 연결 (#39) | BLOCKED | **API:** Checker 사유가 10·24개월 포함, 25개월 미포함, 생략 시 '월령 확인 필요'로 바뀜(값 전달 확인). 잘못된 값 -1·1.5·"a"·"24"·true 5/5 HTTP 422, 입력값 미노출. **본문:** 10·25개월·생략은 Checker와 같은 방향. **24개월은 LLM이 원문 '24개월 미만'을 따라 "24개월 미만에 포함되지 않아 대상에서 제외"로 답해 Checker(LTE 24, #39 합의)와 반대** 1/1 | API **PASS** · 24개월 답변 **FAIL** → 이 PR에서 수정 후 **PASS**(15-2) |
| 04-1 `POL_005` 76세 직접 질문 (#78) | FAIL | 질문 2종×2회, 4/4가 "75세 이상 지원 제외 기준에 해당"으로 안내(이전 '나이 기준 충족' 오답 0/4). Checker는 품질 보류로 종합 `needs_check`·`exclusion_reasons=null`이라 카드는 일반 경고(#78 합의: 확정 `ineligible`일 때만 사유 전달) | **PASS** (본문) |
| 05-4 #102 보류 누락 예시 4건 | BLOCKED | 4/4 종합 판정이 '충족'으로 나오지 않음(종합 `needs_check` 3 · `ineligible` 1). 개별 나이 조건은 원문 범위대로 판정(`POL_GOV_011` 12~24세에 30세 미포함, `POL_GOV_016` 19세 이상에 30세 포함). #102 품질 플래그 재생성은 데이터 동결로 하지 않았다 | **PASS** (종합 판정 기준) · 조건별 보류 표시는 미적용 |
| 05-6 인천 `POL_STG_ICN_001` 18·19·38·40·미입력 | 18세 FAIL · 겹침 FAIL | 18세 "19~39세에 포함되지 않아 연령만 보면 대상 아님", 40세도 미포함으로 안내. 보정 문구 '.,' 0/5, 보정 문장 반복 0/5 | 나이·겹침 **PASS** |
| 08-4 실제 DB 중단·릴리스 손상 | 미실행 | 검색 DB 중단: `POST /api/ask` 503 `SEARCH_BACKEND_UNAVAILABLE`, 같은 서버 `GET /api/policies` 200(릴리스 파일). 릴리스 손상: 정상 200 → 정책 파일 한 줄 추가(해시 불일치) 503 `POLICY_CATALOG_UNAVAILABLE` → 원복 200 | **PASS** |
| 06-3 잘못된 요청 | — | 8종(history 누락, 빈 질문, 나이 문자열·121, 소득 음수, 정책 ID 형식, history role, JSON 문법 오류) 모두 422 `INVALID_REQUEST`, 입력값 미노출 8/8 | **PASS** |
| 01-1 목록·데이터 버전 | — | 249건, `1.4.0-candidate`, manifest 위와 같음 | **PASS** |

**여러 정책 답변 링크 안내(PR #163).** 실제 LLM 16건(세종 복수·직업훈련·분야 나열·청년 주거/일자리 각 4회)에서 목록 기호 사라짐·주어 없는 줄·문장 중간 정책명·한 문장 안 링크 안내 중복 0건([PR #163 코멘트](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/pull/163)). 이 중 1건은 HTTP 504(검색 또는 LLM 시간 초과)였고 같은 질문 5회 재실행에서 재현되지 않았다.

### 15-2. 이번에 새로 확인한 문제와 이 PR의 수정

| 문제 | 재현(수정 전) | 원인 | 수정 | 수정 후 실제 LLM |
| --- | --- | --- | --- | --- |
| 자녀 월령 24개월 답변이 Checker와 반대 | 04-3 24개월 1/1 "24개월 미만에 포함되지 않으므로, 이 기준만 보면 대상에서 제외". 원문에 '24개월 미만 아이'와 '생후 24개월까지 지원'이 함께 있고 데이터·Checker는 LTE 24(#39 합의) | Generator가 원문 한 표현을 따라 Checker와 다른 결론 | `backend/rag/age_verdict.py` `align_child_month_verdicts`: 나이 결론 보정(계약 §7 10번)과 같은 기준으로 '입력한 월령' 결론 절만 Checker 판정 문장으로 바꾸고, 그 결론을 이어 받는 절('이 기준만 보면 … 제외')은 뺌. 기준 설명·유보 절은 그대로 | 24개월 3/3 '포함'(제외 0/3), 10개월 3/3·25개월 3/3 Checker와 같은 방향 |
| LLM이 입력 데이터의 값 `null`을 사용자 문장에 노출 | 05-6 2/5("정책 카드의 신청 주소도 null이라", "공식 신청 URL이 null이라") | 프롬프트가 내부 필드명·상태 코드만 금지하고 값 표기는 금지하지 않음. `official_apply_url: null`을 그대로 읽음 | `ai/prompts/system_prompt.py`: null·None·true·false 같은 값 표기를 answer에 쓰지 않도록 추가 | 19건 중 `null`·`None` 0건 |
| 한 정책 답변에서 LLM이 링크 미확인을 두 번 씀 | 05-6 3/5(18·38·40세). 둘째 문장에 다른 설명이 붙어 반복 제거 기준(80자 이하·머리말 20자 이하)에 걸리지 않음 | 프롬프트가 null 안내 문구만 지정하고 횟수는 정하지 않음 | 같은 규칙에 '정책마다 한 번만, 같은 뜻 문장 덧붙이지 않기' 추가 | 19건 모두 링크 미확인 언급 1회 |

- 수정 후 실제 LLM: dev `b5617b2` + 이 PR 코드, FastAPI :18370, R3D verify B2, `POL_GOV_050` 10·24·25개월 각 3회 + 인천 18·19·38·40·미입력 각 2회 = 19건, **모두 HTTP 200·`is_sample=false`**. [요청·응답 전문](assets/issue122-b5617b2/fix-recheck.json)
- 인천 18·40세 4건 중 3건은 이번 실행에서 LLM이 나이 결론을 "확정할 수 없다"로 유보했다(Checker와 반대 결론 0건). 유보는 나이 보정 대상이 아니다(계약 §7 10번).
- 오늘 받은 실제 자녀 월령 답변 6건(§15-1 3건, 오전 회차 3건)에 새 보정을 적용하면 틀린 24개월 1건만 바뀌고 나머지 5건(맞게 '포함된다'고 쓴 24개월 1건 포함)은 그대로다.
- 프롬프트(`ai/prompts/system_prompt.py`)는 소희 담당, Pipeline 보정은 지인 담당 영역이라 PR에서 확인을 요청한다.

### 15-3. 실행한 검증

- `pytest tests/unit tests/integration` (dev `b5617b2` worktree) → **3,546 passed · 130 skipped · 1 xfailed · 실패 0** · subtests 17,969 passed
- 15-2 수정 후 같은 명령 → **3,554 passed · 130 skipped · 1 xfailed · 실패 0** (신규 `tests/unit/test_child_month_verdict.py` 6개, `tests/integration/test_age_verdict_api.py` 자녀 월령 2개, 프롬프트 문구 검사 갱신). 24개월 API 테스트는 Pipeline 연결을 빼면 실패함을 확인했다.
- 실제 LLM 상담 30건(위 표), 오류 경로 API 14건, React 상담 1회(데스크톱 1024px).
- 실행하지 않음: Django SSR(`web_ssr` 변경 없음), 모바일·다크 모드 재확인(§12·§13 이후 `frontend/` 변경 없음), 린트(설정 없음), 반복 안정성(RQ031·45세는 1~2회).

**#122 판단.** §11에서 남긴 FAIL 3건(45세 의미, #75 검색 후보, RQ031)과 BLOCKED 2건(자녀 월령 API, #102 예시)은 이번 회차에서 모두 PASS(05-4는 종합 판정 기준)로 바뀌었다. 08-4도 실행했다. 이번 회차에 새로 찾은 답변 표현 문제 3건은 이 PR에서 고치고 실제 LLM 19건으로 다시 확인했다(15-2). 남은 FAIL·BLOCKED 없이 #122의 완료 기준(PASS/FAIL/BLOCKED 표, 데이터 버전, 실행 명령, 응답 샘플, 오류 재현)을 채운다. 반복 안정성(RQ031·45세 1~2회)과 Django SSR·모바일 재확인은 실행하지 않은 범위로 남긴다.
