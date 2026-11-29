"""루트 conftest.py의 테스트 .env 격리 확인 (가상 값만 사용, DB·LLM 호출 없음)."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import conftest  # noqa: E402
from database import embedding as em  # noqa: E402
from database.qdrant import store  # noqa: E402


@unittest.skipIf(conftest.smoke_opt_in_enabled(), "DB 스모크 opt-in 실행은 .env를 그대로 읽는다")
class TestDotenvIsolation(unittest.TestCase):
    def test_default_env_paths_do_not_point_to_project_dotenv(self):
        """회귀: 개발자 .env(저장소 밖 데이터셋 경로·실제 키)가 테스트 세션에 섞이던 문제."""
        for module in (em, store):
            with self.subTest(module=module.__name__):
                self.assertNotEqual(module.DEFAULT_ENV_PATH, PROJECT_ROOT / ".env")
                self.assertFalse(module.DEFAULT_ENV_PATH.exists())
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(em.load_env_file())
            self.assertFalse(store.load_project_env())
            self.assertNotIn("OPENAI_API_KEY", os.environ)

    def test_explicit_env_path_still_loads(self):
        """테스트가 임시 .env를 직접 지정하면 그대로 읽는다 (격리는 기본 경로만 바꾼다)."""
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {}, clear=True):
            path = Path(folder) / ".env"
            path.write_text("QDRANT_URL=http://sample-only.invalid:6333\nQDRANT_API_KEY=sample_only\n", encoding="utf-8")
            self.assertTrue(em.load_env_file(path))
            self.assertEqual(os.environ["QDRANT_URL"], "http://sample-only.invalid:6333")


class TestSmokeOptInDetection(unittest.TestCase):
    def test_only_run_smoke_switches_set_to_one_disable_isolation(self):
        on = [{"RUN_QDRANT_SMOKE": "1"}, {"RUN_NEO4J_SMOKE": "1"}, {"RUN_HYBRID_SMOKE": "1"},
              {"RUN_FINAL_V140_SMOKE": "1"}]
        off = [{}, {"RUN_QDRANT_SMOKE": "0"}, {"RUN_QDRANT_SMOKE": ""}, {"RUN_QDRANT_SMOKE": "true"},
               {"SAMPLE_RUN_SMOKE": "1"}, {"RUN_SMOKE_SAMPLE": "1"}]
        for environ in on:
            with self.subTest(environ=environ):
                self.assertTrue(conftest.smoke_opt_in_enabled(environ))
        for environ in off:
            with self.subTest(environ=environ):
                self.assertFalse(conftest.smoke_opt_in_enabled(environ))

    def test_opt_in_session_keeps_project_dotenv_path(self):
        """RUN_*_SMOKE=1 세션은 기존처럼 프로젝트 루트 .env를 접속 설정으로 읽는다 (하위 프로세스에서 확인)."""
        env = {**os.environ, "RUN_QDRANT_SMOKE": "1", "PYTHONIOENCODING": "utf-8"}
        code = ("import conftest; from database import embedding as e; from database.qdrant import store as s; "
                "from pathlib import Path; root=Path(conftest.__file__).resolve().parent; "
                "assert e.DEFAULT_ENV_PATH == root/'.env' == s.DEFAULT_ENV_PATH, (e.DEFAULT_ENV_PATH, s.DEFAULT_ENV_PATH)")
        result = subprocess.run([sys.executable, "-c", code], cwd=PROJECT_ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
