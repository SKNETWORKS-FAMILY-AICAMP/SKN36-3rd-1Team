"""
pytest 세션 공통 설정: 개발자 로컬 .env가 테스트 결과를 바꾸지 않게 한다.

database.embedding.load_env_file·database.qdrant.store.load_project_env는 프로젝트 루트 .env를 자동으로 읽는다
(backend.api.main import 시점 포함). 그대로 두면 개발자 .env의 OPENAI_API_KEY·LIFEPOLICY_DATASET_DIR(저장소 밖
절대 경로 등)가 테스트에 섞여, 같은 코드가 PC마다 다르게 통과·실패한다. 그래서 테스트 세션 동안 두 모듈의 기본
.env 경로를 없는 파일로 바꿔 둔다. 이 파일은 테스트 모듈보다 먼저 import되므로 데이터셋 선택(handoff_data import)도
.env가 아니라 셸 환경 변수만 따른다 (예: 레거시 실행의 $env:LIFEPOLICY_DATASET_DIR="data/handoff"는 그대로 동작).

실제 DB에 붙는 opt-in 스모크(RUN_*_SMOKE=1)를 켠 실행은 접속 설정을 .env에서 읽어야 하므로 격리하지 않는다.
테스트가 env_path 인자나 DEFAULT_ENV_PATH 패치로 임시 .env를 직접 지정하는 경우도 그대로 동작한다.
하위 프로세스(subprocess)로 띄운 Python은 이 설정을 물려받지 않는다.
"""

import os
import re
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# tests/README.md의 DB 스모크 스위치(RUN_QDRANT_SMOKE·RUN_NEO4J_SMOKE·RUN_HYBRID_SMOKE·RUN_FINAL_V140_SMOKE 등)
SMOKE_OPT_IN_PATTERN = re.compile(r"^RUN_[A-Z0-9_]*SMOKE$")


def smoke_opt_in_enabled(environ=os.environ) -> bool:
    """실제 DB 스모크를 하나라도 켰는지 (값이 정확히 "1"인 경우만)."""
    return any(SMOKE_OPT_IN_PATTERN.match(name) and value == "1" for name, value in environ.items())


if not smoke_opt_in_enabled():
    from database import embedding as _embedding
    from database.qdrant import store as _store

    # 세션 동안 존재하지 않는 경로 → load_env_file·load_project_env는 아무것도 읽지 않고 False를 돌려준다.
    _ISOLATED_ENV_PATH = Path(tempfile.gettempdir()) / "ssok_pytest_no_dotenv" / ".env"
    _embedding.DEFAULT_ENV_PATH = _ISOLATED_ENV_PATH
    _store.DEFAULT_ENV_PATH = _ISOLATED_ENV_PATH
