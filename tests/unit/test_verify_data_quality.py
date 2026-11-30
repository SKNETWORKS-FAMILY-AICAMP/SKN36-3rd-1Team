"""verify_data_quality가 빈 JSONL을 통과시키지 않는지 확인한다 (#204).

정책·문서는 저장소의 정제 파일을 임시 폴더에 복사해 쓰고, 청크·관계 파일만 비운다. 저장소 파일은 바꾸지 않는다.
"""

import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts import verify_data_quality as vdq  # noqa: E402

PROCESSED = PROJECT_ROOT / "data" / "processed"
FILES = {"POLICIES_PATH": "policies.jsonl", "DOCUMENTS_PATH": "documents.jsonl", "CHUNKS_PATH": "chunks.jsonl",
         "RELATIONSHIPS_PATH": "relationships.jsonl", "GRAPH_EDGES_PATH": "graph_edges.jsonl"}


def run_with(tmp_path, monkeypatch, empty: tuple[str, ...]) -> dict:
    for name, file_name in FILES.items():
        target = tmp_path / file_name
        if file_name in empty:
            target.write_text("", encoding="utf-8")
        else:
            shutil.copyfile(PROCESSED / file_name, target)
        monkeypatch.setattr(vdq, name, target)
    monkeypatch.setattr("builtins.print", lambda *args, **kwargs: None)
    return vdq.run_verification()


def test_empty_chunk_and_relationship_files_fail_loading_check(tmp_path, monkeypatch):
    report = run_with(tmp_path, monkeypatch, empty=("chunks.jsonl", "relationships.jsonl", "graph_edges.jsonl"))
    loading = report["details"]["1_jsonl_parsing"]
    assert loading["passed"] is False
    assert loading["errors"] == ["chunks: 0 records", "relationships: 0 records", "graph_edges: 0 records"]
    assert report["summary"]["failed_checks"] >= 1


def test_tracked_files_pass_loading_check(tmp_path, monkeypatch):
    report = run_with(tmp_path, monkeypatch, empty=())
    assert report["details"]["1_jsonl_parsing"] == {"passed": True, "errors": []}
    assert all(count > 0 for count in report["metrics"].values())
