import csv
import glob
import os
import sys
import xml.etree.ElementTree as ET


def main(xml_dir: str, out_dir: str, commit_sha: str, expected_total: int | None = None) -> None:
    os.makedirs(out_dir, exist_ok=True)
    xml_files = sorted(
        glob.glob(os.path.join(xml_dir, "**", "junit-run-*.xml"), recursive=True),
        key=lambda p: int(os.path.splitext(os.path.basename(p))[0].split("-")[-1]),
    )

    if not xml_files:
        print("No junit-run-*.xml files found!", file=sys.stderr)
        sys.exit(1)

    runs_summary = []
    test_matrix = {}  # test_node -> {run_id: status}

    for path in xml_files:
        run_id = int(os.path.splitext(os.path.basename(path))[0].split("-")[-1])
        tree = ET.parse(path)
        root = tree.getroot()
        suite = root.find("testsuite") if root.tag == "testsuites" else root

        passed = failed = skipped = 0
        duration = float(suite.attrib.get("time", 0.0))

        for tc in suite.findall("testcase"):
            classname = tc.attrib.get("classname", "")
            name = tc.attrib.get("name", "")
            node = f"{classname}::{name}" if classname else name

            if tc.find("failure") is not None or tc.find("error") is not None:
                status = "FAIL"
                failed += 1
            elif tc.find("skipped") is not None:
                status = "SKIP"
                skipped += 1
            else:
                status = "PASS"
                passed += 1

            test_matrix.setdefault(node, {})[run_id] = status

        total = passed + failed + skipped
        count_ok = True if expected_total is None else (total == expected_total)
        run_status = "PASS" if (total > 0 and failed == 0 and count_ok) else "FAIL"

        runs_summary.append({
            "run_id": run_id,
            "commit_sha": commit_sha,
            "total_cases": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "duration_sec": round(duration, 2),
            "status": run_status,
        })

    # 1. Xuất bảng tổng hợp từng run
    runs_csv = os.path.join(out_dir, "runs-20-summary.csv")
    with open(runs_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["run_id", "commit_sha", "total_cases", "passed", "failed", "skipped", "duration_sec", "status"],
        )
        writer.writeheader()
        writer.writerows(runs_summary)

    # 2. Xuất bảng phân tích ổn định ở cấp test case
    run_ids = [r["run_id"] for r in runs_summary]
    run_cols = [f"run_{rid:02d}" for rid in run_ids]
    flaky_csv = os.path.join(out_dir, "flaky-20.csv")

    total_executions = 0
    total_inconsistent = 0
    missing_cells = 0

    with open(flaky_csv, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "test_case",
            "pass_count",
            "fail_count",
            "skip_count",
            "missing_count",
            "inconsistent_executions",
            "flaky_rate_pct",
            "stability",
        ] + run_cols
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for node in sorted(test_matrix.keys()):
            results = test_matrix[node]
            statuses = [results.get(rid, "MISSING") for rid in run_ids]
            p_cnt = statuses.count("PASS")
            f_cnt = statuses.count("FAIL")
            s_cnt = statuses.count("SKIP")
            m_cnt = statuses.count("MISSING")
            missing_cells += m_cnt

            executed = p_cnt + f_cnt
            # Số lượt lệch khỏi kết quả đa số (chỉ phản ánh độ dao động PASS/FAIL)
            inconsistent = min(p_cnt, f_cnt)
            rate = (inconsistent / executed * 100.0) if executed else 0.0

            if m_cnt > 0 or executed == 0:
                stability = "INCOMPLETE"
            elif f_cnt == len(run_ids):
                stability = "CONSISTENT_FAIL"
            elif p_cnt == len(run_ids):
                stability = "STABLE_PASS"
            elif inconsistent == 0 and s_cnt > 0:
                stability = "STABLE_WITH_SKIP"
            else:
                stability = "FLAKY"

            total_executions += executed
            total_inconsistent += inconsistent

            row = {
                "test_case": node,
                "pass_count": p_cnt,
                "fail_count": f_cnt,
                "skip_count": s_cnt,
                "missing_count": m_cnt,
                "inconsistent_executions": inconsistent,
                "flaky_rate_pct": f"{rate:.2f}",
                "stability": stability,
            }
            for rid, st in zip(run_ids, statuses):
                row[f"run_{rid:02d}"] = st
            writer.writerow(row)

    overall_flaky = (total_inconsistent / total_executions * 100.0) if total_executions else 0.0
    print(
        f"Total runs: {len(runs_summary)} | Total executions: {total_executions} | "
        f"Missing cells: {missing_cells} | Inconsistent: {total_inconsistent} | "
        f"Overall Flaky Rate: {overall_flaky:.2f}%"
    )


if __name__ == "__main__":
    exp = int(sys.argv[4]) if len(sys.argv) > 4 else None
    main(sys.argv[1], sys.argv[2], sys.argv[3], exp)
