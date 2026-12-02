"""R3D 복원 래퍼 보고서 엄격 검사 (Issue #213, Ubuntu용).

ISSUE105 R3 Runbook의 Windows PowerShell 검사 블록을 Linux에서 같은 조건으로 확인한다.
    §5.7.6 preflight 확인, §5.7.7 apply 확인, §5.7.8 verify-only 확인 + 새 번들 전용 확인 + payload 인덱스 확인
보고서를 만들거나 DB에 접속하지 않는다(읽기만). 표준 라이브러리만 쓴다.

기대값은 이 파일에 적지 않고 번들에서 읽는다.
    - 건수·Point·digest·snapshot SHA-256: <bundle>/package.json (SHA256SUMS로 무결성 확인된 파일)
    - payload 인덱스 필드 8개: <source>/database/qdrant/store.py 의 PAYLOAD_INDEX_FIELDS (AST로 읽음, import 안 함)
    - Cross-DB: 컬렉션마다 검사 항목 7개 × Point 수가 모두 PASS, MISSING·MISMATCH·NOT_TESTED 0

    python3 -I r3d_report_check.py preflight   --report 01-preflight.json --bundle <bundle> --source <source>
    python3 -I r3d_report_check.py apply       --report 02-apply.json     --bundle <bundle> --source <source> --preflight-report 01-preflight.json
    python3 -I r3d_report_check.py verify-only --report 03-verify-only.json --bundle <bundle> --source <source> [--apply-report 02-apply.json]

종료 코드 0 = 모든 검사 PASS. 하나라도 실패하면 1(어떤 검사가 실패했는지 출력). preflight는 fingerprint를 함께 출력한다.
"""

import argparse
import ast
import json
import re
import sys
from pathlib import Path

HEX64 = re.compile(r"^[0-9a-f]{64}$")
COLLECTION_KEYS = ("b2", "b3")
CROSS_DB_STATUSES = ("PASS", "MISSING", "MISMATCH", "NOT_TESTED")
EXPECTED_CROSS_DB_CHECKS = 7          # restore_final_v140_r3 Cross-DB 검사 항목 수(ISSUE105 §5.7.9: "7개 검사 × Point")


class Checker:
    def __init__(self) -> None:
        self.results: list[tuple[bool, str]] = []

    def check(self, ok: bool, label: str) -> bool:
        self.results.append((bool(ok), label))
        print(("OK  " if ok else "NG  ") + label)
        return bool(ok)

    @property
    def passed(self) -> bool:
        return bool(self.results) and all(ok for ok, _ in self.results)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def required(obj, dotted: str):
    """점 경로의 값이 있고 None·빈 문자열이 아닐 때만 돌려준다(PowerShell Get-R3Required와 같은 규칙)."""
    value = obj
    for name in dotted.split("."):
        if not isinstance(value, dict) or name not in value:
            raise KeyError(f"보고서에 필드가 없습니다: {dotted}")
        value = value[name]
    if value is None or value == "":
        raise KeyError(f"보고서 필드가 비어 있습니다: {dotted}")
    return value


