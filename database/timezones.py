"""프로젝트 공통 시간대 상수.

CODING_STYLE §3: 날짜·시간은 Asia/Seoul(KST) 기준으로 통일한다.
backend는 database를 import하므로(예: backend.eligibility.checker → database.eligibility_fields) 공통 상수는
database 쪽에 둔다. 반대로 database가 backend를 import하면 계층이 뒤집히므로 그렇게 하지 않는다.

web_ssr(Django)와 collectors(단독 실행 수집기)는 이 패키지를 import하지 않는 독립 실행 구조라 각자 같은 값을 둔다.
"""

from datetime import timedelta, timezone

# 한국 표준시(UTC+9). 일광 절약 시간이 없어 고정 오프셋으로 충분하다.
KST = timezone(timedelta(hours=9))
