"""R3D 복원 번들 ZIP 안전 압축 해제 (Issue #213, Ubuntu용).

ISSUE105 R3 Runbook §5.7.3(Windows PowerShell `Expand-R3ZipSafely` + SHA256SUMS 대조)과 같은 조건을 Linux에서 지킨다.
복원 자체(preflight·apply·verify-only)는 하지 않는다 — 번들 안의 scripts/restore_r3_isolated.py가 한다.
표준 라이브러리만 쓴다(Ubuntu 기본 python3로 실행, `-I` 격리 모드 권장).

    python3 -I r3d_bundle_extract.py --zip <번들.zip> --expect-sha256 <64자리> --dest <새 폴더>

결과
    <dest>/bundle/   번들 파일 7개(평평한 구조, SHA256SUMS와 정확히 일치)
    <dest>/source/   bundle/source-<sha12>.zip을 푼 소스 트리(복원 래퍼 --repo로 쓴다)

중단 조건(하나라도 걸리면 종료 코드 1, 만든 폴더는 지우지 않고 그대로 둔다 — 원인 확인용, 자동 재시도 없음)
    - ZIP SHA-256이 --expect-sha256과 다름
    - --dest가 이미 있음(덮어쓰기 금지)
    - ZIP 항목: 빈 이름, 절대 경로, 역슬래시, 드라이브(':'), '.'·'..'·빈 경로 조각, 심볼릭 링크, 일반 파일·폴더가 아닌 항목,
      암호화 항목, 대소문자 무시 중복 이름, 번들 ZIP의 하위 경로(평평하지 않음), 압축 해제 총량 상한 초과
    - 번들의 SHA256SUMS 목록이 실제 파일(SHA256SUMS 제외)과 정확히 같지 않거나 해시가 다름
    - source ZIP이 번들에 없거나, 풀린 소스 트리에 복원 래퍼가 없음
"""

import argparse
import hashlib
import json
import re
import stat
import sys
import zipfile
from pathlib import Path

SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")
SOURCE_ARCHIVE = re.compile(r"^source-[0-9a-f]{12}\.zip$")
WRAPPER = Path("scripts") / "restore_r3_isolated.py"
DEFAULT_MAX_TOTAL_BYTES = 1 << 30      # 1 GiB. 현재 번들은 약 39MB(압축)·스냅샷 2개 약 33MB라 충분히 넉넉하다
CHUNK = 1 << 20


class ExtractError(Exception):
    """중단 사유. 메시지에는 경로·이름만 담는다."""


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def check_entries(archive: zipfile.ZipFile, *, flat_only: bool, max_total_bytes: int) -> list[zipfile.ZipInfo]:
    """풀기 전에 모든 항목을 검사한다. 하나라도 위험하면 아무것도 풀지 않는다."""
    seen: set[str] = set()
    total = 0
    entries = archive.infolist()
    for info in entries:
        name = info.filename
        if not name or name.startswith("/") or "\\" in name or ":" in name:
            raise ExtractError(f"허용하지 않는 경로: {name!r}")
        parts = name.rstrip("/").split("/")
        if any(part in ("", ".", "..") for part in parts):
            raise ExtractError(f"경로 탈출·빈 경로 조각: {name!r}")
        if flat_only and (len(parts) != 1 or info.is_dir()):
            raise ExtractError(f"번들 ZIP에 하위 경로 항목: {name!r}")
        mode = info.external_attr >> 16
        if stat.S_ISLNK(mode):
            raise ExtractError(f"심볼릭 링크: {name!r}")
        if mode and not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
            raise ExtractError(f"일반 파일·폴더가 아닌 항목: {name!r}")
        if info.flag_bits & 0x1:
            raise ExtractError(f"암호화 항목: {name!r}")
        key = name.rstrip("/").lower()
        if key in seen:
            raise ExtractError(f"중복 이름(대소문자 무시): {name!r}")
        seen.add(key)
        total += info.file_size
        if total > max_total_bytes:
            raise ExtractError(f"압축 해제 총량이 상한({max_total_bytes} bytes)을 넘음")
    return entries


