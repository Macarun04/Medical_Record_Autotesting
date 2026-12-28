import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.run_defect_injection import (  # noqa: E402
    DEFECTS,
    parse_failed_tests,
    run_cmd,
    wait_backend_ready,
)

BASELINE_DIR = ROOT / "evidence" / "defects" / "logs" / "baseline"

RELAXATIONS = [
    (
        "tests/api/test_doctor_list_api.py",
        [
            (
                '            assert len(data) > 0, "Danh sách bác sĩ Nội khoa không được rỗng"',
                '            # [BASELINE REPRO D08] Tam bo kiem tra danh sach khac rong de doi chung ket qua am',
            ),
            (
                '            assert len(data) > 0, "Danh sách bác sĩ Nội khoa (URL encoded) không được rỗng"',
                '            # [BASELINE REPRO D08] Tam bo kiem tra danh sach khac rong de doi chung ket qua am',
            ),
            (
                '            assert response.status_code == 401, f"Expected 401 Unauthorized, got {response.status_code}"',
                '            assert response.status_code in [200, 401], f"Expected 200 or 401 (baseline repro D06), got {response.status_code}"',
            ),
        ],
    ),
    (
        "tests/api/test_timeline_api.py",
        [
            (
                '            for rec in data["records"]:\n'
                '                for field in ("maCaKham", "ngayKham", "trieuChung", "chanDoan"):\n'
                '                    assert field in rec, f"Bản ghi ca khám thiếu trường bắt buộc: {field}"',
                '            # [BASELINE REPRO D09] Tam bo vong lap kiem tra 4 truong (maCaKham, ngayKham, trieuChung, chanDoan)',
            ),
        ],
    ),
]


