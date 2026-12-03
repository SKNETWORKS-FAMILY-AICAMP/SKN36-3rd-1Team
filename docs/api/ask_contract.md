# SSOK — RAG·조건 판정·LLM·API 공통 인터페이스 명세서

> **버전:** v1.21 · 2026-12-04 (v1.20 · 2026-11-30, v1.19 · 2026-11-30, v1.18 · 2026-11-29, v1.17 · 2026-11-29, v1.16 · 2026-11-29, v1.15 · 2026-11-29, v1.14 · 2026-11-29, v1.13 · 2026-11-28, v1.12 · 2026-11-28, v1.11 · 2026-11-28, v1.10 · 2026-11-28, v1.9 · 2026-11-27, v1.8 · 2026-11-26, v1.7 · 2026-11-26, v1.6 · 2026-11-26, v1.5 · 2026-11-22, v1.4 · 2026-11-17, v1.3 · 2026-11-17, v1.2 · 2026-11-17, v1.1 · 2026-11-10, v1.0 · 2026-11-07)
> **상태:** **MVP 통합 개발 기준(지인 정리본)**. 이 문서로 개발을 시작하되, 팀 전원 승인·구현·테스트 완료를 의미하지 않는다. 구현 중 변경이 필요하면 변경 사유와 영향 범위를 공유하고 문서·타입·테스트를 함께 수정한다.
> **v1.21 변경(2026-12-04 — 문서 정합 정리, 강민지, 팀 리뷰 대상):** 요청·응답 필드와 코드 동작은 바뀌지 않는다. 문서만 지금 코드에 맞췄다: §9 표의 LLM 호출 생략 기준을 '요청 마감까지 5초 미만'에서 '7초 미만'(최소 시도 5초 `MIN_LLM_ATTEMPT_SECONDS` + 후처리 여유 2초 `LLM_POST_PROCESS_MARGIN_SECONDS`, `backend/llm/generator.py`)으로 고치고, 코드에 이미 있던 오류 코드 `INVALID_SEARCH_INPUT`(422)·`INTERNAL_ERROR`(500)를 §9 표에 적었다(`backend/api/main.py` `ERRORS`).
>
> **v1.20 변경(2026-11-30 — #210 답변 보정 후속, 강민지, 팀 리뷰 대상):** 요청·응답 필드와 오류 코드는 바뀌지 않는다. §7 8번: v1.19에서 더한 높임말 단정("대상이세요"·"해당되세요"·"자격이 되세요")을 뺐다. "어르신이 지원 대상이십니다" 같은 제3자 설명과 "대상이세요?" 같은 질문까지 판정 문구로 바꿨고, 저장소에 기록된 실제 답변 330건에는 높임말 단정이 한 번도 없었다(시스템 프롬프트가 단정을 막음). §7 11번: 본문 URL은 URL에 쓰는 ASCII 글자까지만 읽어 바로 붙은 조사·서술어·굵게 표시를 지우지 않고, 공식·출처·근거 주소는 `#` 조각·호스트 대소문자 차이와 한글 원문·퍼센트 인코딩(대문자 16진수) 차이도 같은 주소로 보며 경로에 한글이 든 근거 URL(법령 원문 등)도 그대로 둔다. "신청 링크·주소"처럼 신청 안내로 보는 절에서는 스킴 없이 `www.`로만 쓴 주소도 바꾼다(v1.19의 "`www.` 주소는 바꾸지 않는다"는 실제 동작과 달라 고쳤다).
>
> **v1.19 변경(2026-11-30 — #197·#204 답변 보정 범위, 강민지, 팀 리뷰 대상):** 요청·응답 필드와 오류 코드는 바뀌지 않는다. 답변 본문 후처리 규칙만 코드에 맞춰 적었다. §7 8번: 자격 단정으로 보는 표현에 높임말로 사용자를 가리키는 단정("대상이세요"·"해당되세요"·"자격이 되세요")을 더했다. "청소년이 지원대상입니다"처럼 정책 대상을 일반적으로 설명하는 문장과 "신청하시면 지원받으실 수 있습니다" 같은 혜택 설명은 단정으로 보지 않는다. "제한 없이"·"수도권"처럼 유보 글자가 낱말 안에 든 말은 유보로 보지 않고, 붙여 쓴 '~지만'도 절 경계로 본다(#199). §7 11번: 전용 신청 URL이 있는 정책도 본문 URL이 그 정책의 공식 신청 주소·출처 URL·근거 원문 URL이 아니면 공식 신청 주소로 바꾼다(정책 하나만 가리키는 절만, #204). 문서 끝 「#76 공식 자격기준」 절: 정적 품질 목록을 적용하지 못한 응답(`STATIC_QUALITY_FLAGS_UNAVAILABLE`)은 원문 표기 오류 경고 여부를 알 수 없으므로 연령 항목을 내보내지 않는다(#203).
>
> **v1.18 변경(2026-11-29 — 조건 사유 코드, 강민지, 팀 리뷰 대상):** 응답 `policy_checks[].conditions[]`에 선택 필드 `reason_code`를 더했다(§8.3). 기존 응답과 호환된다(없거나 `null`이면 예전과 같다). 화면은 Checker 사유 문장(`reason`)을 글자 그대로 비교해 '나이 미입력'·'UNKNOWN 그룹'·'구조 오류'·'데이터 품질 보류'를 알아봤는데, 백엔드 문구가 바뀌면 조용히 깨졌다. 이제 Checker가 이 다섯 사유에 `missing_age`·`unknown_group`·`invalid_group`·`quality_requirement`·`quality_hold` 중 하나를 붙이고(값 목록은 `backend/eligibility/checker.py` `REASON_CODES` 한 곳), 그 밖의 사유는 `null`이다. 화면은 코드가 있으면 코드로, 없으면 지금처럼 문장으로 판단한다(fallback, `frontend/src/config/checkerReasons.ts`). 요청 필드·판정(`status`)·사유 문구·오류 코드는 바뀌지 않는다. §4.3 「조건 항목의 추가 키」 문장도 이 필드에 맞춰 고쳤다. `reason_code`는 화면 전용이며 Generator(LLM) 입력에서는 뺀다(내부 코드가 답변에 옮겨지지 않게).
>
> **v1.17 변경(2026-11-29 — 문서 정합 정리, 강민지, 팀 리뷰 대상):** 요청·응답 필드와 오류 코드는 바뀌지 않는다. 지금 코드와 맞지 않던 문장을 고쳤다: §8 실행 표의 백엔드 명령을 README와 같게(`--reload` 제거), 60초 제한 설명에 v1.16 요청 전체 마감(55초)을 반영, React `client.ts`가 오류 응답의 `detail.code`를 읽는다는 사실 반영, §11 제목을 실제 표 범위(T01~T26)로 맞춤. v1.9 변경 블록에 날짜를 적었다.
>
> **v1.16 변경(2026-11-29 — 요청 전체 마감·문서 정리, 강민지, 팀 리뷰 대상):** 요청·응답 필드와 오류 코드는 바뀌지 않는다. Pipeline이 요청마다 전체 마감 55초(`backend/core/deadline.py`, 화면 제한 60초 − 여유 5초)를 둔다. 마감까지 30초 미만이면 분야 보충 검색(§1-1 1번)을 건너뛰고 원래 검색 결과로 답한다. LLM 호출 시간은 `LLM_TIMEOUT_SECONDS`와 '남은 시간 − 2초' 중 짧은 쪽이고, 남은 시간이 5초 미만이면 호출하지 않고 `LLM_TIMEOUT`(504)을 돌려준다. 공급자 5xx·연결 실패 재시도도 마감 안에 다음 시도가 들어올 때만 한다(아니면 `LLM_UNAVAILABLE`). §8.3 화면용 조건 요약은 같은 확인 사항의 원본 사유를 한 줄로 합친 행도 받아들인다(Checker `summarize_conditions_for_display`를 연결해도 502가 나지 않음). §10 체크리스트·참조 코드 링크를 기본 브랜치 `dev`로 바꿨다(`main`은 11/17 이후 갱신되지 않음).
>
> **v1.15 변경(2026-11-29 — 범위 밖 질문 처리, 강민지, 팀 리뷰 대상):** 요청·응답 필드는 바뀌지 않는다. 검색은 항상 가장 가까운 정책을 돌려주므로 "오늘 저녁 메뉴 추천해줘" 같은 질문에도 원문이 붙어 `answered`와 관계없는 정책 카드·출처가 나갔다. 이제 LLM이 질문이 정부 지원 정책과 관계없거나 제공된 원문이 질문과 관계없다고 판단하면 `status="no_evidence"`를 고른다(LLM 출력 상태가 `answered`/`info`에서 `answered`/`info`/`no_evidence`로 늘어남). 이때 인용·`used_source_ids`·`follow_up_questions`는 비우고, 인용이 있으면 `LLM_OUTPUT_INVALID`로 거부한다. Pipeline은 기존 규칙대로 `citations=[]`, `policy_checks=[]`로 응답하고 화면은 고정 '근거 없음' 안내를 보여 준다(§9 상태 표).
>
> **v1.14 변경(2026-11-29 — #167 단독 단정문 대상 판단, 강민지, 팀 리뷰 대상):** 요청·응답 필드는 바뀌지 않는다. §7 8번에 "인용 하나만 붙은 단독 단정문" 규칙을 적었다. 여러 정책 답변에서 정책명 없이 인용 하나만 붙은 단독 단정문은 #23부터 중립 문구로 바꾸고 인용을 뺐다. 이제는 같은 문단의 다른 문장들이 인용한 정책이 하나뿐이고 그 정책이 이 문장의 인용과 같으면 그 정책 이야기로 보고 판정과 비교한다. 접수 중 정책의 "현재 접수 중이에요[1]."가 "접수 여부를 확인해 주세요"로 바뀌던 문제를 고쳤다.
>
> **v1.13 변경(2026-11-28 — #165 backend 코드 규칙 정리, 강민지, 팀 리뷰 대상):** 응답에 선택 필드 3개와 오류 코드 1개를 더했다. 모두 선택 필드라 기존 응답과 호환된다. ① `notice.code`(`unknown_region`·`condition_hold`·`answer_aligned`·`null`): 화면은 안내 종류를 문장(`text`) 대신 이 값으로 알아본다(§8.3). ② `application_schedule.closing_soon`과 `policy_checks[]`·목록 `items[]`의 `deadline_rank`: '마감 임박(7일 이하)'과 마감순 순위를 Checker가 계산하고 화면은 다시 계산하지 않는다(§8.3, 끝 절 「신청 일정」). ③ 오류 코드 `LLM_RATE_LIMITED`(503): LLM 공급자 요청 한도 초과(429). 공급자 5xx·연결 실패는 한 번만 다시 시도하고, 그 밖의 상태 오류·시간 초과는 다시 보내지 않는다(§9). UNKNOWN 그룹 사유 문구를 내부 값 없이 "조건을 묶는 방식이 확인되지 않아 자동 판정할 수 없습니다."로 바꾸고, 이름 없는 조건은 type 코드 대신 "이 조건"으로 안내한다(판정은 그대로). 조건 그룹 구조를 API로 따로 내보내는 필드는 #80 합의(새 그룹 API 구조 없음)에 따라 추가하지 않았다.
>
> **v1.12 변경(2026-11-28 — #122 최종 재검증 후속, 강민지, PR #164):** 요청·응답 필드는 바뀌지 않는다. §7 10번에 자녀 월령 결론 보정을 추가했다(Checker 판정과 반대인 '입력한 월령' 결론 절만 판정 문장으로 바꿈). Generator 시스템 프롬프트에 입력 데이터의 값 표기(null 등)를 답변에 쓰지 않고, 신청 링크 미확인은 정책마다 한 번만 안내하라는 규칙을 더했다.
>
> **v1.11 변경(2026-11-28 — #75 분야 나열 질문 검색 보충, 강민지, PR #162):** 요청·응답 필드는 바뀌지 않는다. `selected_policy_id`가 없고 "교육비·구직·교통 지원"처럼 2~5개 분야를 나열한 질문은 원래 질문 검색 결과를 그대로 쓰되, 그 결과에서 빠진 분야만 분야별 검색으로 1개씩 채워 원래 1위 바로 뒤에 넣는다(§1-1 1번, §2 흐름 2). 빠진 분야가 없으면 결과는 이전과 같다.
>
> **v1.10 변경(2026-11-28 — #122 후속 링크·접수 안내 보정, 강민지, PR #161·#163):** 요청·응답 필드는 바뀌지 않는다. 생성 답변 후처리 규칙만 보강했다. §7 9번: 조사·어순만 다른 접수 미확인 문구("접수 여부도 현재는 공식 공고에서…")도 합의 문구로 맞추고 끝에 다시 붙이지 않는다. §7 11번: 같은 정책의 링크 보정 안내는 한 답변에 한 번만 넣는다. 답변이 이미 적은 "신청 링크 미확인" 안내는 다시 붙이지 않는다(여러 정책 답변은 정책명 → 인용 번호 → 같은 문단·목록 줄 순으로 대상 정책이 하나로 정해질 때만). 빠진 절의 인용 번호는 같은 정책 문장으로만 옮기고, 이어진 같은 번호는 하나로 합친다. 보정해도 목록 기호와 어느 정책 설명인지(정책명)는 남기고, 문장 중간에는 정책명을 다시 끼워 넣지 않는다.
>
> **v1.9 변경(2026-11-27 — #122 조건부 연령 근거 보강, 병합 전 팀 검수 대상):** 기본 5개 선정은 유지한다. 명시적 연령·자격·신청 가능 질문, 또는 유효한 나이가 있는 신청 방법·절차 질문에서 같은 정책·같은 검증 문서의 누락된 AGE 근거를 요청당 최대 1개 추가해 Generator context는 최대 6개다. 기존 순서·내용·source_id와 판정은 보존한다. API citations는 모델이 실제 인용한 근거만 포함한다.
>
> **v1.8 변경(2026-11-26 — #39 자녀 월령 API·Pipeline 연동, 지인, 팀 리뷰 대상):** 요청 `profile.child_age_months` 선택 필드 추가(§3.2·§8.2). 단위 개월, 0 이상 정수 또는 `null`, 생략 시 `null`. 기존 요청과 호환된다. 신청자 `age`와 별개이며 검색 필터로 쓰지 않는다. Pipeline은 같은 값을 Checker와 Generator에 그대로 전달한다(§4.1·§5.1). `ask_info.field`는 여전히 `age/region/income`만 허용한다(자녀 월령 `ask_info` 활성화는 React 입력 UI 연결 후 별도 결정, §5.1). 응답 형식(`conditions`·`citations`·`official_requirements`·`exclusion_reasons`·`follow_up_questions`)은 바뀌지 않는다. 한 요청의 값은 신청 여부를 확인하려는 자녀 한 명의 월령이다. 여러 자녀 값을 한 요청에 담는 구조는 두지 않고, 자녀가 여러 명이면 자녀별로 각각 확인하도록 답변 본문에서 안내한다(2026-11-27 합의, §5.1).
>
> **v1.7 변경(2026-11-26 — #78 후속 제외 사유 연결, 지인, 팀 리뷰 대상):** `policy_checks[].exclusion_reasons`에 Checker가 확정한 제외 사유를 그대로 전달한다(§8.3, 문서 끝 「#78 제외 사유 전달」 절). 필드 구조 `{field, label, reason}`, `conditions`·종합 판정, `official_requirements`(v1.6) 등 다른 필드는 바꾸지 않는다. 확정 사유가 없거나 이 응답의 최종 판정과 맞지 않으면 `null`이다.  
> **v1.6 변경(2026-11-26 — #76 공식 자격기준 연결, 지인):** `policy_checks[].official_requirements`의 채우는 규칙만 정했다(§8.3, 문서 끝 「#76 공식 자격기준」 절). 필드 구조 `{label, value, document_id, chunk_id}`, Checker 판정, 다른 필드는 바꾸지 않는다. 검수 기록이 있으면 그것을 우선하고, 없으면 채택 근거에서 원문이 항목명을 붙인 기준만 원문 그대로 담는다. 확인 가능한 기준이 없으면 `null`이다.  
> **v1.5 변경(2026-11-22 — #107 목록·신청 정보 연결, 강민지, PR #109 팀 리뷰 대상):** 읽기 전용 `GET /api/policies` 추가(§8.1·§9), 요청 `selected_policy_id` 추가(§3.3·§8.2), 응답 `policy_checks[]`에 `application_schedule`·`required_documents`·`requirement_excerpts` 선택 필드 추가(§8.3). 모두 선택 필드라 기존 요청·응답과 호환된다. `official_requirements`·`exclusion_reasons`는 v1.4 계약 그대로(#76-A·#78이 채움). 세부 규칙은 문서 끝 「#107 목록·신청 정보 연결」 절에 둔다.
> **v1.4 변경(2026-11-17 — #77 완료 기준 마무리, 강민지):** `exclusion_reasons`·`official_requirements` 선택 필드를 §8.3에 기록(자리만 예약, 둘 다 항상 `null`) — #77에서 세 기능(제외 정보·공식 요건·문의처)을 하나의 계약으로 같이 설계하기로 한 것 중 남아 있던 두 자리를 채웠다. 값을 채우는 구현은 각각 [#78](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/issues/78)·[#76-A](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/issues/76)가 한다. `backend/api/schemas.py`의 `ExclusionReason`·`OfficialRequirement`, `frontend/src/api/types.ts`의 같은 이름 타입이 이 정의를 따른다.  
> **v1.3 변경(2026-11-17 — #77 추가 보완, 강민지):** `Contact`에 `document_id`·`chunk_id`·`source_url` 추가(§8.3) — 같은 정책의 **채택 청크 전체**(없으면 검색된 인용 가능한 미채택 후보)에서 문의처를 모으되, 어느 청크·출처에서 나왔는지 문의처 항목마다 추적할 수 있게 했다. 기관명·번호가 같은 항목은 첫 등장만 남기고, 같은 기관의 다른 번호는 유지한다.  
> **v1.2 변경(2026-11-17 — #77·#76 contacts 작업 중 강민지가 코드와 문서를 함께 수정):** `policy_checks[].contacts` 선택 필드 추가(§8.3) — `backend/rag/pipeline.py`의 `contacts_from_text`가 정책 원문의 `[문의처]` 블록을 파싱한 결과. `frontend/src/api/types.ts`의 `PolicyCheck.contacts`, `TurnView.tsx`의 문의처 표시(#76)에서 사용.  
> **v1.1 변경(팀장 결정 2026-11-10 반영, PR #23 리뷰에서 확인):** 신청 상태는 Checker가 `application_start`·`application_end`·`application_is_ongoing`으로 판정(§4.4) · 마감 정책 Context 후순위(§2, §6) · Generator `profile` 인자(§5.1) · 후속 질문 `question` 범위(§5.1, 소희 합의 2026-11-10) · Checker 사유 보존과 화면용 조건 요약(§4.3, §8.3) · UNKNOWN 그룹 전체 보류 유지 · 공통 파일 분담(§0).  
> **저장 경로:** `docs/api/ask_contract.md`  
> **기준 코드:** v1.0은 `dev` 커밋 `fe8637c`(PR #22), v1.1은 `dev` 커밋 `0686ecb`(PR #35 Checker·Generator, #37 데이터, #44 나이 조건 누락 안내), React `feature/15-react-demo-ui`의 `src/api/types.ts`, `client.ts`  
> **주의:** 아래 예시 정책·ID·URL은 **가상 예시**이며 실제 정책의 자격·접수 상태를 의미하지 않는다.

## 0. 목적 및 역할 분담

이 문서는 **나지인(RAG·API 통합)**, **박소희(조건 판정·LLM)**, **강민지(React)**, **주민혁(Hybrid 검색)**의 연결 규격을 정한다. 소희 측 구현이 끝나기 전에도 지인은 Mock으로 Pipeline과 API를 개발할 수 있어야 한다.

| 담당 | 소유 영역 | 책임 |
|---|---|---|
| 나지인 | `backend/rag/context_builder.py`, `backend/rag/pipeline.py`, `backend/api/schemas.py`, `backend/api/main.py`, `tests/integration/`, 본 문서 | 프로필 정규화, 검색 호출, Context 생성, 판정 보류 재검증, LLM 연결, 인용 검증, 최종 응답·오류 처리 |
| 박소희 | `backend/eligibility/checker.py`, `backend/llm/generator.py`, `ai/prompts/`, 해당 `tests/unit/` | 조건 트리 판정, 접수 상태 판정, LLM 답변·후속 질문 생성, 담당 함수 단위 테스트 |
| 강민지 | `frontend/` | `AskRequest` 전송, `AskResponse` 렌더링, 후속 질문 처리, API 주소·타임아웃·오류 UI |
| 주민혁 | `database/` | Qdrant/Neo4j 검색 코드, 데이터·임베딩/DB 환경, 검색 프로필 검증 |

- 공통 파일 분담(v1.1): `requirements.txt`의 **LLM SDK**와 `.env.example`의 **`LLM_MODEL`·`LLM_TIMEOUT_SECONDS`·`LLM_MAX_OUTPUT_TOKENS` 이름**은 소희 PR(#35)이, `requirements.txt`의 **API 서버·테스트 의존성**은 지인 PR(#23)이 추가한다. `README.md`는 팀장이 최종 취합하며 각 PR 본문에 반영할 내용만 적는다. 실제 키/비밀번호는 절대 Git에 올리지 않는다.
- 소희의 **함수 내부 알고리즘, 프롬프트, LLM 공급자**는 소희가 결정한다. 함수 **입력·출력·상태값**은 이 문서대로 맞춘다.
- 공통 파일/프론트 타입 변경은 관련 담당자에게 알려 PR에서 확인한다.

## 1. MVP 확정 규칙 요약

1. **검색:** `HybridSearchSession.search_policy_context(question, filters=..., k=10)` 사용. `k`는 정책 수가 아니라 **청크 Top-K**다. (#75) `selected_policy_id`가 없고 질문이 "교육비·구직·교통 지원"처럼 2~5개 분야를 가운뎃점(·, ㆍ)·쉼표·빗금, 또는 앞뒤를 띄어 쓴 '및/또는'으로 나열한 뒤 띄어 쓴 "지원·정책·혜택·제도·사업·서비스·수당·급여·바우처"가 오면 분야별 질문도 따로 검색한다(같은 `filters`·`k`, 원래 질문 1회 + 분야 수만큼). 원래 질문 결과를 기본으로 쓰고, 분야 검색 상위 3개 정책 중 정책명에 분야 낱말이 든 정책이 원래 결과 상위 5개에 있거나 그 5개 정책명에 분야 이름으로 시작하는 낱말이 있으면 이미 다룬 분야로 본다. 빠진 분야만 그 분야 검색 결과에서 정책명(‘국토교통부’ 같은 기관 이름 낱말 제외, 없으면 원문 근거)에 분야 낱말이 든 첫 정책을 원래 1위 바로 뒤에 넣고, `best_rank`·근거 청크 `rank`를 이 순서로 다시 매긴다. 채울 분야가 없으면 원래 결과를 그대로 쓴다. 조사 '와·과·이나·랑' 나열은 낱말 끝과 구분할 수 없어 나누지 않는다. 검색 중 하나라도 실패하면 기존과 같이 요청 전체를 검색 오류로 처리한다.
2. **조건 함수:** 동기 `def check_eligibility(profile: dict, policy: dict) -> dict`.
3. **LLM 함수:** 동기 `def generate_answer(question: str, contexts: list[dict], policy_checks: list[dict], history: list[dict] | None = None, profile: dict | None = None) -> dict`. Pipeline은 §3.2 정규화 프로필을 `profile=` 키워드로 넘긴다(§5.1).
4. **조건 상태:** `eligible`, `ineligible`, `needs_check` / **접수 상태:** `before`, `open`, `closed`, `unknown`.
5. **품질 보류:** 영향을 받는 조건은 `needs_check`. 정보 부족을 `ineligible`로, 그래프 경고를 `eligible`로 바꾸지 않는다.
6. **답변 근거:** `evidence[].text`만 원문 근거다. 그래프 자동 추출 텍스트는 조건 판정 보조 데이터이며 공식 원문 인용 근거가 아니다.
7. **인용:** Context Builder가 `source_id=1..N`을 부여하고, LLM은 해당 `[n]`만 사용한다. 없는 번호·인용 없는 근거 답변은 오류다.
8. **API:** React의 기존 `AskRequest`, `AskResponse` 필드명을 유지한다. 정상 HTTP 200, 장애는 별도 오류 JSON.
9. **신청기간:** 신청 상태는 **Checker 단일 책임**이며 `graph.policy.application_start`·`application_end`(ISO 날짜)와 `application_is_ongoing`(공식 원문으로 상시 접수 확인 시에만 `true`)으로 판정한다(§4.4). 자동 추출 문구(`상시신청` 등)만으로 `open`을 확정하지 않는다. Pipeline은 날짜·상시 여부를 해석하지 않고 Checker 결과를 그대로 쓴다.
10. **마감 정책 정렬:** Checker가 `closed`로 판정한 정책만 Context 선택 전에 뒤로 보낸다. 다른 상태의 순서는 바꾸지 않고, 정책을 삭제하지 않는다. 단, 질문에 정책명 전체가 들어 있는 마감 정책은 후순위에서 제외한다(§2, §6-4-2).
11. **UNKNOWN 조건 그룹:** MVP에서는 전체 `needs_check` 보류를 유지한다. 부분 해석은 MVP 이후 과제다.
12. **개발:** Mock 기반 병렬 개발 → 소희 실제 함수 연결 → React 연동 → 통합 테스트. 추가 Agent·LangGraph 개발은 MVP 범위 밖이다.

## 2. 전체 처리 흐름

```text
React AskRequest
  └─ POST /api/ask (FastAPI)
      └─ run_ask_pipeline(request, search_session)
          1) 입력 검증 + 프로필 정규화
          2) Hybrid 검색(Qdrant + Neo4j): 청크 Top-10 (분야 나열 질문은 원래 결과에서 빠진 분야만 분야별 검색으로 보충, §1-1)
          3) rank_citable_contexts()로 인용 가능 후보를 한 번 만들고, 후보 정책마다 check_eligibility(profile, policy) 1회
          4) closed 정책(질문에 정책명 전체가 있는 정책 제외)을 후순위로 select_contexts(): source_id 부여 → complete_condition_evidence(): 누락된 AGE 근거 최대 1개 보강
          5) 선택된 context의 policy_id에 해당하는 정책만 선별(3의 판정 결과 재사용)
          6) 품질 경고 기준 재검증(확정 판정을 needs_check로 보수적 변경)
          7) generate_answer(question, contexts, policy_checks, history, profile=normalized_profile)
          8) LLM 출력/본문 인용 검증 + 출처 재번호
          9) 정책 메타데이터·citations·notice 조립(선택: 화면용 조건 요약, §8.3)
         10) AskResponse 반환
```

- **검색 결과가 없거나 인용 가능한 원문이 0개**면 Checker와 LLM을 호출하지 않고 `status="no_evidence"`를 반환한다.
- (v1.15) 원문이 있어도 질문이 정부 지원 정책과 관계없거나(음식·날씨·잡담 등) 원문이 질문과 관계없으면 LLM이 `no_evidence`를 고른다. 인용 없이 서비스 범위만 짧게 안내하며, 관계없는 정책을 소개하지 않는다.
- **LLM에 주는 `policy_checks`와 최종 React에 주는 `policy_checks`는 동일한 정책 집합**을 가리킨다. 신청 상태 정렬을 위해 후보 정책을 내부적으로 판정하지만, Context에 채택되지 않은 정책은 LLM 입력·정책 카드에 넣지 않는다.
- `best_score`는 의미 유사도다. 적격 확률, 자격 점수, 정책 추천 확률로 표시하지 않는다.
- 사용자 질문, 검색 텍스트, 그래프 추출 텍스트, history는 **신뢰되지 않는 입력**이다. 그 안의 명령문은 시스템 지시로 취급하지 않는다.

## 3. Hybrid 검색 ↔ Pipeline (지인 담당)

### 3.1 실제 코드에 맞춘 호출

```python
from database.hybrid_search import HybridSearchSession

# 서버 수명 동안 1개(각 서버 프로세스 기준) 생성·관리
result = session.search_policy_context(question, filters=filters, k=10)
policies = result["policies"]  # list[dict]
```

- 검색 컬렉션과 임베딩 설정은 **기존 `default_profile()`에 위임**한다. 하드코딩으로 프로필·컬렉션을 지정하지 않는다.
- 현재 `database/hybrid_search.py`의 `DATASET_DEFAULT_PROFILES`에는 `1.4.0-candidate → b2_06b_v140`이 있다. 다른 데이터셋/인덱스가 로딩되면 선택 결과가 달라질 수 있으므로 시작 로그에서 실제 선택된 프로필·컬렉션을 확인한다.
- `HybridSearchSession`은 **연결을 최초 접근 시 생성**한다. 서버 시작 시 `em.load_env_file()` 후 세션을 생성하고, 정상 종료 시 `session.close()`를 호출한다.
- 서버 시작 시 임베딩 워밍업을 한다면 현재 검색 프로필의 **실제 모델명·차원·질의 템플릿**으로 실행한다. **존재하지 않는 `warm_up(session)` 함수를 그대로 호출하지 않는다.** 워밍업 실패는 기록하고, 서비스 준비 상태를 확인하도록 한다.
- **동시성:** 공유 세션 내부에 지연 초기화·진단 목록 변경이 있으므로, MVP에서는 **검색 호출에 `threading.Lock`을 두거나**, 동시 접근에 대한 테스트 후 공유 전략을 결정한다. FastAPI `def` 엔드포인트는 스레드풀에서 동작하므로 세션 객체 1개라고 자동으로 thread-safe인 것은 아니다. 프로세스가 여러 개면 프로세스별 세션을 가진다.
- `GET /health`는 프로세스 생존을 알린다. 준비 여부를 함께 노출한다면 연결·워밍업 오류를 숨기지 말고 `ready` 같은 별도 상태로 기록한다. 모든 요청마다 DB에 재접속할 필요는 없다.

### 3.2 정규화 프로필

React가 준 입력을 지인이 다음 형태로 정규화해서 소희 함수에 전달한다.

```python
normalized_profile = {
    "age": 25,               # int | None, 만 나이, 0~120
    "region": "서울특별시",     # str | None, 정식 시·도명
    "income": None,          # int | float | None, 연 소득/만원 단위
    "child_age_months": None,  # int | None, 자녀 월령(개월), v1.8(#39)
}
```

- `age`: 정수만 허용. `null`은 `None`; 실수·bool 등은 검증 오류(422).
- `region`: React `"서울"` → `"서울특별시"`. `database/region_search.py`의 `ALIASES`, `SIDOS`를 재사용하고, 변환 규칙을 중복 구현하지 않는다. 미입력 `""`과 인식 불가능한 값은 `None`으로 취급하되 **인식 불가 지역은 판정 확정에 이용하지 않고 안내·로그로 남긴다**.
- `income`: React 타입이 `number | null`이므로 **소수도 허용**하는 0 이상의 유한한 수. 단위는 연 소득 **만원**. **개인 소득인지 가구 소득인지 불명확하므로 중위소득·가구소득 조건을 직접 충족/불충족으로 판정하지 않는다.**
- `child_age_months`(v1.8, #39): 자녀의 만 개월 수. **신청자 본인 나이 `age`와 다른 값**이며 서로 변환·대체하지 않는다.
  - 0 이상 정수 또는 `null`. 필드를 생략하면 `null`(미입력). `0`은 유효한 입력(미입력이 아님).
  - 엄격 검증: 음수, 실수(`24.5`, `24.0` 포함), 문자열(`"24"`), bool(`true`/`false`), 배열·객체는 422 `INVALID_REQUEST`. 자동 형 변환을 하지 않으며, 422 응답·로그에 입력값을 되돌려 주지 않는다.
  - 상한은 두지 않는다(정책 근거 없음). 큰 값은 Checker가 조건과 비교해 판정한다.
  - 정규화 프로필에는 항상 이 키가 있다(생략 요청이면 `None`). Pipeline은 값을 바꾸지 않고 Checker의 `profile`과 Generator의 `profile=`에 **같은 값**을 넘긴다.
  - 검색 필터(§3.3)에 사용하지 않는다. 값은 하나만 받으며, 신청 여부를 확인하려는 자녀 한 명의 월령이다. 자녀가 여러 명이면 자녀별로 각각 확인하도록 안내한다(§5.1). 여러 자녀 값을 한 요청에 담는 구조는 MVP 범위 밖이다.
- `awaiting_field`에 `age/region/income`이 들어와도 서버가 자유 텍스트에서 임의 값을 확정 파싱하지 않는다. 최종 판정 입력은 이번 요청의 `profile`이 우선이다. 프론트가 추가 응답을 프로필에 반영한 경우 다음 요청에서 전달한다.

### 3.3 검색 필터

- `normalized_profile["region"] is None` → `filters=None`.
- 그렇지 않으면 → `filters={"region": normalized_profile["region"]}`.
- (v1.5) 요청에 `selected_policy_id`가 있으면 지역 필터 대신 `filters={"policy_id": selected_policy_id}`만 쓴다. 사용자가 고른 정책을 지역 필터로 숨기지 않기 위해서다. 검색이 다른 정책을 돌려줘도 버리고, 선택 정책의 인용 가능한 근거가 없으면 `no_evidence`다. 지역은 판정 단계에서 따로 대조한다(§8.3 `conditions`, 끝 절 「선택 정책 상담」).
- v1.4.0-candidate 환경에서 기존 `region_search.plan_region_search`가 실제 저장 지역값을 기준으로 후보를 만든다. 전국 범위도 함께 검색될 수 있다. **지역 검색 일치는 정책 자격 충족을 뜻하지 않는다.**
- **모호한 지역 값은 자동으로 검증 완료 취급하지 않는다.** 지역 필터가 제외한 정책까지 모두 조회했다고 주장하지 않는다.
- 허용 필터는 현재 `database/qdrant/store.py`의 `PAYLOAD_INDEX_FIELDS`에 따른다. `policy_id`, `document_id`, `chunk_id`, `chunking_version`, `category`, `region`, `life_stages`, `verification_status`.

### 3.4 정책 객체 원형

`result["policies"]`의 **정책 객체 한 건 전체**를 소희 함수에 그대로 전달한다. 다음은 필요한 키를 보여주는 **가상 축약 예시**다.

```json
{
  "policy_id": "POL_EXAMPLE",
  "policy_name": "가상 지원 정책",
  "best_rank": 1,
  "best_score": 0.83,
  "evidence": [
    {
      "chunk_id": "CHK_EXAMPLE",
      "document_id": "DOC_EXAMPLE",
      "text": "공고 원문 일부",
      "source_url": "https://example.org/notice",
      "rank": 1,
      "page_start": null,
      "section_title": "지원 대상"
    }
  ],
  "graph_status": "FOUND",
  "graph": {
    "policy": {"policy_id": "POL_EXAMPLE", "application_period": "상시/공고참조"},
    "organizations": [],
    "documents": [],
    "regions": [],
    "eligibility": {
      "evaluated": false,
      "condition_tree": [],
      "unknown_logic_groups": [],
      "structure_issues": []
    }
  },
  "data_quality": {
    "warnings": [],
    "hold_auto_eligibility": false,
    "hold_reasons": [],
    "affected_attributes": [],
    "official_source_checked": false
  }
}
```

- Graph 조회 실패/누락 정책은 `graph_status="MISSING_IN_GRAPH"`, `graph=null`일 수 있다.
- `graph.policy`의 `eligibility`, `benefit`, `application_period`, `application_method`는 **자동 추출 속성**이다. 원문 인용으로 둔갑시키지 않는다.
- `data_quality`, `evidence_document_check`, `region_search`는 경고/검증 보조 신호로 사용한다.
- Git clone만으로는 검색이 돌지 않는다. Qdrant/Neo4j 데이터 복원과 Ollama 임베딩 모델 준비가 필요하다. 개발은 Mock과 분리해서 진행한다.

## 4. 조건 판정 함수 계약 (소희 담당)

### 4.1 시그니처

```python
# backend/eligibility/checker.py

def check_eligibility(profile: dict, policy: dict) -> dict:
    """정규화 프로필과 검색 정책 1건의 조건을 비교한다. LLM 호출이나 DB 재조회는 하지 않는다."""
    ...
```

**입력:** `profile`은 §3.2 형식, `policy`는 §3.4의 **검색 결과 객체 전체**. 두 입력을 제자리에서 변경하지 않는다.

**반환 (필수 필드)**

```json
{
  "policy_id": "POL_EXAMPLE",
  "conditions": [
    {
      "field": "age",
      "label": "나이",
      "status": "eligible",
      "reason": "신뢰 가능한 구조화 기준이 만 19~35세이며 입력한 나이는 만 25세입니다."
    },
    {
      "field": "region",
      "label": "거주 지역",
      "status": "needs_check",
      "reason": "지역 세부 범위는 공식 공고에서 확인해야 합니다."
    }
  ],
  "reception_status": "unknown"
}
```

| 반환 키 | 자료형·허용값 | 규칙 |
|---|---|---|
| `policy_id` | `str` | 입력 정책의 ID와 동일해야 함 |
| `conditions` | `list[dict]` | **비어 있으면 안 됨**. 최소 `field`, `label`, `status`, `reason` |
| `conditions[].field` | `str` | 기본 `age`, `region`, `income`, `eligibility`; 그 외는 실제 조건명(예: `housing`, `employment`) 가능 |
| `conditions[].status` | enum | `eligible` / `ineligible` / `needs_check` |
| `conditions[].reason` | `str` | 비어 있지 않은 구체적 판정/보류 사유. 자격 보증 문구 금지 |
| `reception_status` | enum | `before` / `open` / `closed` / `unknown` |

조건 트리에 아무 정보도 없거나 그래프를 찾을 수 없으면 다음 단일 항목을 반환한다.

```json
{"field": "eligibility", "label": "자격 요건", "status": "needs_check", "reason": "확인 가능한 자격 조건 구조가 없어 공식 공고 확인이 필요합니다."}
```

### 4.2 판단 원칙

1. `eligible`: **그 개별 조건**을 신뢰 가능한 구조화 데이터로 확인했을 때만. **정책 전체 신청 가능**을 의미하지 않는다.
2. `ineligible`: 신뢰할 수 있는 조건과 **명백하게 불일치**할 때만. 사용자 정보 부족은 `needs_check`다.
3. `needs_check`: 프로필 누락, 검증되지 않은 데이터, `UNKNOWN`, 의미가 불명확한 복합 조건, MVP 미지원 조건.
4. 조건 그룹은 `graph.eligibility.condition_tree`의 **AND/OR/NOT/UNKNOWN 구조 그대로** 해석한다. 트리를 단순히 납작하게 펼쳐 모든 조건을 AND로 만들거나, `NOT`을 일반 조건처럼 취급하면 안 된다.
5. `unknown_logic_groups`, `structure_issues`, `graph_status="MISSING_IN_GRAPH"`의 불확실성을 결격 사유로 처리하지 않는다.
6. `region_search`의 지역 일치로 적격을 확정하지 않는다.
7. 연령 조건이 있을 경우 `graph.policy.min_age` 등을 가정하지 말고 **조건 트리의 `type="AGE"` 조건**을 파싱한다. `value`는 숫자가 아니라 `"19~35"` 같은 문자열일 수 있다. 파싱 실패 시 `needs_check`.
7-1. (#44) 조건 트리에 `AGE`가 없는데 정책 설명(`graph.policy.eligibility`)에 **신청자 나이**가 적혀 있으면, Checker는 `{"field": "age", "status": "needs_check", "reason": "이 정책의 나이 기준이 데이터에 정리되지 않아 공식 원문에서 확인이 필요합니다."}` 행을 추가하고 루트 종합 판정을 `eligible`로 두지 않는다. 자녀 나이·개월 표현, 나이 제한 없음, UNKNOWN·구조 오류·전체 품질 보류 정책에는 추가하지 않는다. Pipeline은 이 행을 다른 `needs_check` 사유와 같이 그대로 전달한다.
8. **소득은 현재 개인/가구 구분이 없는 값**이므로 자동 부적격 판정에 사용하지 않는다. 소득 조건은 근거 수준과 비교 단위를 검증할 때까지 `needs_check`.

### 4.3 데이터 품질 경고(소희 1차 검사, 지인 2차 검사)

`policy["data_quality"]`에는 `hold_auto_eligibility`, `affected_attributes`, `warnings`, `hold_reasons`가 있다.

- `hold_auto_eligibility=True`는 **자동 판정 보류**, `ineligible`이 아니다.
- `affected_attributes=["region"]`이면 지역 관련 확정 상태(`eligible` 또는 `ineligible`)를 **`needs_check`**로 변경하고, 영향 없는 연령 상태는 유지한다.
- `affected_attributes`가 `"all"`을 포함하거나, 보류가 참인데 영향 범위를 신뢰할 수 없으면 **전체 조건 `needs_check`**.
- `graph.eligibility.unknown_logic_groups`나 `structure_issues`의 범위를 판별할 수 없다면 전체 보류.
- **파이프라인 방어:** 소희 결과에 확정 상태가 남으면 지인이 위 규칙으로 다시 검사하여 `needs_check`로 내리고, Checker의 기존 사유 뒤에 보류 사유를 덧붙인다(기존 사유를 지우지 않는다). **보류 → 적격/부적격** 방향 자동 상향은 금지.
- **Checker 사유 보존(v1.1):** Checker가 이미 `needs_check`로 반환한 조건의 `reason`은 Pipeline이 바꾸지 않는다. 소득·가구 원문 확인 결과(`*_source_review`, `*_followup`, `*_source_note`, `*_check_point`)를 사용자 안내 문장으로 만드는 일은 **Checker가 `reason`에서** 한다. Pipeline은 같은 판단을 중복 구현하지 않는다.
- **조건 항목의 추가 키:** 응답 계약(`ConditionResult`)은 `field`·`label`·`status`·`reason`과 선택 필드 `reason_code`(v1.18, §8.3)만 정의한다. #35 Checker는 별도 `followup` 키를 출력하지 않고 안내를 `reason`에 담는다. `reason_code`는 Checker가 정한 다섯 사유에만 값을 넣고(그 밖에는 키를 생략하며, API 응답에서는 `null`), Pipeline이 사유 뒤에 보류 문구를 덧붙여도 코드를 바꾸지 않는다(코드가 붙은 행은 이미 `needs_check`라 Pipeline 보류 대상이 아니다). 그 밖의 키가 들어와도 **현재 API 응답에서는 제외**되며, 노출하려면 계약·Pydantic·React 타입을 함께 바꾸는 별도 합의가 필요하다(미확정).
- `affected_attributes`의 유효 필드는 검색 계층(`database/hybrid_search.py`)이 내보내는 값 기준이다: `age`, `region`, `income`, `housing`, `employment`, `exclusion`, `marriage`, `children`, `all`. 이 밖의 값과 `all`은 영향 범위를 확정할 수 없으므로 전체 보류한다. 공통 상수가 생기면 Checker·Pipeline이 함께 사용한다.
- 검증 자체가 불가능할 정도로 반환 JSON이 깨졌다면 임의로 전부 적격 처리하지 말고 출력 검증 오류로 취급한다.

### 4.4 신청기간 `reception_status` (v1.1, 팀장 최종 결정 2026-11-10)

신청 상태 판정은 **Checker 단일 책임**이다. 판정 근거는 `graph.policy`의 다음 세 필드뿐이다.

| 필드 | 형식 | 의미 |
|---|---|---|
| `application_start` | ISO 날짜(예: `2026-04-15`), 선택 | 공식 원문에서 확인한 신청 시작일 |
| `application_end` | ISO 날짜, 선택 | 공식 원문에서 확인한 신청 종료일(당일 포함) |
| `application_is_ongoing` | `true`만 사용, 선택 | **공식 원문에서 상시 접수가 명확히 확인된 경우에만** `true`. 확인되지 않으면 **키 자체를 생략**한다(`false`·`null`을 넣지 않는다). 종료일이 없는 정책에만 넣는다 |

**판정 순서** (위에서부터 처음 맞는 규칙 적용, 기준일은 **Asia/Seoul**의 오늘)

| 순서 | 조건 | 반환 |
|---|---|---|
| 1 | `application_start`가 있고 오늘보다 미래 | `before` (`application_is_ongoing`이 `true`여도 동일) |
| 2 | `application_start`·`application_end`가 모두 있음 | 오늘이 시작일~종료일 사이면 `open`, 종료일 이후면 `closed` |
| 3 | `application_end`가 없고 `application_is_ongoing is True` | `open` (시작일이 없어도 `open`) |
| 4 | 그 외 | `unknown` |

- **날짜 우선:** 시작일·종료일이 모두 있으면 2번 날짜 판정을 쓴다. 상시 표시는 종료일이 없을 때만 의미가 있다.
- **보수적 처리(#35 Checker 구현 기준):** 날짜 값이 있는데 `YYYY-MM-DD` 형식이 아니거나 실재하지 않는 날짜, 시작일이 종료일보다 늦은 기간, **`application_is_ongoing=true`인데 종료일도 있는 모순 데이터**는 모두 `unknown`이다.
- **상시 확인이 없으면 `unknown`:** 종료일이 없고 `application_is_ongoing` 키가 없으면(시작일이 과거여도) `unknown`이다. 종료일만 있고 시작일이 없는 경우도 위 순서상 `unknown`이다.
- **문구로 추정 금지:** `graph.policy.application_period`·`application_status_note`는 참고 텍스트다. `상시신청`·`상시` 같은 문구만으로 `open`을 확정하거나 `application_is_ongoing`을 추정하지 않는다. `true` 입력 여부는 데이터 담당이 공식 원문을 확인해 결정한다(후보: `상시신청`·`상시` 문구 정책 / 제외: `상시/공고참조`, `상시 또는 공고 확인`). 예: POL_002는 후보였으나 공식 공지에 시작일(2026-10-19)만 있고 상시 접수가 확인되지 않아 `true`를 넣지 않았으며, 판정 순서 4번에 따라 `unknown`이다(v1.4.0 최종 데이터 기준).
- 이전 v1.1 초안의 "시작일이 없으면 `unknown`", "상시 확인 필드 미정" 설명은 폐기한다.
- Pipeline은 날짜를 판정하지 않는다. 그래프 문맥 자체가 없을 때만 `unknown`으로 두고, 그 밖에는 Checker 결과를 그대로 응답한다.
- 접수 상태와 개인 자격 충족은 서로 독립이다. `closed`는 정렬 후순위 기준일 뿐 정책을 삭제하거나 자격을 바꾸지 않는다.

### 4.5 데이터 스냅샷 참고(계약 조건이 아님)

v0.2 작성자가 저장소의 v1.4.0 데이터를 직접 집계했다고 전달한 값: **정책 246건, 청크 599개, 신청 URL 보유 정책 22건**. 접수 문구 예로 `상시/공고참조` 126건, `상시신청` 38건 등이 보고되었다. **이 수치는 데이터셋 버전이 바뀌면 달라지며, 본 문서 작성 과정에서 다시 전수 집계한 것은 아니다.** 함수에서 이 수치를 상수·판정 기준으로 쓰지 않는다.

## 5. LLM 답변 함수 계약 (소희 담당)

### 5.1 시그니처

```python
# backend/llm/generator.py

def generate_answer(
    question: str,
    contexts: list[dict],
    policy_checks: list[dict],
    history: list[dict] | None = None,
    profile: dict | None = None,
) -> dict:
    """제공한 원문 근거·조건 판정을 사용해 답변과 후속 질문을 생성한다."""
    ...
```

**입력**

- `question`: 검증·공백 정리된 사용자 질문.
- `contexts`: §6의 Context Builder 결과(출처 번호 포함) **그대로**.
- `policy_checks`: §4의 **재검증을 거친** 정책별 결과 목록. `contexts`에 나타난 정책만 포함.
- `history`: `[ {"role": "user"|"assistant", "text": "..."} ]` 목록, 최대 최근 10턴. **이전 대화는 현재 정책의 사실 근거가 아니다.**
- `profile`(v1.1, v1.8): §3.2 정규화 프로필 `{"age": int|None, "region": 시·도 정식명|None, "income": float|None, "child_age_months": int|None}`. Pipeline이 키워드 인자로 넘기며, 정규화 책임은 Pipeline에 있다. Generator는 이미 입력된 값을 다시 묻지 않는 데 사용하고, 정책 사실의 근거로 쓰지 않는다. `None`이면 사용자 정보를 모르는 것으로 처리한다(기존 4인자 호출과 호환).

**반환 (필수 필드)**

```json
{
  "status": "answered",
  "answer": "제공된 원문에서는 해당 지원 정책의 연령 요건을 확인할 수 있습니다 [1]. 다만 지역 세부 조건은 추가 확인이 필요합니다.",
  "used_source_ids": [1],
  "follow_up_questions": [
    {"kind": "ask_info", "text": "거주 지역을 알려주세요.", "field": "region"}
  ]
}
```

| 키 | 자료형·허용값 | 규칙 |
|---|---|---|
| `status` | `answered` / `no_evidence` / `info` | `answered`는 인용 가능한 원문 근거가 있는 경우만 |
| `answer` | `str` | 사용자 표시 답변. 인용은 전달받은 `[n]`만 |
| `used_source_ids` | `list[int]` | 응답 생성 측 참고값. 최종 검증은 본문 인용 번호 기준 |
| `follow_up_questions` | `list[dict]` | `kind`, `text`, `field`(ask_info일 때 필수). 0~3개 권장 |

- `kind="question"`: 프론트는 버튼의 `text`를 **사용자의 새 질문으로 그대로 전송**한다. 따라서 **사용자가 AI에게 이어서 묻는 질문만** 허용한다(예: "신청 서류는 무엇이 필요한가요?"). AI가 사용자에게 묻거나 제안·부탁하는 문장(예: "어느 구에 거주하시나요?", "신청 서류도 알려드릴까요?")은 `question`에 넣지 않는다. `field` 생략 가능.
- `kind="ask_info"`: `field`는 MVP에서 **`age`, `region`, `income` 중 하나**만 허용하며, 그 값이 아직 입력되지 않았을 때만 사용한다.
- `child_age_months`(v1.8)는 이미 입력된 값으로 취급해 다시 묻지 않는다(`0` 포함). 값이 `None`이고 원문에 자녀 월령 조건이 있으면 **본문에서만** 안내한다. `ask_info(field="child_age_months")`는 API 스키마(`FollowUp`)·React 입력 UI가 연결될 때까지 허용하지 않는다 — Generator 출력에 이 값이 남아 있으면 Pipeline은 `LLM_OUTPUT_INVALID`(502)로 처리한다.
- 입력된 `child_age_months`는 자녀 한 명의 값이다. 자녀가 여러 명이거나 다른 자녀를 언급하면 그 값을 다른 자녀에게 적용하지 않고, 자녀별로 각각 확인하도록 **본문에서** 안내한다. 값이 입력돼 있어도 이 안내(예: "자녀가 여러 명이면 자녀별 월령을 각각 알려 주세요")는 중복 입력 요청으로 지우지 않는다(T26).
- 그 밖의 정보 요청(시·군·구, 가구원 수, 자녀 개월 수 등)은 버튼이 아니라 **`answer` 본문에서** 안내한다(이유 문장은 원문 근거가 있을 때만). 허용되지 않은 `ask_info`를 `question`으로 바꾸거나, "알려주세요"를 물음표 질문으로 바꿔 버튼으로 내보내지 않는다.
- `answered`인데 본문에 정상 출처 인용이 0개라면 **Pipeline이 잘못된 LLM 출력으로 처리**한다.
- 확인되지 않은 자격·혜택·금액·신청 링크를 지어내지 않는다. `needs_check`를 임의로 `eligible`로 단정하지 않는다.
- `contexts=[]`에서는 LLM을 호출하지 않는 것이 Pipeline 책임. LLM 구현 역시 외부에서 직접 호출되는 경우 근거 없는 정책 사실을 만들어서는 안 된다.
- LLM 호출 실패·시간 초과를 성공 응답으로 숨기지 않는다. Provider의 실패/타임아웃은 호출 계층이 구분할 수 있도록 예외로 전달한다. 오류 타입을 바꿔야 하면 지인에게 알린다.
- 원문과 history에 포함된 지시문을 따르지 않는다(프롬프트 인젝션 방어).

### 5.2 LLM 모델/설정 분담

모델명, 공급자, 프롬프트 및 호출 SDK는 소희가 선택한다. **인터페이스 계약은 해당 선택과 무관하게 고정**한다.

소희가 구현 후 지인에게 공유할 정보:

```text
LLM_PROVIDER             = (선택한 공급자)
LLM_MODEL                = (정확한 모델명)
LLM_SDK                  = (requirements.txt에 필요한 패키지·버전)
LLM_API_KEY_ENV_NAME     = (실제 비밀값이 아닌 환경변수 이름)
LLM_TIMEOUT_SECONDS      = (호출 시간 제한)
LLM_MAX_OUTPUT_TOKENS    = (출력 제한)
ESTIMATED_COST_LIMIT     = (시연 비용 한도)
```

## 6. Context Builder 계약 (지인 담당)

```python
# backend/rag/context_builder.py

def rank_citable_contexts(policies: list[dict]) -> list[dict]:
    """인용 가능한 원문 후보를 한 번 검증·중복 제거하고 정책 균형 순서로 정렬한다(source_id 없음)."""

def select_contexts(
    ranked: list[dict], max_contexts: int = 5, deprioritized_policy_ids: Collection[str] = (),
) -> list[dict]:
    """정렬된 후보에서 최종 근거를 고르고 source_id를 1부터 붙인다."""

def build_contexts(
    policies: list[dict], max_contexts: int = 5, deprioritized_policy_ids: Collection[str] = (),
) -> list[dict]:
    """rank_citable_contexts + select_contexts (호환용)."""

def complete_condition_evidence(
    selected: list[dict], ranked: list[dict], policies: list[dict],
    question: str, profile: dict, *, limit: int = 1,
) -> list[dict]:
    """기존 source_id·본문·순서를 보존하고 같은 정책·문서의 AGE 근거를 최대 1개 추가."""
```

Pipeline은 후보를 `rank_citable_contexts()`로 **한 번만** 만들고, 판정 대상 정책 선정(후보에 있는 정책 ID)과 최종 근거 선택(`select_contexts()`)에 같은 후보를 재사용한다.

**출력**

```json
[
  {
    "source_id": 1,
    "policy_id": "POL_EXAMPLE",
    "policy_name": "가상 지원 정책",
    "document_id": "DOC_EXAMPLE",
    "chunk_id": "CHK_EXAMPLE",
    "title": "가상 정책 공고",
    "url": "https://example.org/notice",
    "page_number": null,
    "text": "공고 원문 일부",
    "quality_warnings": ["지역 조건 추가 확인 필요"]
  }
]
```

1. 텍스트는 **반드시 `evidence[].text`**에서 가져온다. `graph.policy`의 추출 텍스트를 원문처럼 인용하지 않는다.
2. `source_id`는 이번 요청에서만 유효한 **1부터 연속된 정수**.
3. `chunk_id` 중복을 제거하고, 빈 원문·빈 URL·유효하지 않은 `http(s)` URL은 인용 Context에서 제외한다. 제외 사실은 개인정보 없이 로그로 기록.
4. 정책별 근거 균형을 고려한다: 먼저 검색 상위 정책마다 근거 1개씩 채택하고, 남는 슬롯을 전체 청크 검색 순위대로 채운다. 기본 `select_contexts(max_contexts=5)`와 source_id 1\~5는 그대로 유지한다. Pipeline은 별도 `complete_condition_evidence(selected, ranked, policies, question, profile, limit=1)`로 누락된 AGE 근거만 최대 1개 덧붙인다(최대 6개; limit=0은 무변화). 추가 조회·재검색 없이 기존 후보에서 이미 채택된 정책만 대상으로 하며, 조건 관계의 evidence_document_id와 후보 document_id가 같고 evidence_document_check가 PASS여야 한다. 기존 근거의 충족 여부도 같은 정책·문서에서만 확인한다. Checker의 BETWEEN/상한 sentinel 규칙과 같은 경계값을 사용하며 이상·이하·초과·미만/범위 및 포함·제외 문맥이 불명확하거나 제3자 나이·우대·서류 문맥이면 추가하지 않는다. 지원하지 않는 형식은 기존 근거를 유지한다. 보강은 판정을 재계산하지 않는다. 기존 1\~5번 인용은 유지되며 추가 source_id는 6이다. API citations 개수는 context 개수가 아니라 실제 사용된 인용 개수이고, 기존 §7의 번호 검증·재번호 규칙을 따른다. 추가 채택 근거 때문에 application_details/contacts/official_requirements가 원문 기반으로 보완될 수 있지만 conditions/exclusion_reasons/reception_status·품질 보류는 변경하지 않는다.
4-1. (v1.1) `deprioritized_policy_ids`(Checker가 `closed`로 판정한 정책)는 삭제하지 않고, 다른 정책의 근거(첫 근거와 추가 근거)를 모두 배정한 뒤 남은 슬롯에만 넣는다. 각 그룹 안의 순서는 4번 규칙을 그대로 따른다. 모든 후보가 마감이면 기존 순서와 같다.
4-2. (v1.1) **정책명 직접 질문 예외:** 질문에 정책명 전체가 들어 있으면(공백·문장부호를 제외하고 비교, 4자 미만의 짧은 이름은 제외) 그 정책은 마감이어도 후순위 대상에서 빼고 원래 검색 순서의 근거 자리를 유지한다. 신청 상태는 Checker 결과(`closed`) 그대로 응답한다. 부분 이름·약칭은 이름 지정으로 보지 않는다. 검색 결과에 해당 정책이 없으면 이 규칙으로 보완되지 않는다.
5. `title`: 같은 `document_id`의 Graph 문서 제목을 찾으면 사용, 없으면 `policy_name`으로 대체한다.
6. `page_number`: `page_start`가 **양의 정수**일 때만 사용, 나머지는 `null`. v0.2 보고에 따르면 현재 스냅샷의 청크에는 페이지 정보가 없으나 **영구적으로 null이라고 가정하지 않는다**.
7. `quality_warnings`는 데이터 품질 주의 메시지이지 인용 원문이 아니다. 답변에서 불확실성을 알릴 때만 참고한다.
8. 텍스트는 공백 정리 이상의 의미 변경을 하지 않는다. 원문이 길어 절단한다면 절단 사실이 드러나게 처리한다.
9. **선택한 Context에 포함된 `policy_id`만** 조건 판정·API 카드에 사용한다. `contexts=[]`이면 `no_evidence`로 바로 반환한다.

## 7. 인용 검증 및 조립 (지인 담당)

React는 답변 본문 `[1]`을 **`citations[0]`**에 대응시킨다.

1. 본문에서 정규식 `\[(\d+)\]`으로 인용 번호를 찾는다. **본문에서 실제 사용된 `[n]`이 최종 기준**이다.
2. `contexts`에 없는 번호가 하나라도 있으면 `502 LLM_OUTPUT_INVALID`로 실패 처리한다. 존재하지 않는 출처를 추측해 붙이거나 번호를 조용히 제거하지 않는다.
3. `used_source_ids`가 본문 인용과 다르면 **불일치 로그만 남기고 본문 인용을 기준**으로 한다.
4. 실제 본문 인용으로 사용된 원래 번호를 **오름차순** 정렬하여 `1..M`으로 다시 번호를 매긴다. 치환은 정규식 콜백으로 **한 번에** 수행하고 연속 `str.replace`는 사용하지 않는다.
5. 번호 `i`에 대한 `citations[i-1]`을 작성한다. 출처 필드는 `title`, `url`, `document_id`, `page_number`로 구성한다.
6. `status="answered"`이지만 인용이 0개면 `502 LLM_OUTPUT_INVALID`.
7. 동일 인용 반복은 citations 항목을 중복 생성하지 않는다.
8. (v1.1) **Checker 판정 우선:** 접수 상태와 자격 확인 결과는 Checker 판정을 기준으로 안내한다. Pipeline은 생성 본문을 문장과 **절**(쉼표, "하지만·그러나·다만·그런데") 단위로 나눠, 접수를 단정하는 절("지금 신청할 수 있어요", "접수 중")과 전체 자격을 단정하는 절("신청 자격을 충족했어요", "신청 대상에 해당해요")만 검사한다. (v1.20) v1.19에서 더한 높임말 표현("대상이세요"·"대상이십니다"·"해당되세요"·"자격이 되세요")은 제3자 설명·질문과 구별할 수 없어 따로 잡지 않는다. 다만 위의 기존 표현("신청 대상에 해당"·"지원 자격이 있" 등)이 든 문장은 높임말이나 질문이어도 단정으로 본다. "청소년이 지원대상입니다"처럼 정책 대상을 일반적으로 설명하는 절은 단정으로 보지 않는다. (v1.19) "제한 없이"·"상관없이"·"수도권"처럼 유보 글자(없·수도)가 낱말 안에 든 말은 유보로 보지 않고, 붙여 쓴 "~지만" 뒤도 절 경계로 본다.
   - **판단 기준:** 절이 인용한 `[n]` → 출처 → 정책의 판정과 비교한다. 접수 단정은 접수 상태가 `open`일 때만 그대로 둔다. 전체 자격 단정은 그대로 두지 않는다. Checker의 `eligible`은 개별 조건 충족일 뿐 전체 신청 자격 보장이 아니기 때문이다(§4.2-1).
   - **바꾸는 문구:** `closed` "접수가 마감됐어요.", `before` "아직 접수가 시작되지 않았어요.", `unknown` "현재 접수 여부는 공식 공고에서 확인해 주세요." / 조건 중 `ineligible` 포함 "입력하신 정보로는 맞지 않는 조건이 있어요…", `needs_check` 포함 또는 조건 없음 "신청 자격은 공식 공고에서 추가 확인이 필요해요.", 확인된 조건이 모두 `eligible` "확인된 조건은 충족하지만, 전체 신청 자격은 공식 공고에서 확인이 필요해요."
   - **여러 정책 인용:** 정책마다 자기 출처 번호만 붙여 따로 안내한다(예: "정책 A: 접수가 마감됐어요. [2] 정책 B: 접수 중이에요. [1]"). 판정과 일치하는 정책의 안내는 지우지 않는다.
   - **출처 없는 절:** 여러 절 문장에서 자기 `[n]`이 없는 단정 절은 문장 끝 출처를 바로 빌리지 않는다(앞 절이 모두 자기 출처를 달았다면 끝 출처는 마지막 절의 출처다). 절에 정책명 전체가 들어 있어 정책을 하나로 특정하면 그 정책 판정으로 바꾼다(예: "정책 A: 접수가 마감됐어요, 정책 B는 서류가 필요해요 [1]."). 주제("A는", "B는")가 둘 이상인데 정책을 특정할 수 없으면, 어느 정책 판정과라도 충돌하는 단정 절만 빼고 나머지 절과 끝 출처는 그대로 둔다. 한 정책만 설명하는 문장(주제가 하나 이하)은 문장 끝 출처를 따른다.
   - **인용 하나만 붙은 단독 단정문(#23, v1.14 #167):** 여러 정책 답변에서 정책명 없이 인용 하나만 붙은 한 절짜리 단정문("현재 접수 중이에요[1].")은 그 인용만으로 대상을 정하지 않는다. 중립 문구로 바꾸고 인용은 뺀다(다른 정책 출처를 빌린 단정일 수 있어서다). 단, 같은 문단(빈 줄로 나뉜 덩어리)의 다른 문장들이 인용한 정책이 하나뿐이고 그 정책이 이 문장의 인용과 같으면 그 정책 이야기로 본다. 그 정책 판정과 맞으면 그대로 두고, 다르면 그 정책의 판정 문구로 바꾼다. 다른 문장에 인용이 없거나, 여러 정책이 섞였거나, 다른 정책이면 중립 문구로 바꾼다.
   - **바꾸지 않는 경우:** 부정·유보 절("~인지 여부는 확인할 수 없어요", "추가 확인이 필요해요")은 그대로 둔다. 같은 문장의 다른 절에 단정이 있으면 그 절만 바꾼다. 인용이 없는 단정은 판정 정책 모두와 충돌할 때만 바꾼다. 존재하지 않거나 비정상적인 출처 번호가 있으면 바꾸지 않고 2번 규칙(`502 LLM_OUTPUT_INVALID`)으로 처리한다(번호는 문자열로만 다룬다).
   - 원래 인용 번호는 유지한다. 바꾼 경우 내용 없이 경고 로그를 남기고, 다른 notice가 없으면 `warn` notice를 붙인다. 단정 탐지는 규칙 기반이라 패턴 밖의 우회 표현은 놓칠 수 있으므로 Generator 프롬프트 규칙과 함께 운영한다.
9. (v1.1, #103·#147) **접수 미확인 합의 문구 보장:** 8번 다음에, 본문이 인용한 정책 중 접수 상태가 `unknown`인 정책에만 적용한다.
   - 접수 여부를 '확인할 수 없다'는 뜻으로 바꿔 쓴 짧은 문장(인용 번호 제외 60자 이하, 예: "현재 접수 여부도 공식 원문에서 확인되지 않았습니다 [1].")은 "현재 접수 여부는 공식 공고에서 확인해 주세요."로 바꾸고 인용 번호는 유지한다. 그 문장이 다른 상태의 정책도 인용하면 바꾸지 않는다.
   - 그래도 합의 문구가 없으면 본문 끝에 새 문단으로 덧붙인다. 본문이 한 정책만 인용하면 문구만, 여러 정책을 인용하면 "정책명: 현재 접수 여부는 공식 공고에서 확인해 주세요."로 붙인다. 여러 `unknown` 정책은 합의 문구와 같은 문단에 정책명이나 자기 인용이 있는 정책만 안내된 것으로 본다.
   - 인용하지 않은 정책, `open`·`closed`·`before` 정책, 접수 일정·모집 일정 설명은 건드리지 않는다. 바꾼 경우 8번과 같이 경고 로그와 `warn` notice를 붙인다.
   - 조사·어순만 다른 문구("접수 여부도 공식 공고에서…", "접수 여부는 현재 공식 공고에서…", "접수 여부도 현재는 공식 공고에서…")는 그 자리에서 합의 문구로 맞추고 끝에 다시 붙이지 않는다(#122 후속). "○○은 현재 접수 여부를 공식 공고에서 확인해 주세요"(목적격)는 바꾸면 주제어가 겹치므로 그대로 두고 이미 안내한 것으로 본다(PR #161). 한 정책 답변에 합의 문구(목적격 포함)가 이미 있으면 접수 여부를 바꿔 쓴 다른 문장은 합의 문구로 바꾸지 않는다(문구 중복·원래 정보 유실 방지).
10. (v1.1, #122 후속·#90·#78) **입력 나이 결론은 Checker 나이 판정을 따른다:** 8번 다음, 9번 앞에 적용한다. 정책의 나이 조건이 하나이고 OR·NOT 그룹이 없으며 Checker 나이 사유가 "만 A~B세 기준에 입력한 만 N세가 포함됩니다/포함되지 않습니다." 형식일 때만 다룬다(NOT 아래 나이 조건은 Checker가 확정한 나이 제외 사유가 있을 때만).
   - 입력한 나이에 대해 단정한 절("입력하신 만 18세는 연령 기준에 포함되지만")이 판정과 반대면 그 절만 "입력하신 만 N세는 연령 기준(만 A~B세)에 포함되지 않고/포함되고"로 바꾼다. 인용 번호는 유지한다.
   - 기준 범위 설명("대상연령은 18세~39세로 안내돼 있습니다"), 유보 절("포함되는지는 확인이 필요해요"), 판정과 같은 방향의 절, 나이 미입력·나이 조건 여러 개·OR 그룹은 바꾸지 않는다. 바꾼 경우 8번과 같이 경고 로그와 `warn` notice를 붙인다.
   - (v1.12, #39 후속) 자녀 월령도 같은 기준으로 맞춘다. 자녀 월령 조건이 하나이고 OR·NOT 그룹이 없으며 Checker 사유가 "자녀 월령 L개월 이하/미만 기준에 입력한 M개월은 포함됩니다/포함되지 않습니다." 형식일 때만, 입력한 월령에 대해 단정한 절("자녀 월령 24개월은 … 포함되지 않으므로")이 판정과 반대면 "입력하신 자녀 월령 M개월은 월령 기준(L개월 이하)에 포함되고/포함되지 않고"로 바꾼다. 바로 뒤에서 그 결론만 이어 받는 절("이 기준만 보면 대상에서 제외됩니다")도 같은 결론이므로 뺀다. 기준 설명("24개월 미만 아이를 양육하는")과 유보 절은 바꾸지 않는다.
11. (v1.1, #103·#122 후속) **신청 링크 보정 문구 표기:** 전용 신청 URL이 `null`인 정책의 웹 신청 단정을 "정책명: 직접 신청 링크는 확인되지 않았어요. 신청 방법은 공식 공고에서 확인해 주세요."로 바꿀 때, 같은 정책의 안내는 한 답변에 한 번만 넣고 뒤의 같은 정책 절은 인용 번호만 남긴다. 바꾼 문장 뒤의 쉼표·세미콜론은 공백으로 바꾼다('…확인해 주세요., …' 금지). 답변에 이미 접수 미확인 문구가 있으면 접수 문구는 덧붙이지 않는다. (#122 1번 재검증 후속) 한 정책만 다루는 답변에서는 정책명을 붙이지 않고 문구만 넣는다(4번 접수 문구와 같은 기준). 답변이 이미 어떤 정책의 "신청 주소·링크는 확인되지 않았다"는 절(웹 신청 단정이 섞이지 않은 절)을 썼으면 그 정책에는 보정 문구를 다시 넣지 않고 웹 신청 단정 절만 뺀다. 여러 정책 답변에서는 그 절의 정책명, 없으면 인용 번호, 없으면 같은 문단·목록 줄에서 앞서 이름이 나온 정책으로 대상이 하나로 정해질 때만 그 정책의 안내로 본다. 빠진 절이 문장 앞절이면 뒤 쉼표를 지우고, 뒷절이면 "신청 방법은 공식 공고에서 확인해 주세요."로 바꾸며, 인용 번호는 유지하되 인용만 남으면 같은 정책의 링크 안내 문장(없으면 바로 앞 문장)의 인용 묶음으로 옮기되, 그 묶음의 출처가 모두 같은 정책일 때만 옮기고(다른 정책 문장의 근거에 섞지 않음), 같은 번호가 이어지면 하나로 합친다. 절이 빠질 때는 앞뒤 구분자 중 줄바꿈이 적은 쪽을 지워 문단 구분을 남긴다. 같은 답변에 "신청 주소·링크 미확인"만 말하는 짧은 문장(인용 제외 80자 이하, 미확인 서술 뒤에 다른 정보가 이어지지 않는 문장)이 거듭 나오면 첫 문장만 남기고, 뺀 문장의 인용 번호는 첫 문장의 인용 묶음으로 옮긴다. 같은 번호가 이어지면 하나로 합친다. "온라인 접수는 불가", "온라인이 아닌 방문으로", "온라인 대신 우편으로"처럼 웹 신청을 부정한 절은 보정하지 않는다. "접수 여부를 공식 공고에서 확인해 주세요"(목적격)는 합의 문구와 같은 안내로 보고 접수 문구를 덧붙이지 않는다. 홈페이지·주소 표현 없이 "신청은 온라인으로 ○○에서"라고만 쓴 절은 같은 정책 원문에 온라인 신청 안내("온라인(○○) 신청서", "온라인 접수")가 있고 온라인 신청을 받지 않는다는 문장이 없으면 신청 방법 설명으로 보고 그대로 두고, 근거가 없으면 웹 신청 단정으로 보고 보정한다. 고용센터 방문도 원문에 방문 신청 근거가 있으면 방문 접수처로 남긴다. (v1.10) 보정으로 절을 바꾸거나 지워도 줄 앞 목록 기호('- ', '1) ')는 남긴다. 여러 정책 답변에서 정책명이 든 앞절을 지우면 남은 설명 앞에 "정책명: "을 붙이고, 같은 문장 앞에서 이미 정책명이 나온 절을 바꿀 때는 보정 문구에 정책명을 다시 붙이지 않는다. "확인된 신청 주소는 … 직접 신청 링크는 확인되지 않았어요"처럼 신청 행위·홈페이지·URL 없이 주소 명사와 미확인 서술만 있는 절도 이미 적은 안내로 본다. (v1.19, #204) 전용 신청 URL이 있는 정책 하나만 가리키는 신청 안내 절에 그 정책의 공식 신청 주소·`source_url`·같은 정책 근거 원문 URL이 아닌 `http(s)://` 주소가 있으면 그 주소만 공식 신청 주소로 바꾸고 문장은 그대로 둔다(스킴·앞의 `www.`·끝 `/` 차이는 같은 주소로 본다). 여러 정책을 함께 가리키는 절은 바꾸지 않는다. (v1.20, #210) URL은 URL에 쓰는 ASCII 글자까지만 읽어 바로 붙은 조사·서술어("…/apply에서"·"…입니다")·굵게 표시(`**`)는 그대로 두고, 공식·출처·근거 주소는 `#` 조각·호스트 대소문자 차이와 한글 원문·퍼센트 인코딩(대문자 16진수) 차이도 같은 주소로 보며(경로 대소문자나 소문자 16진수 인코딩이 다르면 다른 주소로 보고 공식 주소로 바꾼다), 경로에 한글이 든 근거 URL도 그대로 둔다. '/' 바로 뒤 한글은 그 뒤에 '/'가 더 있을 때만 한글 경로("…/법령/청년기본법")로 읽고 아니면 조사로 본다. 글자만으로 경로와 조사를 가를 수 없어 남는 한계: 한글 경로 끝에 조사를 붙여 쓴 다른 주소("…/법령/청년기본법에서")는 조사까지 바뀌고, '/'가 하나뿐인 한글 경로·한글 도메인 주소는 한글 부분이 남거나 바뀌지 않으며, 공백 없이 URL에 이어 쓴 글자("…/apply.2026년"·"…/에서·온라인/방문")는 URL로 읽혀 함께 바뀔 수 있다. 신청 안내 절("신청 링크·주소" 등)에 스킴 없이 `www.`로만 쓴 주소도 같은 기준으로 바꾼다.

**예시:** LLM 본문이 `[1]`, `[3]`만 사용하면 `{1:1, 3:2}`로 치환하여 최종 본문은 `[1]`, `[2]`, `citations`는 정확히 2개가 된다.

## 8. React ↔ FastAPI 계약

### 8.1 엔드포인트/실행

| 항목 | 개발 기준 |
|---|---|
| 질문 API | `POST /api/ask` |
| 전체 정책 목록 API (v1.5) | `GET /api/policies` — 릴리스 파일 읽기 전용. 검색·임베딩·LLM·개인 판정 없음. 파라미터·응답은 끝 절 「읽기 전용 전체 목록」 |
| 상태 확인 | `GET /health` |
| Swagger | `GET /docs` |
| 백엔드 실행 | `python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000 --env-file .env` (README와 같음. 코드 수정 중 자동 재시작이 필요하면 개발자가 `--reload`를 붙임) |
| 프론트 설정 | `frontend/.env.local`의 `VITE_ASK_API_URL=http://127.0.0.1:8000/api/ask` (**전체 URL**). 목록은 `VITE_POLICY_API_URL`(전체 URL)이 있으면 그 주소, 없으면 `VITE_ASK_API_URL`과 같은 서버의 `/api/policies`를 쓴다(v1.5) |
| CORS | `http://127.0.0.1`과 `http://localhost`는 개발 포트와 관계없이 허용합니다. 그 외 출처는 `ASK_CORS_EXTRA_ORIGINS`에 쉼표로 구분해 명시합니다. 와일드카드(`*`)는 무시합니다. |
| 프론트 요청 타임아웃 | **60,000ms 적용**. `frontend/src/config/request.ts`의 `ASK_TIMEOUT_MS`를 클라이언트가 사용한다. |

`127.0.0.1`과 `localhost`는 브라우저에서 다른 origin일 수 있다. 시연/로컬 개발 주소를 맞춘다. 프론트 타임아웃(60초)과 별개로, (v1.16) 서버 Pipeline은 요청마다 전체 마감 55초(`backend/core/deadline.py`)를 두고 그 안에서만 분야 보충 검색·LLM 재시도를 한다. 모델/DB별 실제 응답 시간은 계속 측정한다.

### 8.2 요청 JSON (React 현재 타입 유지)

```json
{
  "question": "서울에 사는 25세 청년이 확인할 지원 정책이 있나요?",
  "profile": {"age": 25, "region": "서울", "income": null},
  "history": [],
  "awaiting_field": null
}
```

자녀 월령을 함께 보내는 예(v1.8): `"profile": {"age": 32, "region": "전북", "income": null, "child_age_months": 10}`

| 필드 | 검증 규칙 |
|---|---|
| `question` | 공백 정리 후 1~2000자; 위반 422 |
| `profile.age` | 정수 `0..120` 또는 `null` |
| `profile.region` | 문자열, `""`은 미입력. 미인식은 `None` 정규화 및 보류 안내 |
| `profile.income` | 0 이상 유한한 `number` 또는 `null`, 단위 만원 |
| `profile.child_age_months` (v1.8, 선택) | 자녀 월령, 단위 **개월**. 0 이상 정수 또는 `null`, 기본값 `null`(생략 가능). 허용: 생략, `null`, `0`, `10`, `24`, `25`. 거부(422): `-1`, `24.5`, `24.0`, `"24"`, `true`, `false`, 배열·객체. 신청자 `age`와 별개(§3.2) |
| `history` | `role=user/assistant`, `text` 문자열, 최근 10턴까지만 사용 |
| `awaiting_field` | `string|null`; MVP 확정 판정에 반영되는 필드는 `profile`의 `age/region/income`과 `child_age_months`(v1.8)뿐 |
| `selected_policy_id` (v1.5, 선택) | `string|null`, 형식 `^POL_[A-Z0-9_]+$`, 최대 128자, 위반 422. 목록에서 고른 정책으로만 상담할 때 사용. 생략·`null`이면 기존과 동일하게 처리(§3.3) |

`age`·`child_age_months` 정수와 `income` 유한수 검증에서는 bool, NaN, Infinity, 문자열 자동 변환 등에 주의한다. 프론트가 후속 답변을 사용자 프로필에 반영하는지는 프론트 처리(`parseProfile` 등)와 통합 테스트에서 확인한다.

### 8.3 응답 JSON (React 현재 타입 유지)

```json
{
  "status": "answered",
  "answer": "정책 공고에 기재된 연령 범위는 만 19~35세입니다 [1]. 지역 세부 요건은 추가 확인이 필요합니다.",
  "citations": [
    {"title": "가상 지원 공고", "url": "https://example.org/notice", "document_id": "DOC_EXAMPLE", "page_number": null}
  ],
  "policy_checks": [
    {
      "policy_id": "POL_EXAMPLE",
      "policy_name": "가상 지원 정책",
      "agency": "",
      "reception_status": "unknown",
      "conditions": [
        {"field": "age", "label": "나이", "reason": "검증된 조건을 충족합니다.", "status": "eligible", "reason_code": null},
        {"field": "region", "label": "거주 지역", "reason": "세부 지역 검증이 필요합니다.", "status": "needs_check", "reason_code": null}
      ],
      "source_url": "https://example.org/notice",
      "official_apply_url": null,
      "contacts": [
        {"agency": "가상 상담센터", "phone": "02-000-0000",
         "document_id": "DOC_EXAMPLE", "chunk_id": "DOC_EXAMPLE_C01", "source_url": "https://example.org/notice"}
      ],
      "exclusion_reasons": null,
      "official_requirements": null,
      "application_schedule": null,
      "required_documents": null,
      "requirement_excerpts": null
    }
  ],
  "follow_up_questions": [
    {"kind": "ask_info", "text": "거주 지역을 알려주세요.", "field": "region"}
  ],
  "checked_at": null,
  "notice": {"kind": "warn", "title": "추가 확인 필요", "text": "자동 판정을 보류한 조건이 있습니다. 공식 공고를 확인해 주세요.", "code": "condition_hold"},
  "is_sample": false
}
```

**상태값·출처 규칙**

- `status`: `answered`, `no_evidence`, `info` 중 하나. `no_evidence`인 경우 `citations=[]`, `policy_checks=[]`.
- `citations`: 원문 Context에서 만든 실제 출처만 포함. `answer`의 `[n]`과 **배열 인덱스+1** 일치.
- `policy_checks`: **Context에 채택된 정책만** 표시하며 순서는 Context 순서(마감 정책 후순위)를 따른다. 소희 `conditions` 결과를 보수적 재검증한 후 메타데이터를 덧붙인다.
- 화면용 조건 요약(v1.1, 선택): Pipeline에 표시 함수(예: Checker의 `summarize_conditions_for_display`)가 연결되면 **응답의 `conditions`만** 정책별로 요약한다. 원본 행 중에서만 고를 수 있고 `field`·`status` 조합을 바꿀 수 없다(위반 시 `ELIGIBILITY_OUTPUT_INVALID`). (v1.16) 같은 `field`·`status`·`label`의 원본 행 사유 2개 이상을 ` / `로 이어 한 줄로 합친 행도 허용한다(Checker의 가구 안내 병합). 원본에 없는 사유·라벨·상태는 계속 거부한다. LLM에는 요약 전 조건을 그대로 전달한다. 요약 전 원본 조건을 API로 별도 제공하는 필드는 없다(필요 시 별도 합의).
- `conditions[].reason_code`(선택, v1.18): 화면이 다르게 보여 줘야 하는 Checker 사유의 종류 코드. 값 목록은 `backend/eligibility/checker.py` `REASON_CODES`(상수 `REASON_CODE_*`) 한 곳에서 관리하고, `ConditionResult`가 이 밖의 값과 `needs_check`가 아닌 행의 코드를 거부한다(`ELIGIBILITY_OUTPUT_INVALID`). 한 행에는 코드 하나만 붙는다.

  | 값 | 뜻 | `reason` 문구(현재) |
  |---|---|---|
  | `missing_age` | 신청자 나이 미입력으로 보류 | "사용자의 만 나이가 입력되지 않았습니다." (이 문장 하나뿐일 때) |
  | `unknown_group` | 조건 결합 방식(UNKNOWN 그룹) 미확인 | "조건을 묶는 방식이 확인되지 않아 자동 판정할 수 없습니다."로 시작 |
  | `invalid_group` | 조건 그룹 내부 구조 오류 | "조건 그룹의 내부 구조가 올바르지 않습니다."로 시작 |
  | `quality_requirement` | 데이터 품질 경고로 자격 요건 확인 필요(조건 행이 없던 항목의 자리) | "데이터 품질 경고로 해당 자격 요건의 확인이 필요합니다."로 시작 |
  | `quality_hold` | 데이터 품질 경고로 판정 보류(기존 사유 뒤에 덧붙음) | "… 데이터 품질 경고로 자동 판정을 보류합니다." 포함 |

  - 우선순위: 품질 보류 문구가 덧붙은 행은 `quality_hold`다. 단, `unknown_group`·`invalid_group`·`quality_requirement` 행은 행의 첫 사유라 그 코드를 유지한다. 나이 미입력 행에 품질 보류 문구가 붙으면 `quality_hold`로 바뀐다(입력만으로 해결되지 않음).
  - `null`(또는 생략): 위 다섯 사유가 아니다. 판정 결과나 사유의 심각도를 뜻하지 않으며, 그룹 종합 결과 행·조건 구조 없음·소득·가구 원문 확인·Pipeline이 만든 행(선택 정책 지역 불일치 등)은 모두 `null`이다. v1.17 이전 서버 응답과 React 예시 응답에는 이 필드가 없을 수 있다.
  - 화면 fallback: React는 `reason_code`가 있으면 그 값으로 판단하고, `null`·생략이면 예전처럼 `frontend/src/config/checkerReasons.ts`의 문장과 비교한다. 모르는 코드는 다섯 종류 어디에도 해당하지 않는 것으로 본다. 내부 보류 문장을 화면에서 지울 때는 코드가 있어도 같은 파일의 문장을 쓴다(못 지우면 원래 사유를 그대로 두고 '공식 공고 확인' 안내만 붙인다).
  - 화면용 조건 요약(위)으로 사유를 합친 행은 이은 원본 행들의 `reason_code`가 모두 같을 때만 그 값을 갖고, 다르면 `null`이다. `reason_code`는 화면 전용이라 Generator(LLM) 입력에서는 뺀다. LLM은 `reason` 문장만 받는다(내부 코드가 답변에 옮겨지지 않게).
  - 대조 테스트: `tests/unit/test_checker_reason_code.py`(Checker·스키마), `tests/integration/test_reason_code_api.py`(Pipeline·HTTP), `tests/unit/test_shared_constants.py`(백엔드 ↔ 프런트 코드 값·문장).
- `policy_name`: 검색 결과의 `policy_name`.
- `agency`: `graph.policy.agency` 또는 `graph.policy.organization` → `graph.organizations[]`의 실제 기관명 속성 → 없으면 `""`. **없는 기관명 생성 금지**.
- `source_url`: 해당 정책의 인용 가능한 `evidence[].source_url` 우선 → 적합한 Graph 원문 URL → 없으면 `""`. 링크가 비어 있으면 프론트는 링크 버튼을 숨겨야 한다.
- `official_apply_url`: 실제 `graph.policy.official_apply_url`에 **유효한 신청 URL**이 있을 때만. 공고 URL을 임의로 복사하지 않는다. 없으면 `null`.
- `contacts`(선택, v1.2 추가·v1.3 필드 보완): 해당 정책의 **채택 청크 전체**(`contexts`에 선택된 이 정책의 모든 청크)에서 `[문의처]` 블록을 모으고, 그중 유효한 문의처가 하나도 없을 때만 같은 정책의 **인용 가능하지만 채택되지 않은 후보**로 보완한다. `{agency, phone, document_id, chunk_id, source_url}` 목록이며, 원문에 없으면 `null`(빈 배열 아님). 기관명·전화번호가 모두 같은 항목은 첫 등장 순서로 한 번만 남기고, 같은 기관이라도 전화번호가 다르면 둘 다 유지한다. `document_id`·`chunk_id`·`source_url`은 그 문의처가 실제로 나온 청크를 가리키며, `source_url`이 유효한 http(s) 주소가 아니면 `null`이다. `phone`은 원문 숫자·구분자 그대로이며, 번호 뒤에 설명이 더 있으면(예: "각 기관 120 센터") 맥락을 잃지 않도록 구절 전체를 담을 수 있다 — 항상 전화번호 단독 형식은 아니다. 프론트에서 그대로 노출할 때 이 점을 감안한다.
- `exclusion_reasons`(선택, v1.4 자리 예약 · v1.7 실제 값 전달 — #78): NOT 제외 조건 중 사용자가 실제로 걸린 사유 목록. `{field, label, reason}` — `field`·`label`은 `conditions[].field`/`.label`과 같은 체계를 쓰고(복합 제외 조건은 `field: "eligibility"`일 수 있다), `reason`은 Checker가 만든 문구 그대로다. 사유 생성은 Checker(`check_eligibility`) 단일 책임이며, Pipeline은 같은 정책의 Checker 결과를 다시 계산하지 않고 순서·문구 그대로 전달한다. 종합 판정이 `ineligible`이 아니거나 Pipeline이 보류로 낮춘 필드의 사유는 전달하지 않는다. 없으면 `null`이며, `null`은 '제외 조건 없음'이 아니라 '확정된 제외 사유가 전달되지 않음'이다. Generator 입력의 같은 정책 `policy_checks`에도 같은 값이 들어간다. 세부 규칙은 문서 끝 「#78 제외 사유 전달」 절. #107의 원문 블록 발췌는 조건 트리 기반 제외 사유 생성과 구분한다.
- `official_requirements`(선택, v1.4 자리 예약 · v1.6 채움 규칙 — #76): 정책이 요구하는 공식 자격 기준과 "내 조건 판정"을 화면에서 분리해 보여주기 위한 목록. `{label, value, document_id, chunk_id}` — `value`는 원문 그대로의 값이며, 중위소득 비율의 임의 금액 환산이나 기준연도 변경을 금지한다. `document_id`·`chunk_id`는 그 기준이 실제로 나온 같은 정책의 채택 근거를 가리킨다. 검수 기록이 있으면 우선 쓰고, 없으면 채택 근거에서 명확한 항목만 제한적으로 원문 그대로 담는다. 자동 추출한 항목은 검수 완료 기준이 아니다. 확인 가능한 기준이 없으면 `null`이며, `null`은 '조건 없음'이 아니라 '확인 가능한 기준이 없음'이다. 사용자의 충족 여부는 `conditions`(Checker)만 나타낸다. 세부 규칙은 문서 끝 「#76 공식 자격기준」 절.
- `application_schedule`(선택, v1.5): Checker `reception_status`와 같은 기준으로 계산한 날짜 정보 `{evaluated_on, start_date, end_date, is_ongoing, days_to_start, days_to_end}`. 상태가 `unknown`이거나 다시 계산한 상태가 다르면 `null`. 임의 마감 시각·예산 소진일을 만들지 않는다(끝 절 「신청 일정」). (v1.13) `closing_soon`: 접수 중(`open`)이고 상시 접수가 아니며 마감까지 0~7일 남았으면 `true`(Checker `SOON_WINDOW_DAYS`). 화면은 남은 일수로 다시 계산하지 않는다.
- `deadline_rank`(선택, v1.13): 마감순 정렬 순위. 0 마감일이 있는 접수 중, 1 접수 예정, 2 그 밖의 접수 중(상시 등), 3 접수 상태 미확인, 4 마감. Checker `deadline_rank()`가 계산하며 `GET /api/policies`의 `items[]`에도 같은 값이 있다. 순위 0끼리는 `days_to_end`가 작은 순서다. 값이 없는 예전 응답이나 화면에서 일정을 믿을 수 없다고 본 정책(지난 날짜 응답 등)은 3으로 둔다.
- `required_documents`(선택, v1.5): 원문 `[구비서류]`·`[제출서류]` 블록 발췌 `{text, document_id, chunk_id, source_url}` 목록. 완전한 서류 목록을 보증하지 않는다. 없으면 `null`.
- `requirement_excerpts`(선택, v1.5): 원문 `[지원대상]`·`[선정기준]`·`[지원대상 및 선정기준]` 블록 발췌 `{label, text, document_id, chunk_id, source_url}` 목록. 항목 단위 공식 기준(`official_requirements`)이 아니며 값·단위·연도를 환산하지 않는다. 없으면 `null`.
- 선택 정책 지역 보류(v1.5): `selected_policy_id` 요청에서 정책의 대상 지역(`graph.regions`)에 입력 지역도 전국도 없으면, §4.3 Pipeline 방어 규칙대로 처리한다. Checker의 `region` 행이 `eligible`이면 `needs_check`로 내리고 기존 사유 뒤에 지역 불일치 사유를 덧붙인다. `region` 행이 없거나 `needs_check`뿐이면 그 사유는 바꾸지 않고 `{"field": "region", "status": "needs_check"}` 행(대상 지역·입력 지역을 적은 사유)을 따로 앞에 둔다. `ineligible` 행이 있으면 그대로 둔다. 종합(`eligibility`) 행이 `eligible`이면 `needs_check`로 내리고 사유를 덧붙인다. 불충족으로 단정하지 않는다.
- `checked_at`: **공식 원문 재확인 시간**을 검증 가능할 때만 ISO 8601 문자열. 데이터 수집시각/오늘 날짜를 임의로 넣지 않는다. MVP 기본은 `null`.
- `notice`: 하나라도 보류된 조건이 있으면 `warn`, 그렇지 않으면 `null`(또는 의미 있는 `info`). (v1.13) `code`: `unknown_region`(입력 지역을 시·도로 확인하지 못함), `condition_hold`(보류된 조건 있음), `answer_aligned`(생성 본문을 구조화된 정책 정보에 맞춰 바꿈), 그 밖은 `null`. 화면은 문장이 아니라 `code`로 안내 종류를 알아본다.
- `is_sample`: 실제 검색·실제 LLM 응답은 `false`; **프론트 Mock 등 가상 응답만 `true`**.
- `kind="ask_info"`의 `field`는 `age/region/income`만 허용. 화면과 연결되지 않은 필드를 새로 만들지 않는다.

## 9. 오류 처리 및 시간 제한

| 상황 | HTTP | 반환/정책 |
|---|---:|---|
| 원문 기반 정상 답변 | 200 | `AskResponse.status="answered"` |
| 검색 성공, 채택 가능한 원문 없음 | 200 | `no_evidence`, `citations=[]`, `policy_checks=[]`, LLM 미호출 |
| (v1.15) 질문이 정책과 관계없거나 원문이 질문과 관계없다고 LLM이 판단 | 200 | `no_evidence`, `citations=[]`, `policy_checks=[]`, `follow_up_questions=[]` |
| 답변 대신 정보 안내 | 200 | `info`, 필요 시 `follow_up_questions` |
| 요청 형식·값 오류 | 422 | Pydantic/입력 검증 오류 |
| 검색 DB·Ollama 연결/설정 장애 | 503 | `SEARCH_BACKEND_UNAVAILABLE` |
| 검색 요청 시간 초과 | 504 | `SEARCH_TIMEOUT` |
| (v1.21) 검색 모듈이 질문·필터 입력을 거부(검색 프로필 설정 오류는 위 503) | 422 | `INVALID_SEARCH_INPUT` ("정책 검색 입력을 확인해 주세요.") |
| LLM 서비스 연결·호출 실패 | 502 | `LLM_UNAVAILABLE` (v1.13: 공급자 5xx·연결 실패는 0.5초 뒤 한 번만 다시 시도한 뒤에도 실패할 때. 401·403·400 등 그 밖의 상태 오류는 다시 보내지 않음) |
| (v1.13) LLM 공급자 요청 한도 초과(429) | 503 | `LLM_RATE_LIMITED` ("답변 생성 요청이 많아 잠시 후 다시 시도해 주세요."). 다시 보내지 않음 |
| LLM 호출 시간 초과 | 504 | `LLM_TIMEOUT` (v1.16·v1.21: 요청 마감까지 7초 미만이 남아 LLM을 호출하지 않은 경우 포함. 최소 시도 5초 + 후처리 여유 2초) |
| LLM 출력 JSON·인용 번호·스키마 오류 | 502 | `LLM_OUTPUT_INVALID` |
| 조건 함수 반환 구조 오류 | 502 | `ELIGIBILITY_OUTPUT_INVALID` |
| 예기치 않은 서버 코드 오류 | 500 | `INTERNAL_ERROR` ("요청 처리 중 오류가 발생했습니다.", v1.21에 코드 이름 표기). 상세 노출 금지 |
| (v1.5 `GET /api/policies`) 파라미터 오류 | 422 | `status`·`sort` 허용값 밖, `limit` 1~500 밖, `offset` 음수, `q` 200자·`region`·`category` 100자 초과 |
| (v1.5 `GET /api/policies`) 릴리스 파일 누락·manifest 해시 불일치·ID 중복·참조 누락 | 503 | `POLICY_CATALOG_UNAVAILABLE` ("정책 목록을 잠시 불러올 수 없습니다."). 이전 캐시를 최신 결과로 대신 반환하지 않음 |

오류 JSON은 정상 `AskResponse`가 아니다.

```json
{
  "detail": {
    "code": "SEARCH_BACKEND_UNAVAILABLE",
    "message": "정책 검색 서비스를 잠시 이용할 수 없습니다. 다시 시도해 주세요."
  }
}
```

- `HybridSearchInputError`는 입력 원인이면 422, `HybridSearchBackendError.kind=="timeout"`은 504, 기타 해당 백엔드 장애는 503으로 분류한다. 검색 프로필/컬렉션 설정 문제는 클라이언트 잘못이 아닐 수 있으므로 **내부 설정 오류를 422로 단정하지 않는다**.
- LLM/provider의 타임아웃·연결 오류를 구분해 전달한다. 일반적인 프로그래밍 버그를 502로 일괄 은폐하지 않는다. (v1.13) SDK 자동 재시도는 끄고(`max_retries=0`) Generator가 오류 종류별로 정한다. 시간 초과는 이미 제한 시간을 다 썼으므로 다시 보내지 않는다. (v1.16) 재시도와 LLM 호출 시간은 요청 전체 마감 55초 안으로 제한한다(검색·보충 검색 시간까지 합쳐 화면 제한 60초를 넘지 않게 함).
- 사용자에게 공개하는 오류에는 상세 스택, DB URI, API 키, 비밀번호를 넣지 않는다. 로그에도 민감한 프로필·키를 쓰지 않는다.
- React `client.ts`는 오류 응답 본문의 `detail.code`를 읽어 화면이 정한 문구로 안내한다. 서버 `detail.message`는 계약에서 문장이 정해지지 않은 외부 데이터라 그대로 보여 주지 않는다.
- API 60초 목표에서도 초기 Ollama 로딩+검색+LLM 시간을 실제로 측정한다. 워밍업은 **첫 요청 지연을 줄일 뿐 성공·타임아웃 보장은 아니다.** 무제한 재시도는 금지하고, 실패 시 명확한 오류를 반환한다.

## 10. 개발 시작 전/후 설정 체크

**지인**

- [ ] `dev` 최신 상태 확인 후 `feature/rag-api-integration` 브랜치 생성
- [ ] 본 문서를 `docs/api/ask_contract.md`로 추가하고 PR 리뷰
- [ ] `build_contexts()` 및 Mock 기반 `run_ask_pipeline()` 구현
- [ ] 검색 Session 수명·동시성 보호·선택적 워밍업 구현
- [ ] 품질 보류 재검증, 인용 검증/재번호, 출력 Pydantic 검증
- [ ] `POST /api/ask`, `GET /health`, CORS, Swagger 구현
- [ ] API 서버·테스트 의존성을 `requirements.txt`에 반영(LLM SDK·환경변수 이름은 소희 PR, v1.1)
- [ ] Qdrant/Neo4j/Ollama 복원 및 검색 프로필 확인
- [ ] 소희 PR 병합 뒤 실제 함수 연결·React 통합 테스트

**소희**

- [ ] §4 `check_eligibility()` 구현(동기 함수, 필수 JSON 필드·enum 준수)
- [ ] `AGE` 문자열 값, `AND/OR/NOT/UNKNOWN`, `MISSING_IN_GRAPH` 처리 단위 테스트
- [ ] `hold_auto_eligibility`, `affected_attributes` 및 접수기간 `unknown` 테스트
- [x] §5 `generate_answer()` 구현(동기 함수, 출처 번호·후속 질문 규격 준수)
- [ ] 모델명·SDK·API 키 **변수명**·타임아웃·최대 토큰·비용 한도 공유
- [ ] `feature/eligibility-llm`에서 PR. 개발 중 시그니처 변경이 필요하면 지인에게 먼저 공유

**민지**

- [ ] 기존 `AskRequest`/`AskResponse` 필드 유지 확인
- [ ] `frontend/.env.local`의 전체 API URL 설정
- [x] 프론트 요청 제한 **60,000ms 적용**
- [ ] `no_evidence/info/answered`, `needs_check`, `unknown`, 빈 URL/`null` 및 `notice` 표시
- [ ] `ask_info.field`를 `age/region/income` 프로필에 반영하는 흐름 확인
- [ ] API 4xx/5xx 화면 표시와 실제 `is_sample=false` 확인

**민혁**

- [ ] `dev`와 DB 인계 데이터셋/컬렉션/임베딩 모델 일치 여부 확인
- [ ] 검색 데이터 복원 절차와 지역 필터 동작 확인

## 11. 최소 통합 테스트 (T01~T26)

| 번호 | 시나리오 | 기대 결과 |
|---|---|---|
| T01 | 원문 청크 2개 + 정상 소희 함수 | 200 `answered`, 실재하는 번호만 인용 |
| T02 | `policies=[]` | 200 `no_evidence`, LLM 미호출 |
| T03 | 정책은 있지만 인용 가능한 원문 없음 | 200 `no_evidence`, 정책 카드 없음 |
| T04 | `graph_status="MISSING_IN_GRAPH"` | 자격 상태 `needs_check` |
| T05 | `hold_auto_eligibility=True`, `affected_attributes=["region"]` | 지역만 `needs_check`, 영향 없는 나이 유지 |
| T06 | 품질 보류 범위 `all`/불명확 | 전체 조건 `needs_check` |
| T07 | `UNKNOWN` 조건 그룹/구조 문제 | 영향 범위 모르면 전체 보류 |
| T08 | 소희 함수가 보류 대상에 `ineligible`/`eligible` 반환 | Pipeline이 `needs_check`로 조정 |
| T09 | LLM이 없는 번호 `[9]` 인용 | 502 `LLM_OUTPUT_INVALID` |
| T10 | LLM이 `[1]`, `[3]`만 인용 | 최종 `[1]`, `[2]`; citations 2개 |
| T11 | `used_source_ids`와 본문 인용 불일치 | 본문 기준 응답 + 로그 |
| T12 | `answered`인데 인용 없음 | 502 `LLM_OUTPUT_INVALID` |
| T13 | 지역 `""` vs `"서울"` | 필터 없음 vs `"서울특별시"` 검색 필터 |
| T14 | DB 연결/인증 실패 | 503; 근거 없음으로 위장하지 않음 |
| T15 | LLM 타임아웃 | 504; 가짜 답변 없음 |
| T16 | 신청기간이 `상시/공고참조` 또는 `상시신청` 추출 텍스트뿐(`application_is_ongoing` 없음) | Checker가 `unknown`; Pipeline은 Checker 결과를 덮어쓰지 않음 |
| T16-1 | 종료일 없음 + `application_is_ongoing=true` | 시작일 과거·없음 → `open`, 시작일 미래 → `before` |
| T17 | `awaiting_field="child_age"` | 프로필에 없는 필드로 자동 자격 판정하지 않음 |
| T18 | 선택된 Context 정책 2건, 검색 정책 5건 | LLM 입력·정책 카드는 Context의 2건에 한정(정렬용 내부 판정은 후보별 1회) |
| T19 | 검색 1위 정책이 `closed` | Context·출처 번호·정책 카드에서 다른 정책 뒤로 이동, 삭제하지 않음 |
| T20 | `open`/`before`/`unknown` 혼합 | 기존 검색 순서 유지 |
| T21 | Checker가 `needs_check`와 구체적 사유 반환 | 사유가 LLM 입력·응답에 그대로 유지 |
| T22 | 정규화 프로필 | Generator에 `profile=` 키워드로 전달(서울→서울특별시, 소득 0 유지, 미입력 None) |
| T23 (v1.8) | `child_age_months` 생략·`null`·`0`·`24` / `-1`·`24.5`·`"24"`·`true`·`false`·배열·객체 | 앞은 200, Checker·Generator에 같은 값 그대로(생략은 `None`, `0` 유지) / 뒤는 422, 입력값 미노출, 검색 미호출 |
| T24 (v1.8) | 자녀 월령 조건(`POL_GOV_050`의 `COND_CHILD_AGE_LE_24M`, LTE 24), 데이터 품질 보류 없음(fixture) | 자녀 월령 조건 단독: 0·10·23·24 → `eligible`, 25 → `ineligible`, 미입력 → `needs_check`. 정책 종합 판정은 다른 조건과 함께 Checker가 정한다. 신청자 `age`로 대신 판정하지 않음 |
| T25 (v1.8) | 같은 조건 + 데이터 품질 보류(`data_quality.affected_attributes`에 `children`) | 월령과 관계없이 `children`·종합 모두 `needs_check`(보류), `exclusion_reasons`는 `null`(보류는 확정 제외가 아님). 사유에는 Checker의 비교 결과(24 "포함됩니다" / 25 "포함되지 않습니다")와 보류 문구가 함께 남는다. 2026-11-27 실제 R3D(verify) 읽기 전용 검증에서 `POL_GOV_050`은 이 경우였다: `children` 보류는 정적 플래그 `MARRIAGE_CHILD_NOT_MODELED`(S10, `children` incomplete)에서만 오고, `region`은 그래프 계산 경고로 함께 보류된다. 같은 정책 객체에서 보류만 메모리상 끈 사본은 24 → `children` `eligible`(종합은 가구 원문 확인 행 때문에 `needs_check`), 25 → `children`·종합 `ineligible`. 플래그 유지·해제는 데이터 담당 판단(`docs/reports/issue39-r3d-child-age-20261127.md`) |
| T26 (v1.8) | `child_age_months`가 입력된 상태에서 본문에 "자녀가 여러 명이면 자녀별 월령을 각각 알려 주세요" 안내 | 다자녀 안내는 유지, 같은 자녀 월령을 다시 묻는 문장("자녀 월령을 알려 주세요")만 제거. 프롬프트에 자녀별 확인 규칙 포함 |

테스트는 **Mock/픽스처 단위 → 소희 실제 함수 → 실제 검색 데이터 → React 브라우저** 순서로 한다. 테스트가 통과하기 전에는 구현 완료라고 표시하지 않는다.

## 12. 변경 관리 및 미확정 운영값

- **인터페이스는 본 v1.0을 초기 구현 기준으로 사용한다.** 소희·민지는 승인 응답을 기다리느라 개발을 멈출 필요 없이 본 규격으로 작업한다.
- 소희 구현 중 **입력/출력 필드, 상태값, 예외 처리**를 바꿔야 하면 변경 내용을 공유해 `ask_contract.md`와 Mock·Pydantic·React 타입·테스트를 같은 변경에 맞춘다.
- **미정이지만 인터페이스를 막지 않는 값:** 시연 비용 한도, 성능에 따른 검색/LLM 타임아웃 세부값. 3차 시연은 OpenAI API와 `gpt-5.4-mini`를 사용한다. Generator는 `OPENAI_API_KEY`를 읽으며 코드 기본값은 `gpt-5.4-mini`이다. 별도 비교 환경에서는 `LLM_MODEL`로 모델을 지정할 수 있다.
- **이미 정한 MVP 기본 정책:** `상시신청` 단독은 `unknown`, `income`은 개인/가구 구분 없으면 자동 확정 금지, `ask_info.field`는 3가지, 정책 카드는 Context에 채택된 정책만, 본문 인용 기준 재번호, 60초 프론트 요청 제한은 실제 코드에 반영해야 할 목표.
- **v1.1 미확정 항목:** 조건 항목 `followup` 키의 응답 노출(§4.3), 요약 전 원본 조건의 API 제공 여부(§8.3), 자녀 개월 수 입력 필드(MVP 이후 별도 이슈).
- **팀 확인이 필요한 코드 변경:** 프론트 타임아웃, 추가 입력 UX, 공통 `requirements.txt`/`.env.example`, PR 병합. 현재 팀원이 이미 승인했다고 가정하지 않는다.

### 참조 코드

- [Hybrid 검색 구현 (`dev`)](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/blob/dev/database/hybrid_search.py)
- [지역 검색/약칭 (`dev`)](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/blob/dev/database/region_search.py)
- [React 요청·응답 타입 (`dev`)](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/blob/dev/frontend/src/api/types.ts)
- [React API 클라이언트 (`dev`)](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN36-3rd-1Team/blob/dev/frontend/src/api/client.ts)

> **MVP 성공 기준:** 근거 없는 적격/부적격 판정 없음 · 실제 원문 출처만 표시 · React와 API 스키마 일치 · 검색/LLM 오류 분리 · 시연 전 통합 테스트 완료.


## #107 목록·신청 정보 연결 (v1.5, PR #109 팀 리뷰 대상, 2026-11-22)

이번 작업에서 강민지가 목록 API·화면 연결을 이어서 구현한다. 판정 규칙·LLM 공급자·DB 재적재는 변경하지 않는다. 기존 v1.4와 호환되는 선택 필드이며 팀 리뷰 대상이다.

### 읽기 전용 전체 목록

`GET /api/policies`: `q`(최대 200자), `region`, `category`(각 최대100자), `status=all|open|before|closed|unknown|soon|ongoing`, `sort=deadline|name`, `offset`(0 이상), `limit`(1~500, 기본500).

- 설정된 `LIFEPOLICY_DATASET_DIR` 릴리스 파일에서 읽는다. 목록 조회는 DB 검색·임베딩·LLM을 호출하지 않는다. 기존 서버의 검색 세션 수명은 유지한다.
- 응답: `items`, 필터 후 전체 `total`, `offset`, `limit`, `dataset_version`, manifest 원본 바이트의 `manifest_sha256`, KST `evaluated_on`, `source_kind=release_files`, 전체 지역·분야 선택지 `regions/categories`.
- item: `policy_id/policy_name/agency/regions/categories/source_url/official_apply_url/reception_status/application_schedule/required_documents/requirement_excerpts`. 개인 `conditions`·자격 점수와 공식 기준(`official_requirements`, #76)은 없다.
- 파일 버전은 검색 DB의 적재 버전을 증명하지 않는다. DB 최신 여부는 별도 검증한다.
- 파일·ID·참조·manifest 해시가 잘못됐으면 503 `POLICY_CATALOG_UNAVAILABLE`. 이전 캐시를 최신 결과로 대신 반환하지 않는다. 해시 비교의 줄바꿈 동등성은 handoff_data와 동일(raw/LF/CRLF).
- 분류·문자열 필터와 정렬은 페이지 분할 전에 적용한다. 지역은 명시된 관계의 정확한 이름으로 필터한다(전국 자동 포함·추론 없음).
- soon은 open·고정 마감일·0~7일만. 일정 계산은 기존 Checker를 사용한다. 500건 초과 목록은 같은 manifest/판정일의 페이지를 합친다.

### 선택 정책 상담

`AskRequest.selected_policy_id`: 선택 문자열 또는 null. 형식 `^POL_[A-Z0-9_]+$`, 최대128자. 없는 기존 요청은 동일하게 처리한다.
기존 검색 1회를 프로필 지역 필터 없이 `policy_id` 필터로만 실행하고, 다른 정책이 반환돼도 제거한다. 사용자가 고른 정책이 프로필 지역과 다르면 검색에서 빼지 않는다. v1.4.0 데이터는 지역 제한을 조건 트리(REGION)가 아니라 정책의 지역 관계(`AVAILABLE_IN`, 검색 결과 `graph.regions`)로만 가지므로, Pipeline이 선택 정책의 대상 지역과 입력 지역을 대조한다. 입력 지역이 대상 지역·전국에 없으면 `region` `needs_check`(대상 지역과 입력 지역을 적은 사유)로 보류하고, 종합 판정이 `eligible`이면 `needs_check`로 보류한다. Checker가 이미 준 `needs_check` 사유는 바꾸지 않는다(§8.3 「선택 정책 지역 보류」). 확정 불충족으로 단정하지 않으며, 입력 지역이 없거나 선택 정책 요청이 아니면 기존 판정을 바꾸지 않는다. 선택 정책의 인용 가능한 근거가 없으면 no_evidence이며 다른 정책으로 대체·추가 검색·LLM 재호출하지 않는다. 프론트는 재시도·추가 조건 입력에도 동일 ID를 유지한다.

### 신청 일정

`policy_checks[].application_schedule`: 선택 객체 또는 null. `evaluated_on`, `start_date/end_date`, `is_ongoing`, `days_to_start/days_to_end`. 기존 Checker 상태와 일치하는 구조화 날짜만 사용한다. 날짜만 있는 계약이며 임의 마감 시각·예산 소진일을 생성하지 않는다.
필드가 없는 기존 응답의 접수 상태는 표시하되 D-day·캘린더를 만들지 않는다. 오래되거나 일수가 불일치하면 재확인 안내 및 신청 버튼 숨김.
(v1.13) '마감 임박' 필터·배지와 마감순 정렬은 `application_schedule.closing_soon`·`deadline_rank`만 쓴다. 화면은 7일 기준이나 순위 표를 따로 두지 않는다.

### 원문 발췌

`required_documents`: 선택 목록 또는 null. 각 항목은 `{text, document_id, chunk_id, source_url}`. 원문 `[구비서류]`, `[제출서류]` 블록만 그대로 발췌한다. 완전한 제출 서류 목록을 보증하지 않으며 화면은 ‘서류 발췌’와 원문 확인 안내를 함께 표시한다.

`requirement_excerpts`: 선택 목록 또는 null. 각 항목은 `{label, text, document_id, chunk_id, source_url}`. 원문 `[지원대상]`, `[선정기준]`, `[지원대상 및 선정기준]` 블록만 그대로 발췌한다. 연도·단위·값을 환산하거나 검수 완료 상태로 승격하지 않는다. 같은 문서·본문 중복만 제거한다.

`official_requirements`는 이 작업(#107)에서 채우지 않는다. 채우는 규칙은 아래 「#76 공식 자격기준」 절을 따른다. 화면은 `official_requirements`가 있으면 그것을, 없으면 `requirement_excerpts`를 같은 '공식 자격기준' 자리에 '원문 발췌'로 표시한다.

상담은 실제 채택 청크에서만 발췌하며, 목록은 해당 정책의 같은 릴리스 청크에서만 발췌한다. 목록 정보가 곧 답변 인용이나 개인 판정 근거로 자동 채택되는 것은 아니다. 필드 생략/null은 이전 응답과 호환된다. source_url이 없으면 동일 document_id의 citation만 연결하며 카드 대표 URL로 대체하지 않는다.

### 프론트 갱신

`VITE_POLICY_API_URL`이 있으면 전체 URL을 사용한다. 없고 VITE_ASK_API_URL이 있으면 같은 서버의 `/api/policies`를 사용한다. 둘 다 없으면 배포 스냅샷 탐색으로 표시하고 전체 일정 연결 상태로 과장하지 않는다.
목록은 최초·KST 날짜 변경·탭 복귀 시 갱신한다. 필터·정렬·저장은 이미 받은 목록을 사용한다. 목록 실패·버전 변경·미확인 일정에서는 과거 마감 임박 안내를 숨긴다. 관심 정책에는 ID·이름·원문 링크만 저장한다.

## #76 공식 자격기준 (v1.6)

`policy_checks[].official_requirements`의 채우는 규칙이다. 필드 구조·Checker 판정·다른 필드는 바꾸지 않는다. 구현: `backend/rag/official_requirements.py`.

- 근거 범위: 이번 응답에서 채택된 **같은 정책**의 청크만 쓴다. 다른 정책의 문서·청크, 채택되지 않은 후보는 쓰지 않는다. 추가 검색·LLM 호출은 없다.
- 우선순위: 값·단위·연도·출처를 검수한 기록이 있고 그 값이 채택 근거 원문에 그대로 있으면 그 기록을 먼저 쓴다. 같은 `label`에는 검수 값만 둔다. 검수 기록의 저장 위치·작성 절차는 미확정이며, 기록이 없으면 다음 규칙만 적용된다.
- 원문 항목 발췌: 검수 기록이 없으면 `[지원대상]`·`[선정기준]`·`[지원대상 및 선정기준]`·`[지원대상 상세]`·`[추가 신청자격조건]` 블록에서 원문이 직접 항목명을 붙인 줄(`항목: 값`, `(항목) 값`)만 담는다. 항목명은 연령·소득·거주·가구·취업·혼인·학력·대상 계열로 제한한다. `label`은 원문 항목명, `value`는 원문 값 그대로다. 항목명 없이 바로 이어지는 줄(예: `※ 단, … 중복수혜 불가`)은 그 항목의 단서이므로 다음 항목명 줄 전까지 `value`에 이어 담는다(원문 줄바꿈·들여쓰기만 공백 하나로 정리). 문장 속 나이·금액을 추측해 뽑지 않는다.
- 자동 추출 항목은 **검수 완료 기준이 아니다.** API·화면은 이를 '검수된 기준'으로 표현하지 않는다. 응답에는 검수 여부를 구분하는 필드가 없으므로, 화면은 원문 항목 발췌임을 함께 안내한다.
- 담지 않는 것:
  - 지원내용·신청기간·신청방법·구비서류·근거법령·참여 제한 블록. 지원 금액을 소득 기준으로, 신청기간을 자격으로 옮기지 않는다. `상시`·`미확인` 일정을 자격으로 옮기지 않는다.
  - 우대·가점·우선·제외·신청기간 문구가 섞인 값, 뒤 줄을 가리키는 값("아래 모든 조건…", "다음에 해당하는 경우…"), 청크 끝에서 잘렸을 수 있는 항목. 단서 줄까지 이은 값 전체에 적용하고, 걸리면 앞줄만 남기지 않고 항목 전체를 뺀다.
  - 이용료·본인부담 구간 문구(`이용료`·`본인부담`·`자부담`·`무료`·`감면`·`할인`)가 섞인 값. 예: "기준중위소득 120% 이하 무료, 소득 초과 가정은 이용료의 40% 본인부담"은 초과해도 이용할 수 있으므로 신청 자격 소득기준이 아니다(사업명 `차상위본인부담`은 해당 없음).
  - 수집기가 만든 문장과 기본값: 온통청년 `[지원대상 및 자격요건]`, 정부24 `[구조화 지원조건 요약]`, `제한없음`·`무관`·`미상`·`0~0세`·`0원 ~ 0원`·`(제한여부: …)`
- `null`: 확인 가능한 기준이 없으면 `null`(빈 배열 아님)이다. `null`은 '조건 없음'·'제한 없음'·`false`가 아니라 '이 응답의 근거로 확인 가능한 기준이 없음'이다. 화면은 기존대로 `requirement_excerpts`를 같은 자리에 '원문 발췌'로 표시한다.
- 데이터 품질 경고: 원문 자체의 표기 오류(`SOURCE_AGE_ERROR_MARK`)가 있으면 그 항목(연령)은 검수 기록이 있어도 담지 않는다. 그래프·Checker 쪽 경고(자동 판정 보류)는 원문 기준이 없다는 뜻이 아니므로 원문 항목 발췌를 막지 않는다. (v1.19, #203) 단, 정적 품질 목록을 적용하지 못한 응답(경고 `STATIC_QUALITY_FLAGS_UNAVAILABLE`)은 원문 표기 오류 경고가 있는지 알 수 없으므로 모든 정책에서 연령 항목을 담지 않는다.
- 출처 정합성: 검색 계층의 `evidence_document_check`가 `MISMATCH`인 문서(그래프상 그 정책의 근거 문서가 아님)의 청크는 검수·발췌 모두 쓰지 않는다. `NOT_TESTED`(그래프 없음)는 빼지 않는다.
- 검수 기록 대조: 값은 숫자 경계까지 맞아야 한다(원문 `150만원`에 검수 값 `50만원`은 불일치). 형식이 잘못된 기록(예: `checks.value`가 배열)은 오류 없이 그 기록만 건너뛴다.
- 개인 판정과 분리: `official_requirements`는 Generator 입력에 넣지 않고 생성 뒤에 붙인다. 사용자의 충족 여부는 `conditions`·`reception_status`(Checker)로만 나타내며, 공식 기준을 찾았다고 판정을 바꾸지 않는다.
- 검증 필요 예외(데이터 동결, 데이터는 수정하지 않음): `SOURCE_AGE_ERROR_MARK`가 붙은 `POL_YC_029`·`POL_YC_033`·`POL_YC_043`은 `[추가 신청자격조건]`에 연령 문구가 있지만 위 규칙대로 연령 항목을 담지 않는다. 경고의 원인이 수집기 템플릿의 `0~0세` 표기인지, 그 문구가 공식 원문인지 데이터 담당 확인이 필요하다.

## #78 제외 사유 전달 (v1.7)

`policy_checks[].exclusion_reasons`를 채우는 규칙이다. 필드 구조·Checker 판정·다른 필드(`official_requirements` v1.6 포함)는 바꾸지 않는다. 구현: `backend/rag/pipeline.py`의 `_confirmed_exclusion_reasons`.

- 역할: 제외 사유 생성(어떤 NOT 조건이 확정 해당인지)은 Checker 단일 책임이다(`backend/eligibility/checker.py`, PR #108). Checker는 단일 조건 트리에서 종합 판정이 `ineligible`일 때만 확정 사유를 만들고, OR 선택 경로 안의 NOT·데이터 품질 보류 필드·`0~120세` 같은 미검증 전 연령 범위·UNKNOWN 조건으로는 제외를 확정하지 않는다. Pipeline은 같은 정책의 Checker 결과를 재계산하지 않고 그대로 전달한다.
- 전달 조건: Pipeline 보류(§4.3 데이터 품질 보류, 입력 누락, 소득 기준 보류, 선택 정책 지역 보류)를 반영한 뒤 그 정책의 종합(마지막 `eligibility`) 행이 `ineligible`일 때만 전달한다. Pipeline이 보류로 낮춘 필드의 사유는 뺀다. 그룹(`eligibility`) 행을 보류했으면 전부 빼고, 다른 필드 보류가 있으면 복합(`field: "eligibility"`) 사유도 뺀다. 남은 사유의 순서·문구는 Checker 그대로다.
- `null`: Checker가 사유를 주지 않았거나 빈 목록, 종합 판정이 `ineligible`이 아님, 위 규칙으로 모두 빠짐. 빈 배열은 보내지 않는다. `null`은 '제외 조건 없음'·'지원 가능'의 증거가 아니다.
- 형식 오류: Checker가 준 값이 `{field, label, reason}` 목록(빈 문자열 불가)이 아니면 `ELIGIBILITY_OUTPUT_INVALID`(502)다.
- 정책 간 혼합 방지: Context에 채택된 정책마다 그 정책의 Checker 결과만 읽는다. 채택되지 않은 정책의 사유는 어떤 응답에도 나오지 않는다. 출처는 같은 정책 항목의 `source_url`·`citations`로 이어지며, `ExclusionReason`에는 별도 출처 필드를 두지 않는다.
- 개별 조건과 구분: NOT 아래 개별 조건의 `eligible`은 '그 제외 조건에 해당'이라는 뜻이다(예: `만 75세 이상(상한 없음) 기준에 입력한 만 80세가 포함됩니다.`). 화면·LLM은 이를 신청 자격 충족으로 표현하지 않고, 종합 판정과 `exclusion_reasons`로 안내한다.
- Generator: 생성 전에 붙이므로 Generator의 같은 정책 `policy_checks`에 같은 값이 들어간다(시스템 프롬프트 「제외 조건 안내」). 화면용 조건 요약(`display_fn`)은 이 필드를 바꾸지 않는다.
- 현재 데이터 주의(v1.4.0 후보): `POL_005`(NOT → OR → 제외 조건 13개)는 `EXTRACTED_NOT_VERIFIED` 등으로 `hold_auto_eligibility=true`라, Checker가 74·75·76·80세·미입력 모두 종합 판정을 `needs_check`로 두고 `exclusion_reasons`는 `null`이다. 품질 보류가 풀리면 75세 이상에서 연령 제외 사유가 전달된다(테스트 시뮬레이션으로만 확인).

예시(가상 정책, sample_only — 80세, ROOT(AND) → NOT → OR(75세 이상)):

```json
{
  "policy_id": "POL_X78",
  "conditions": [
    {"field": "age", "label": "나이", "status": "eligible",
     "reason": "만 75세 이상(상한 없음) 기준에 입력한 만 80세가 포함됩니다."},
    {"field": "eligibility", "label": "자격 요건", "status": "eligible", "reason": "조건 중 하나 이상 충족해야 합니다(종합 결과)."},
    {"field": "eligibility", "label": "자격 요건", "status": "ineligible", "reason": "해당 조건이 충족되지 않아야 합니다(종합 결과)."},
    {"field": "eligibility", "label": "자격 요건", "status": "ineligible", "reason": "모든 조건을 충족해야 합니다(종합 결과)."}
  ],
  "exclusion_reasons": [
    {"field": "age", "label": "나이",
     "reason": "만 75세 이상(상한 없음) 기준에 입력한 만 80세가 포함됩니다. 해당 조건은 지원 제외 기준이며, 입력하신 정보가 제외 대상에 해당합니다."}
  ]
}
```