def extract(zip_path: Path, dest: Path, *, flat_only: bool, max_total_bytes: int) -> int:
    """검사를 통과한 ZIP을 새 폴더(dest)에만 푼다. 기존 파일은 덮어쓰지 않는다(open 'xb')."""
    with zipfile.ZipFile(zip_path) as archive:
        entries = check_entries(archive, flat_only=flat_only, max_total_bytes=max_total_bytes)
        dest.mkdir(mode=0o755)                       # 이미 있으면 FileExistsError → 중단
        root = dest.resolve()
        written = 0
        for info in entries:
            target = (root / info.filename).resolve()
            if target != root and not target.is_relative_to(root):
                raise ExtractError(f"경로 탈출: {info.filename!r}")
            if info.is_dir():
                target.mkdir(mode=0o755, parents=True, exist_ok=True)
                continue
            target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            remaining = info.file_size
            with archive.open(info) as source, target.open("xb") as output:
                while block := source.read(CHUNK):
                    remaining -= len(block)
                    if remaining < 0:                # 헤더에 적힌 크기보다 많이 풀리면 중단(크기 위조)
                        raise ExtractError(f"선언 크기 초과: {info.filename!r}")
                    output.write(block)
            target.chmod(0o644)
            written += 1
        return written


def verify_sha256sums(bundle: Path) -> dict[str, str]:
    """SHA256SUMS 목록 = 실제 파일 목록(SHA256SUMS 제외)이고 해시가 모두 같아야 한다."""
    sums: dict[str, str] = {}
    for line in (bundle / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, name = line.split(None, 1)
        name = name.strip().lstrip("*")
        if name in sums or not SHA256_HEX.match(expected.lower()):
            raise ExtractError(f"SHA256SUMS 형식 오류: {name!r}")
        sums[name] = expected.lower()
    actual = sorted(path.name for path in bundle.iterdir() if path.is_file() and path.name != "SHA256SUMS")
    if sorted(sums) != actual:
        raise ExtractError(f"SHA256SUMS 목록과 실제 파일이 다름: 목록 {sorted(sums)} / 실제 {actual}")
    for name, expected in sums.items():
        if file_sha256(bundle / name) != expected:
            raise ExtractError(f"체크섬 불일치: {name}")
    return sums


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="R3D 번들 ZIP 안전 압축 해제 (복원은 하지 않음)")
    parser.add_argument("--zip", type=Path, required=True)
    parser.add_argument("--expect-sha256", required=True, help="Runbook에 기록된 번들 ZIP SHA-256 (소문자 64자리)")
    parser.add_argument("--dest", type=Path, required=True, help="아직 없는 새 폴더")
    parser.add_argument("--max-total-bytes", type=int, default=DEFAULT_MAX_TOTAL_BYTES)
    args = parser.parse_args(argv)
    result: dict = {"status": "FAILED", "zip": str(args.zip), "dest": str(args.dest)}
    try:
        expected = args.expect_sha256.strip().lower()
        if not SHA256_HEX.match(expected):
            raise ExtractError("--expect-sha256 형식 오류(소문자 64자리)")
        if args.dest.exists():
            raise ExtractError(f"이미 있음(덮어쓰기 금지, 새 이름 사용): {args.dest}")
        actual = file_sha256(args.zip)
        if actual != expected:
            raise ExtractError(f"번들 ZIP SHA-256 불일치: {actual}")
        args.dest.mkdir(mode=0o755, parents=False)
        bundle, source = args.dest / "bundle", args.dest / "source"
        bundle_files = extract(args.zip, bundle, flat_only=True, max_total_bytes=args.max_total_bytes)
        sums = verify_sha256sums(bundle)
        archives = [name for name in sums if SOURCE_ARCHIVE.match(name)]
        if len(archives) != 1:
            raise ExtractError(f"source ZIP이 정확히 1개가 아님: {archives}")
        source_files = extract(bundle / archives[0], source, flat_only=False, max_total_bytes=args.max_total_bytes)
        if not (source / WRAPPER).is_file():
            raise ExtractError(f"소스 트리에 복원 래퍼가 없음: {WRAPPER}")
        if (source / ".env").exists():
            raise ExtractError("소스 트리에 .env가 있음(비밀 파일이 섞인 번들)")
        result = {"status": "PASS", "zip_sha256": actual, "bundle_dir": str(bundle.resolve()),
                  "source_dir": str(source.resolve()), "bundle_files": bundle_files, "sha256sums_entries": len(sums),
                  "source_archive": archives[0], "source_files": source_files}
    except (ExtractError, OSError, zipfile.BadZipFile, ValueError) as error:
        result["error_type"] = type(error).__name__
        result["reason"] = str(error)
        result["action"] = "재실행하지 않는다. 만든 폴더는 지우지 않고 원인을 확인한 뒤 새 폴더 이름으로 다시 시작한다."
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
