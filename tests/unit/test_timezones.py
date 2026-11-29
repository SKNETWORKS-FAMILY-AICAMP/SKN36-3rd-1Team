"""공통 KST 상수: 한 곳(database/timezones.py)에서 정의하고, database가 backend를 거꾸로 import하지 않는다."""

import ast
from datetime import timedelta
from pathlib import Path

from backend.eligibility import checker
from database import full_index
from database.timezones import KST

ROOT = Path(__file__).resolve().parents[2]


def test_kst_is_utc_plus_nine_and_shared():
    assert KST.utcoffset(None) == timedelta(hours=9)
    assert checker.KST is KST
    assert full_index.KST is KST


def test_database_does_not_import_backend():
    offenders = []
    for path in (ROOT / "database").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else (
                [node.module] if isinstance(node, ast.ImportFrom) and node.module and node.level == 0 else [])
            if any(name == "backend" or name.startswith("backend.") for name in names):
                offenders.append(f"{path.relative_to(ROOT)}:{node.lineno}")
    assert offenders == []