def payload_index_fields(source: Path) -> tuple[str, ...]:
    tree = ast.parse((source / "database" / "qdrant" / "store.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "PAYLOAD_INDEX_FIELDS" for t in node.targets):
            return tuple(ast.literal_eval(node.value))
    raise KeyError("store.py에서 PAYLOAD_INDEX_FIELDS를 찾지 못했습니다")


def check_counts(c: Checker, counts: dict, package: dict, where: str) -> None:
    want = package["release_counts"]
    c.check(counts == want, f"{where} 건수 = package.release_counts {want}")


def check_payload_indexes(c: Checker, report: dict, path: str, names: dict[str, str], fields: tuple[str, ...]) -> None:
    for key in COLLECTION_KEYS:
        r = required(report, f"{path}.{key}")
        entries = r.get("indexes") or []
        ok = (r.get("status") == "PASS" and r.get("collection") == names[key] and len(entries) == len(fields)
              and all(e.get("field") == f and e.get("expected_type") == "keyword" and e.get("actual_type") == "keyword"
                      and e.get("exists") is True and e.get("verification_status") == "ok" for e, f in zip(entries, fields))
              and not r.get("missing_fields") and not r.get("invalid_types"))
        c.check(ok, f"{path}.{key}: 인덱스 {len(fields)}개 keyword PASS, 대상 {names[key]}")


def check_cross_db(c: Checker, collection: dict, key: str, points: int) -> int:
    cross = collection["cross_db"]
    summary = cross.get("summary") or {}
    passed = sum(item.get("PASS", 0) for item in summary.values())
    clean = all(item.get(s, 0) == 0 for item in summary.values() for s in CROSS_DB_STATUSES[1:])
    ok = (cross.get("status") == "PASS" and cross.get("all_points_read") is True and not cross.get("failures")
          and cross.get("qdrant_count") == points and len(summary) == EXPECTED_CROSS_DB_CHECKS
          and all(item.get("PASS") == points for item in summary.values()) and clean)
    c.check(ok, f"{key}: Cross-DB {len(summary)}개 검사 × {points} = PASS {passed}, 실패 0, 전체 Point 읽기")
    return passed


def check_collections(c: Checker, post: dict, package: dict, where: str) -> int:
    total = 0
    for key in COLLECTION_KEYS:
        col, pkg = post["collections"][key], package["collections"][key]
        c.check(col.get("collection") == pkg["collection"] and col.get("points") == pkg["points"],
                f"{where}.{key}: {pkg['collection']} {pkg['points']} Point")
        c.check(col.get("payload_digest") == pkg["payload_digest"] and col.get("vector_digest") == pkg["vector_digest"]
                and HEX64.match(col.get("payload_digest") or ""),
                f"{where}.{key}: payload·vector digest = package.json")
        c.check(col.get("verify_full_index_passed") is True, f"{where}.{key}: 원문 슬라이스 verify_full_index_passed")
        total += check_cross_db(c, col, f"{where}.{key}", pkg["points"])
    return total


def check_published(c: Checker, report: dict, post: dict, package: dict, physical: dict[str, str] | None,
                    *, server_aliases_after_restore: bool = True) -> None:
    """alias 공개 상태. apply 보고서의 최상위 servers는 쓰기 '직전'(빈 서버) 기록이라 alias 대조에 쓰지 않는다
    (ISSUE105 §5.7.9 보고서 표기 참고) → server_aliases_after_restore=False."""
    canonical = {key: package["collections"][key]["collection"] for key in COLLECTION_KEYS}
    temps = physical or required(post, "physical_collections")
    for key in COLLECTION_KEYS:
        c.check(re.fullmatch(re.escape(canonical[key]) + r"__tmp_[0-9a-f]{32}", temps[key] or "") is not None,
                f"{key}: 임시 컬렉션 이름 형식 {temps[key]}")
    want = {canonical[key]: temps[key] for key in COLLECTION_KEYS}
    c.check(post.get("partial_publish") is False, "partial_publish = false (부분 공개 아님)")
    c.check(post.get("aliases") == want, "복원 도구 alias 매핑 = 정식 이름 → 이번 실행 임시 컬렉션 (정확히 2개)")
    if server_aliases_after_restore:
        c.check(required(report, "servers.qdrant.aliases") == want, "래퍼 서버 조회 alias 매핑 = 위와 같음")


def run_preflight(c: Checker, report: dict, package: dict, args) -> None:
    c.check(report.get("status") == "PASS" and report.get("mode") == "preflight" and report.get("db_writes") == 0,
            f"status={report.get('status')} mode={report.get('mode')} db_writes={report.get('db_writes')}")
    c.check(required(report, "servers.state") == "empty", "servers.state = empty (빈 DB)")
    pre = required(report, "restore_preflight")
    c.check(pre.get("status") == "PREFLIGHT_PASS_NO_WRITES", f"restore_preflight.status = {pre.get('status')}")
    check_counts(c, pre.get("counts"), package, "restore_preflight")
    snaps = {key: package["collections"][key]["snapshot_sha256"] for key in COLLECTION_KEYS}
    c.check(pre.get("snapshots") == snaps, "snapshot SHA-256 = package.json")
    fingerprint = report.get("fingerprint") or ""
    c.check(HEX64.match(fingerprint) is not None, "fingerprint 형식(64자리 소문자 hex)")
    print(f"FINGERPRINT {fingerprint}")


def run_apply(c: Checker, report: dict, package: dict, args, fields) -> None:
    c.check(report.get("status") == "PASS" and report.get("mode") == "apply",
            f"status={report.get('status')} mode={report.get('mode')}")
    ra, post = required(report, "restore_apply"), required(report, "post_verify")
    c.check(ra.get("status") == "PASS" and post.get("status") == "PASS", "restore_apply·post_verify PASS")
    c.check(ra.get("embedding_calls") == 0 and post.get("embedding_calls") == 0, "임베딩 호출 0 (재임베딩 없음)")
    c.check(ra.get("all_vectors_and_protected_payload_unchanged") is True and ra.get("full_graph_properties_verified") is True,
            "벡터·보호 payload 불변, 그래프 전체 속성 검증")
    check_counts(c, ra.get("counts"), package, "restore_apply")
    check_counts(c, post.get("counts"), package, "post_verify")
    lock = report.get("run_lock") or {}
    c.check(bool(lock.get("lock_file")) and bool(lock.get("owner")), f"실행 잠금 기록 run_lock ({lock.get('lock_file')})")
    c.check(required(report, "servers.state") == "empty", "최상위 servers = 쓰기 직전 상태 empty (apply는 빈 서버에만 씀)")
    if args.preflight_report:
        pre = load_json(args.preflight_report)
        c.check(report.get("fingerprint") == pre.get("fingerprint"), "apply 보고서의 쓰기 직전 fingerprint = preflight fingerprint")
    physical = required(ra, "physical_collections")
    check_published(c, report, ra, package, physical, server_aliases_after_restore=False)
    canonical = {key: package["collections"][key]["collection"] for key in COLLECTION_KEYS}
    check_payload_indexes(c, report, "restore_apply.payload_indexes.before_alias_publish", physical, fields)
    check_payload_indexes(c, report, "restore_apply.payload_indexes.after_alias_publish", canonical, fields)
    check_payload_indexes(c, report, "post_verify.payload_indexes.verify_only", canonical, fields)
    total = check_collections(c, ra, package, "restore_apply")
    print(f"CROSS_DB_TOTAL {total}")


def run_verify_only(c: Checker, report: dict, package: dict, args, fields) -> None:
    c.check(report.get("status") == "PASS" and report.get("mode") == "verify-only" and report.get("db_writes") == 0,
            f"status={report.get('status')} mode={report.get('mode')} db_writes={report.get('db_writes')}")
    c.check(required(report, "servers.state") == "complete" and required(report, "servers.qdrant.state") == "published",
            "servers.state = complete, qdrant.state = published")
    post = required(report, "post_verify")
    c.check(post.get("status") == "PASS" and post.get("embedding_calls") == 0, "post_verify PASS, 임베딩 호출 0")
    c.check(post.get("all_vectors_and_protected_payload_unchanged") is True and post.get("full_graph_properties_verified") is True,
            "벡터·보호 payload 불변, 그래프 전체 속성 검증")
    check_counts(c, post.get("counts"), package, "post_verify")
    physical = None
    if args.apply_report:
        physical = required(load_json(args.apply_report), "restore_apply.physical_collections")
    check_published(c, report, post, package, physical)
    canonical = {key: package["collections"][key]["collection"] for key in COLLECTION_KEYS}
    check_payload_indexes(c, report, "post_verify.payload_indexes.verify_only", canonical, fields)
    total = check_collections(c, post, package, "post_verify")
    print(f"CROSS_DB_TOTAL {total}")
    print(f"FINGERPRINT {report.get('fingerprint')}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="R3D 복원 래퍼 보고서 엄격 검사 (읽기 전용)")
    parser.add_argument("mode", choices=("preflight", "apply", "verify-only"))
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True, help="압축을 푼 번들 폴더(package.json)")
    parser.add_argument("--source", type=Path, required=True, help="번들 source ZIP을 푼 소스 트리")
    parser.add_argument("--preflight-report", type=Path)
    parser.add_argument("--apply-report", type=Path)
    args = parser.parse_args(argv)
    c = Checker()
    try:
        report, package = load_json(args.report), load_json(args.bundle / "package.json")
        fields = payload_index_fields(args.source)
        if args.mode == "preflight":
            run_preflight(c, report, package, args)
        elif args.mode == "apply":
            run_apply(c, report, package, args, fields)
        else:
            run_verify_only(c, report, package, args, fields)
    except (KeyError, TypeError, ValueError, OSError) as error:
        c.check(False, f"검사 중단 ({type(error).__name__}): {error}")
    failed = [label for ok, label in c.results if not ok]
    print(f"RESULT {'PASS' if c.passed else 'FAIL'} ({len(c.results) - len(failed)}/{len(c.results)})")
    return 0 if c.passed else 1


if __name__ == "__main__":
    sys.exit(main())