def main() -> None:
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)
    head_sha = run_cmd(["git", "rev-parse", "--short", "HEAD"]).stdout.strip()
    run_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    print(f"=== BAT DAU TAI LAP VONG CO SO (DOI CHUNG) @ {head_sha} ({run_ts}) ===", flush=True)
    if not wait_backend_ready(60):
        raise RuntimeError("sut-backend chua san sang o cong 7053")

    test_backups: dict[Path, bytes] = {}
    backend_dirty = False
    results = []

    try:
        # 1. Tam noi 3 nhom assertion va luu ban diff de tai lap
        for rel_path, replacements in RELAXATIONS:
            full_path = ROOT / rel_path
            orig_bytes = full_path.read_bytes()
            test_backups[full_path] = orig_bytes

            orig_text = orig_bytes.decode("utf-8")
            norm_text = orig_text.replace("\r\n", "\n")
            for old, new in replacements:
                count = norm_text.count(old)
                if count != 1:
                    raise RuntimeError(f"Khong khop duy nhat (count={count}) trong {rel_path}: {old[:60]}")
                norm_text = norm_text.replace(old, new, 1)

            if "\r\n" in orig_text:
                norm_text = norm_text.replace("\n", "\r\n")
            full_path.write_text(norm_text, encoding="utf-8")

        diff_files = [rel_path for rel_path, _ in RELAXATIONS]
        diff_res = run_cmd(["git", "diff", "--", *diff_files])
        (BASELINE_DIR / "relaxed-assertions.patch").write_text(diff_res.stdout, encoding="utf-8")
        print(f"Da luu patch noi tam assertion: {BASELINE_DIR / 'relaxed-assertions.patch'}", flush=True)

        # 2. Cay lan luot D01..D12 (khong ghi de log vong 2 hay patches/)
        for d in DEFECTS:
            did = d["id"]
            rel_path = d["target_file"]
            full_path = ROOT / rel_path
            print(f"\n--- [BASELINE {did}] {d['category']} | {rel_path} ---", flush=True)

            orig_sut_bytes = full_path.read_bytes()
            orig_sut_text = orig_sut_bytes.decode("utf-8")
            norm_sut_text = orig_sut_text.replace("\r\n", "\n")

            if d["old"] not in norm_sut_text:
                raise RuntimeError(f"[{did}] Khong tim thay doan code muc tieu trong {rel_path}")

            patched_text = norm_sut_text.replace(d["old"], d["new"], 1)
            if "\r\n" in orig_sut_text:
                patched_text = patched_text.replace("\n", "\r\n")
            full_path.write_text(patched_text, encoding="utf-8")

            try:
                if d["need_rebuild_backend"]:
                    print(f"[{did}] Rebuild sut-backend...", flush=True)
                    up_res = run_cmd(["docker", "compose", "up", "-d", "--build", "--no-deps", "backend"])
                    if up_res.returncode != 0:
                        raise RuntimeError(f"Docker build loi: {up_res.stderr}")
                    if not wait_backend_ready(120):
                        raise RuntimeError("Backend khong san sang sau 120s")
                    backend_dirty = True
                else:
                    if backend_dirty:
                        print(f"[{did}] Rebuild sut-backend sach truoc test UI...", flush=True)
                        up_res = run_cmd(["docker", "compose", "up", "-d", "--build", "--no-deps", "backend"])
                        if up_res.returncode != 0:
                            raise RuntimeError(f"Docker build loi: {up_res.stderr}")
                        if not wait_backend_ready(120):
                            raise RuntimeError("Backend khong san sang sau 120s")
                        backend_dirty = False
                    time.sleep(1)

                print(f"[{did}] Chay 50 test case (tests/api + tests/e2e)...", flush=True)
                t0 = time.perf_counter()
                test_res = run_cmd([sys.executable, "-m", "pytest", "tests/api", "tests/e2e", "-v", "--tb=short"])
                duration = round(time.perf_counter() - t0, 2)

                failed_tests = parse_failed_tests(test_res.stdout)
                status_str = "CAUGHT" if failed_tests else "MISSED"

                log_content = (
                    f"=== DEFECT EXPERIMENT LOG (BASELINE REPRODUCTION - CONTROLLED): {did} ({d['category']}) ===\n"
                    f"Base Commit: {head_sha} | Run UTC: {run_ts}\n"
                    f"Note: Controlled counterfactual reproduction with relaxed assertions "
                    f"(see relaxed-assertions.patch). Not a claim of git history.\n"
                    f"Target File: {rel_path}\n"
                    f"Description: {d['description']}\n"
                    f"Duration: {duration}s | Exit Code: {test_res.returncode} | Status: {status_str}\n"
                    f"Failed Count: {len(failed_tests)} | Failed Tests: {', '.join(failed_tests) if failed_tests else 'NONE'}\n"
                    f"{'=' * 60}\n\n"
                    f"{test_res.stdout}\n{test_res.stderr}"
                )
                (BASELINE_DIR / f"{did}.log").write_text(log_content, encoding="utf-8")
                print(f"[{did}] {status_str} | {duration}s | Failed ({len(failed_tests)}): {failed_tests}", flush=True)

                results.append((did, d["category"], rel_path, status_str, len(failed_tests), failed_tests, duration))
            finally:
                full_path.write_bytes(orig_sut_bytes)
    finally:
        print("\n=== KHOI PHUC TEP TEST VA SUT-BACKEND VE NGUYEN BAN ===", flush=True)
        for full_path, orig_bytes in test_backups.items():
            full_path.write_bytes(orig_bytes)
        if backend_dirty:
            run_cmd(["docker", "compose", "up", "-d", "--build", "--no-deps", "backend"])
            wait_backend_ready(120)

    caught = sum(1 for r in results if r[3] == "CAUGHT")
    total_dur = sum(r[6] for r in results)
    summary_lines = [
        f"=== CONTROLLED BASELINE REPRODUCTION SUMMARY: {caught}/{len(results)} CAUGHT ({caught/len(results)*100:.2f}%) ===",
        f"Base Commit: {head_sha} | Run UTC: {run_ts} | Total Duration: {total_dur:.2f}s",
        "Methodology: Controlled counterfactual run on HEAD with 3 assertion groups relaxed",
        "             (see evidence/defects/logs/baseline/relaxed-assertions.patch).",
        "             Note: [200, 401] for D06 did NOT exist in git history; it is applied here",
        "             strictly to reproduce the weak-assertion failure mode.",
        "-" * 80,
    ]
    for did, cat, rel, st, fcnt, ftests, dur in results:
        detail = ", ".join(ftests) if ftests else "NONE"
        summary_lines.append(f"[{did}] ({cat}) {rel} -> {st} | failed={fcnt} | {dur:.2f}s | {detail}")

    summary_path = BASELINE_DIR / "baseline-summary.log"
    summary_path.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(summary_lines), flush=True)


if __name__ == "__main__":
    main()