# collectors

공식 API와 웹에서 정책 자료를 수집하고 원문 필드를 정규화합니다. 원본과 정제 결과의 관리 기준은 데이터 README에 있습니다.

## 처음 볼 파일

| 경로 | 역할 |
| --- | --- |
| [`api/youthcenter_collector.py`](api/youthcenter_collector.py) | 온통청년 API 수집 |
| [`api/gov24_collector.py`](api/gov24_collector.py) | 정부24 API 수집 |
| [`api/bokjiro_collector.py`](api/bokjiro_collector.py) | 복지로 API 수집 |
| [`html/nhuf_fetcher.py`](html/nhuf_fetcher.py) | 주택도시기금 자료 수집 |
| [`preprocessing/normalize.py`](preprocessing/normalize.py) | 수집 필드 정규화 |

## 다시 수집할 때 주의

- 서비스 데이터(`data/releases/v1.4.0-candidate/`)는 동결돼 있다. 수집기를 다시 돌려도 릴리스는 바뀌지 않으며, 새 릴리스는 별도 빌드·검증 절차로만 만든다.
- API 수집기 3종은 수집 중 오류(페이지 실패·쿼터 초과 등)가 하나라도 있으면 `data/processed/*.jsonl`을 덮어쓰지 않고 같은 폴더의 `*.partial.jsonl`에 쓴다. 오류를 확인한 뒤에도 덮어써야 하면 `COLLECTOR_ALLOW_PARTIAL=1`로 다시 실행한다.
- 복지로 `POL_BOK_*`·`DOC_BOK_*` 번호는 정렬된 원본 파일 순서로 매긴다. 서비스가 추가·삭제되면 번호가 밀리므로, 재수집 결과를 릴리스에 넣기 전에 기존 `servId`↔ID 매핑과 대조해야 한다.
- `retrieved_at`은 정제 시점으로 기록된다. 캐시에서 다시 정제하면 실제 수집일과 달라질 수 있다.
- 모든 수집기와 수집 스크립트는 `api/_common.py`의 `USER_AGENT`(`SSOK-academic-project/0.4 (SKN36 bootcamp)`) 하나만 쓴다. 브라우저로 위장하지 않고 학습용 프로젝트임을 밝힌다. 값을 바꿀 때는 이 상수만 고친다.
- API 수집기 3종의 요청은 모두 `_common.http_get`을 거친다(접속 실패·HTTP 429·5xx만 최대 3회 재시도). 복지로도 같은 재시도를 쓰며, 200이 아닌 응답의 게이트웨이 오류 XML 코드(20·22·30 등)는 예전처럼 `BokjiroApiError`로 기록한다.
- 복지로는 요청 한도 초과(게이트웨이 코드 22, 또는 재시도를 다 쓴 HTTP 429)가 나오면 남은 목록·상세 요청을 보내지 않고 멈춘다. 실행 기록의 `quota_status`(`QUOTA_EXCEEDED_CODE_22`·`QUOTA_EXCEEDED_HTTP_429`)와 `quota_stopped_at`(단계·코드·페이지 또는 servId·순번·남은 건수)에 남기고, 그때까지 받은 결과는 `*.partial.jsonl`로 간다. 일반 5xx는 예전처럼 그 항목만 실패로 적고 다음 항목을 계속 받는다.
- 온통청년 목록 응답의 `resultCode`가 200이 아니면 오류로 적고 그 응답은 캐시하지 않는다(예전에 저장된 오류 캐시는 다시 요청한다). 목록 끝까지 받았는데 건수가 첫 응답의 `totCount`보다 적거나 0건이어도 오류로 적는다. 둘 다 정제 결과는 `*.partial.jsonl`로 간다. `--max-pages`로 일부만 받는 경우는 오류로 보지 않는다(#197).
- 정부24도 같은 기준이다. 페이지 응답에 `data` 목록과 `matchCount`가 없으면 오류로 적고 캐시하지 않는다(예전에 저장된 오류 캐시는 다시 요청한다). 빈 페이지로 끝났는데 건수가 `matchCount`보다 적거나, 세 엔드포인트 중 한 곳에서라도 빠진 서비스가 있으면 오류로 적는다. 정제 결과는 `*.partial.jsonl`로 간다(#204).
- 온통청년 코드정의서(`data/metadata/youthcenter_code_definitions.json`)를 읽지 못하면 경고를 남기고 실행 기록의 `errors`에 적는다. 이때 정제 결과는 `*.partial.jsonl`로 간다.
- `html/nhuf_fetcher.py`는 수집 기록을 기본으로 Git 제외 위치 `data/raw/nhuf_fetch_manifest.latest.json`에 쓴다. 추적 중인 `data/metadata/nhuf_fetch_manifest.json`은 `--update-manifest`를 줄 때만 바뀐다. 이미 있는 원본은 덮어쓰지 않고, 그때 해시는 저장돼 있는 파일로 계산한다. 실패한 대상이 있으면 종료 코드 1로 끝나고, `--update-manifest`를 줘도 추적 기록을 바꾸지 않고 Git 제외 위치에 쓴다(#204).

## 관련 문서

- [상세 가이드](../data/README.md)
