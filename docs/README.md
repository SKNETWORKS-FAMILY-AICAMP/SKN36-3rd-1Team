# docs

서비스 요구사항, 데이터·API 계약, 개발 가이드, 실험 및 검증 기록을 관리합니다.
각 하위 폴더에 한글 제목 목차(`README.md`)를 두었습니다. 아래 순서로 보면 됩니다.

## ⭐ 가장 먼저 볼 것 — 최종 산출물 (4차 제출본)

[`산출물/`](%EC%82%B0%EC%B6%9C%EB%AC%BC/) → **4차 최종 산출물 01~05** (가장 중요한 문서입니다)

- [01 · 요구사항 정의서 (4차)](%EC%82%B0%EC%B6%9C%EB%AC%BC/01%20%C2%B7%20%EC%9A%94%EA%B5%AC%EC%82%AC%ED%95%AD%20%EC%A0%95%EC%9D%98%EC%84%9C%20%284%EC%B0%A8%29.md)
- [02 · 화면설계서 (4차)](%EC%82%B0%EC%B6%9C%EB%AC%BC/02%20%C2%B7%20%ED%99%94%EB%A9%B4%EC%84%A4%EA%B3%84%EC%84%9C%20%284%EC%B0%A8%29.md)
- [03 · 개발된 LLM 연동 웹 애플리케이션 (4차)](%EC%82%B0%EC%B6%9C%EB%AC%BC/03%20%C2%B7%20%EA%B0%9C%EB%B0%9C%EB%90%9C%20LLM%20%EC%97%B0%EB%8F%99%20%EC%9B%B9%20%EC%95%A0%ED%94%8C%EB%A6%AC%EC%BC%80%EC%9D%B4%EC%85%98%20%284%EC%B0%A8%29.md)
- [04 · 시스템 구성도 (4차)](%EC%82%B0%EC%B6%9C%EB%AC%BC/04%20%C2%B7%20%EC%8B%9C%EC%8A%A4%ED%85%9C%20%EA%B5%AC%EC%84%B1%EB%8F%84%20%284%EC%B0%A8%29.md)
- [05 · 테스트 계획 및 결과 보고서 (4차)](%EC%82%B0%EC%B6%9C%EB%AC%BC/05%20%C2%B7%20%ED%85%8C%EC%8A%A4%ED%8A%B8%20%EA%B3%84%ED%9A%8D%20%EB%B0%8F%20%EA%B2%B0%EA%B3%BC%20%EB%B3%B4%EA%B3%A0%EC%84%9C%20%284%EC%B0%A8%29.md)
- [SSOK 발표 자료 (4차, PDF)](%EC%82%B0%EC%B6%9C%EB%AC%BC/SSOK%20%EB%B0%9C%ED%91%9C%20%284%EC%B0%A8%29.pdf)

3차 제출본과 이전 단계 보고서는 [`reports/README.md`](reports/README.md)에 그대로 있으며, 다른 문서는 대부분 산출물의 세부 근거 자료입니다.

## 폴더별 목차

| 폴더 | 내용 | 목차 |
| --- | --- | --- |
| [`product/`](product/) | 서비스 범위·요구사항 | [목차](product/README.md) |
| [`api/`](api/) | 질문 API·데이터 계약 | [목차](api/README.md) |
| [`architecture/`](architecture/) | 시스템 구조·데이터 흐름 | [목차](architecture/README.md) |
| [`data/`](data/) | 데이터 수집·전처리·스키마 세부 근거 | [목차](data/README.md) |
| [`development/`](development/) | 팀 공통 코딩 규칙, 이슈·PR별 작업 기록 | [목차](development/README.md) |
| [`산출물/`](%EC%82%B0%EC%B6%9C%EB%AC%BC/) | 4차 최종 산출물 01~05 (요구사항 정의서·화면설계서·LLM 연동 웹 애플리케이션·시스템 구성도·테스트 계획 및 결과 보고서) | 위 목록 |
| [`reports/`](reports/) | 3차 산출물 1~5 + 이전 단계 보고서(11/05) | [목차](reports/README.md) |

## 처음 볼 파일 (자주 찾는 것만 바로가기)

| 경로 | 역할 |
| --- | --- |
| [`product/PRD.md`](product/PRD.md) | 서비스 범위와 요구사항 |
| [`api/ask_contract.md`](api/ask_contract.md) | 질문 API와 응답 계약 |
| [`data/data_contract.md`](data/data_contract.md) | 데이터 필드와 해석 규칙 |
| [`development/ISSUE105_R3_RUNBOOK.md`](development/ISSUE105_R3_RUNBOOK.md) | 최종 DB 복원 및 검증 (현재 권장 R3D 번들) |
| [`development/ISSUE43_RESTORE_GUIDE.md`](development/ISSUE43_RESTORE_GUIDE.md) | 이전 DB 복원 가이드 (r2 이전 기록, 문제 해결 절 참고용) |
| [`development/ISSUE41_AB_RUN03_ANALYSIS.md`](development/ISSUE41_AB_RUN03_ANALYSIS.md) | 임베딩 모델 비교 기록 |

## 그 외 루트에 남아 있는 문서

| 파일 | 내용 | 참고 |
| --- | --- | --- |
| [`DATA_COLLECTION_REPORT.md`](DATA_COLLECTION_REPORT.md) | 데이터 수집·전처리 검증(초안) | 더 자세한 최종판은 [3차 산출물 01](reports/README.md) |
| [`CROSSCHECK_REPORT.md`](CROSSCHECK_REPORT.md) | GPT 수집 자료 대조·독립 검증 | 산출물 01의 세부 근거 |
| [`reports/ssok-deliverables/SSOK 발표.pdf`](<reports/ssok-deliverables/SSOK 발표.pdf>) | 3차 발표 PPT (11/12) | 3차 발표 자료 |
| [`산출물/SSOK 발표 (4차).pdf`](%EC%82%B0%EC%B6%9C%EB%AC%BC/SSOK%20%EB%B0%9C%ED%91%9C%20%284%EC%B0%A8%29.pdf) | 4차 발표 PPT (12/04) | 4차 발표 자료 |

## 관련 문서

- [상세 가이드](../README.md#전체-로컬-실행--실제-검색과-답변)
