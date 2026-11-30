# SSOK — 전처리 및 정규화 규칙 (3차 확정)

> **담당:** 데이터 수집/검증 담당 (장반석)  
> **상태:** **3차 연동 및 전수 검증 완료**  
> **근거:** [PRD §4.1](../product/PRD.md), [CODING_STYLE §5](../development/CODING_STYLE.md), 3차 작업 지시서 §6

---

## 1. 원본 보존 및 안전한 로컬 저장 (Raw Layer)

- 모든 수집 원본은 `data/raw/<provider>/` 디렉터리에 변형 없이 영구 보존합니다.
  - `data/raw/nhuf/`: 주택도시기금 HTML/PDF (보증부월세대출 신규 HTML 포함)
  - `data/raw/lh/`: LH 공고문/유의사항 PDF 및 정제된 HTML
  - `data/raw/work24/`: 고용24 내일배움카드 HTML
  - `data/raw/gov24/`: 정부24 공공서비스 API 응답(목록·상세·조건 33개 JSON + 개별 아이템 65건)
  - `data/raw/youthcenter/`: 온통청년 API 39개 페이지 JSON + 개별 아이템 65건
  - `data/raw/bokjiro/`: 한국사회보장정보원 목록 XML 1건 + 상세 XML 99건
- 로컬 경로는 반드시 프로젝트 루트 기준 상대 경로 및 정방향 슬래시(`/`)를 적용합니다.

---

## 2. 본문 정제 및 노이즈 제거 규칙 (`collectors/preprocessing/normalize.py`)

1. **HTML 정제:**
   - `<script>`, `<style>`, `<nav>`, `<button>` 태그 및 `.lnb`, `.location`, `.btn_wrap`, `.sns_wrap` 등 내비게이션·버튼 영역 분해(`decompose`).
   - 주택도시기금: `.contents` 또는 `#contArea` 셀렉터로 본문 격리 후 탭/공유/자동로그아웃 텍스트 제거.
   - LH 청약플러스: `#sub_container > section` 타겟팅 및 스크린리더(센스리더) 가이드, 자동로그아웃 모달(`.lyPop`), 빈 테이블(`조회된 데이터가 없습니다`) 완전 배제.
   - 고용24: `#content .cont_wrap` 본문 영역만 추출.
2. **PDF 텍스트 추출:**
   - `pypdf.PdfReader`를 사용하여 페이지 단위로 원형 텍스트 추출 (`--- [Page N] ---`).
   - 표 구조, 자격 조건 문장, 부정문(단, 제외 등) 손실 없이 보존.
3. **Open API XML/JSON 정규화:**
   - 복지로 XML: `wlfareInfoOutlCn`, `tgtrDtlCn`, `slctCritCn`, `alwServCn`, `basfrmList`(구비서류)를 구조적 텍스트로 합성.
   - 정부24 JSON: `지원대상`, `선정기준`, `지원내용`, `구비서류`, `신청기한`을 통합 포맷팅.
   - 온통청년 JSON: `plcyExplnCn`, `plcySprtCn`, `addAplyQlfcCndCn`, `earnEtcCn`, `sbmsnDcmntCn` 결합.

---

## 3. 중복 탐지 및 병합 규칙

1. 동일 정책 판별 기준:
   - 공식 사업명, 소관 부처/운영기관, 지원 대상군, 지원 내용(월세/구직수당/훈련비), 공식 신청 URL 일치 여부 비교.
2. 중복 처리 방식:
   - 다중 출처(복지로/정부24/온통청년)에 동시 존재하는 정책은 **대표 policy_id로 단일화** (`POL_004`, `POL_005`, `POL_006`, `POL_009`, `POL_010`).
   - 각 출처의 상세 문서는 상호 보완적인 근거 문서(`DOC_MOLIT_001`, `DOC_MOLIT_002`, `DOC_MOEL_001`, `DOC_MOEL_002`)로 연계.
   - 모든 병합 및 매핑 이력은 `data/metadata/id_mapping.csv` 및 `data/metadata/dedup_candidates.json`에 기록.

---

## 4. Vector 청킹 및 Graph 엣지 생성 규칙

1. **청킹 규칙 (`chunks.jsonl`):**
   - PDF 문서는 1페이지 내외 기준 분할.
   - 긴 HTML/API 문서는 750자 고정창, 80자 오버랩으로 분할한다(`scripts/build_clean_dataset.py`). `[문의처]` 블록은 중간에서 자르지 않고(#77), 50자 미만 조각은 만들지 않는다.
   - 각 청크에 `chunk_id`, `document_id`, `policy_id`, `policy_name`, `category`, `region`, `target_group` 메타데이터 부여.
   - **적재 대상 (Issue #81 A안, 데이터 담당 합의):** 사람이 검토한 노이즈 청크 27건(출처 URL 꼬리·최종수정일시·게시판 메뉴만 남은 청크)만 적재할 때 뺀다. 목록과 검토 당시 본문 SHA-256은 `database/handoff_data.py`의 `REVIEWED_NOISE_CHUNKS`·`REVIEWED_NOISE_TEXT_SHA256`에 있다.
     - 릴리스 원본 `payload_chunks.jsonl`은 그대로 보존한다 (v1.4.0 672건, v1.3.2 557건). 적재 대상은 v1.4.0 645건, v1.3.2 530건이다(2026-11-30 정정: 이전 표기 600·573은 #118 이전 릴리스 기준).
     - 짧다는 이유만으로 빼지 않는다 (120자 미만은 검토 후보일 뿐). 검토하지 않은 데이터셋이거나 검토 대상의 본문이 바뀌면 제외하지 않고 오류로 멈춘다.
     - 서비스 검색 컬렉션의 B2 청크(현재 R3D 1,249 Point, 이 문단을 쓸 당시 1,139개)는 문서 본문을 다시 청킹한 별개 데이터라 이 제외와 무관하며 바꾸지 않았다. Neo4j와 운영 Qdrant도 바꾸지 않았다. 실제 Qdrant에 이 27건의 Point가 있는지는 확인하지 않았다.
     - 신규 데이터의 청킹 규칙 개선(섹션 경계, API 외 출처의 메타 필드 처리 등)은 별도 후속 Issue에서 다룬다.
2. **그래프 엣지 생성 규칙 (`relationships.jsonl` / `graph_edges.jsonl`):**
   - `ADMINISTERED_BY`: 정책 -> 소관기관
   - `HAS_CATEGORY`: 정책 -> 5대 분야 카테고리
   - `AVAILABLE_IN`: 정책 -> 지역 (전국 또는 17개 시도)
   - `TARGETS`: 정책 -> 생애주기/계층 대상군 (청년, 신혼부부, 취약계층 등)
   - `SUPPORTED_BY`: 정책 -> 공식 근거 문서
   - `MODIFIES_CONDITION_OF`: 개정/우대 규정 -> 대상 정책
