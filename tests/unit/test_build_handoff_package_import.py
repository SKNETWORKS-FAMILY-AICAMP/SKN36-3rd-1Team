"""scripts/build_handoff_package.py는 import만으로 data/handoff를 쓰지 않는다.

스크립트를 임시 폴더(<tmp>/scripts/)에 복사해서 import한다. BASE_DIR가 __file__ 기준이라 가드가 깨져도
저장소의 data/handoff가 아니라 임시 폴더 아래만 건드린다 (sample_only).
"""

import ast
import hashlib
import importlib.util
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = PROJECT_ROOT / "scripts" / "build_handoff_package.py"
HANDOFF_DIR = PROJECT_ROOT / "data" / "handoff"

# 모듈 최상단에 있어도 아무것도 쓰지 않는 구문
SIDE_EFFECT_FREE = (ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign, ast.FunctionDef, ast.ClassDef)


def snapshot(directory: Path) -> dict:
    if not directory.exists():
        return {}
    return {str(p.relative_to(directory)): (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest())
            for p in sorted(directory.rglob("*")) if p.is_file()}


class TestBuildHandoffPackageImport(unittest.TestCase):
    def test_import_writes_nothing(self):
        # Windows CI에서는 임시 폴더가 8.3 짧은 이름(RUNNER~1)으로 나오고 스크립트는 resolve()한 긴 이름을 쓴다.
        # 같은 폴더를 같은 표기로 비교하도록 resolve()로 맞춘다.
        tmp = Path(tempfile.mkdtemp(prefix="handoff_import_")).resolve()
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "scripts").mkdir()
        copied = tmp / "scripts" / "build_handoff_package.py"
        shutil.copy2(SCRIPT, copied)
        before_repo = snapshot(HANDOFF_DIR)

        spec = importlib.util.spec_from_file_location("build_handoff_package_import_test", copied)
        module = importlib.util.module_from_spec(spec)
        sys.modules.pop(spec.name, None)
        spec.loader.exec_module(module)

        self.assertTrue(callable(module.main))
        self.assertEqual(module.HANDOFF_DIR, tmp / "data" / "handoff")
        self.assertEqual(sorted(p.name for p in tmp.iterdir()), ["scripts"])   # data/ 폴더도 만들지 않는다
        self.assertEqual(snapshot(HANDOFF_DIR), before_repo)

    def test_top_level_has_only_definitions_and_main_guard(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        body = tree.body
        if isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            body = body[1:]                                   # 모듈 설명 문자열
        *definitions, guard = body
        for node in definitions:
            self.assertIsInstance(node, SIDE_EFFECT_FREE, ast.dump(node)[:120])
            if isinstance(node, ast.Assign):                  # 경로 상수 계산만 허용(호출은 Path()·resolve() 정도)
                calls = {n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
                         for n in ast.walk(node.value) if isinstance(n, ast.Call)}
                self.assertLessEqual(calls, {"Path", "resolve"}, ast.dump(node)[:120])
        self.assertIsInstance(guard, ast.If)
        self.assertEqual(ast.unparse(guard.test), "__name__ == '__main__'")
        self.assertEqual(ast.unparse(guard.body[0]), "main()")


if __name__ == "__main__":
    unittest.main()
