"""verify_handoff_package가 검증 결과를 종료 코드로 돌려주는지 확인한다 (#197).

실제 data/handoff를 읽지 않는다. 검증 함수는 가짜로 바꾼다 (sample_only).
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts import verify_handoff_package as vhp  # noqa: E402


class TestVerifyHandoffExitCode(unittest.TestCase):
    def test_failed_verification_exits_with_1(self):
        with mock.patch.object(vhp, "run_handoff_verification", return_value=False):
            self.assertEqual(vhp.main(), 1)

    def test_passed_verification_exits_with_0(self):
        with mock.patch.object(vhp, "run_handoff_verification", return_value=True):
            self.assertEqual(vhp.main(), 0)

    def test_script_entry_uses_exit_code(self):
        # `python scripts/verify_handoff_package.py`로 실행할 때 main()의 값이 종료 코드가 되는지 확인한다.
        source = Path(vhp.__file__).read_text(encoding="utf-8")
        self.assertIn("sys.exit(main())", source)


if __name__ == "__main__":
    unittest.main()
