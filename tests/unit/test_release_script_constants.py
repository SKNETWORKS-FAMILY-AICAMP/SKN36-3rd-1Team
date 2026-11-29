"""릴리스 빌드 스크립트의 버전·작성자 문자열 출처 확인. 스크립트를 실행하지 않고 파일도 쓰지 않는다."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database import handoff_data as hd  # noqa: E402
from scripts import build_incremental_release_candidate as build  # noqa: E402
from scripts import seed_b2_from_r1_vectors as seed  # noqa: E402

BUILD_SOURCE = (PROJECT_ROOT / "scripts" / "build_incremental_release_candidate.py").read_text(encoding="utf-8")


def test_version_comes_from_handoff_data_constant():
    assert build.RELEASE_V140_VERSION is hd.RELEASE_V140_VERSION
    assert seed.DATASET_VERSION is hd.RELEASE_V140_VERSION
    assert hd.RELEASE_V140_VERSION == "1.4.0-candidate"        # 값은 바꾸지 않았다
    assert '"1.4.0-candidate"' not in BUILD_SOURCE


def test_new_changelog_and_manifest_use_ssok_name():
    for old in ("# LifePolicy AI — 후보 릴리스", "LifePolicy AI 데이터 아키텍처팀", "LifePolicy AI Data Engineering Team"):
        assert old not in BUILD_SOURCE
    assert '"author": "SSOK Data Engineering Team"' in BUILD_SOURCE
    assert "# SSOK — 후보 릴리스" in BUILD_SOURCE


def test_existing_release_files_are_not_regenerated():
    # 동결된 릴리스 파일은 이번 변경으로 다시 만들지 않는다(옛 이름이 그대로 남아 있어야 한다).
    release = PROJECT_ROOT / "data" / "releases" / "v1.4.0-candidate"
    assert '"author": "LifePolicy AI Data Engineering Team"' in (release / "manifest.json").read_text(encoding="utf-8")
    assert (release / "CHANGELOG.md").read_text(encoding="utf-8").startswith("# LifePolicy AI —")
