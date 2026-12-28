import argparse
import html
import json
from collections import Counter
from pathlib import Path


def detect_group(full_name: str) -> str:
    if ".api." in full_name:
        return "API"
    if ".e2e." in full_name:
        return "E2E"
    if ".regression." in full_name:
        return "Regression"
    return "Other"


def build_report(results_dir: Path, out_file: Path, run_label: str, commit_sha: str, note: str) -> None:
    files = sorted(results_dir.glob("*-result.json"))
    if not files:
        raise SystemExit(f"Khong tim thay tep *-result.json trong: {results_dir}")

    group_order = {"API": 0, "E2E": 1, "Regression": 2, "Other": 3}
    rows = []
    status_counts: Counter[str] = Counter()
    group_counts: Counter[str] = Counter()
    total_duration = 0.0

    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        name = str(data.get("name", path.stem))
        full_name = str(data.get("fullName", ""))
        status = str(data.get("status", "unknown")).lower()
        start = data.get("start") or 0
        stop = data.get("stop") or 0
        duration = max(0, stop - start) / 1000.0
        group = detect_group(full_name)

        status_counts[status] += 1
        group_counts[group] += 1
        total_duration += duration
        rows.append(
            {
                "group": group,
                "name": name,
                "full_name": full_name,
                "status": status.upper(),
                "duration": duration,
            }
        )

    rows.sort(key=lambda r: (group_order.get(r["group"], 9), r["full_name"], r["name"]))

    status_badge_color = {
        "PASSED": "#1a7f37",
        "FAILED": "#cf222e",
        "BROKEN": "#9a6700",
        "SKIPPED": "#57606a",
    }

    tbody_lines = []
    for idx, r in enumerate(rows, start=1):
        color = status_badge_color.get(r["status"], "#24292f")
        tbody_lines.append(
            "<tr>"
            f"<td>{idx}</td>"
            f"<td>{html.escape(r['group'])}</td>"
            f"<td>{html.escape(r['name'])}"
            f"<div class=\"fn\">{html.escape(r['full_name'])}</div></td>"
            f"<td><b style=\"color:{color}\">{html.escape(r['status'])}</b></td>"
            f"<td class=\"num\">{r['duration']:.3f}s</td>"
            "</tr>"
        )

    title = f"Allure Execution Summary - {run_label} ({commit_sha})"
    note_html = f"<p class=\"note\">{html.escape(note)}</p>" if note else ""

    doc = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 24px; color: #1f2328; line-height: 1.4; }}
  h2 {{ margin-bottom: 6px; }}
  .meta {{ margin: 0 0 12px 0; color: #57606a; font-size: 14px; }}
  .note {{ margin: 0 0 16px 0; padding: 10px 12px; background: #f6f8fa; border-left: 3px solid #0969da; font-size: 13px; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
  th, td {{ border: 1px solid #d0d7de; padding: 8px 10px; text-align: left; vertical-align: top; }}
  th {{ background: #f6f8fa; }}
  .fn {{ color: #656d76; font-size: 12px; font-family: Consolas, monospace; margin-top: 2px; }}
  .num {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
</style>
</head>
<body>
<h2>{html.escape(title)}</h2>
<p class="meta">
  Total: <b>{len(rows)}</b> |
  Passed: <b>{status_counts.get('passed', 0)}</b> |
  Failed: <b>{status_counts.get('failed', 0)}</b> |
  Broken: <b>{status_counts.get('broken', 0)}</b> |
  Skipped: <b>{status_counts.get('skipped', 0)}</b> |
  Breakdown: API {group_counts.get('API', 0)} / E2E {group_counts.get('E2E', 0)} / Regression {group_counts.get('Regression', 0)} |
  Sum test durations: <b>{total_duration:.2f}s</b>
</p>
{note_html}
<table>
  <thead>
    <tr><th>#</th><th>Group</th><th>Test Case</th><th>Status</th><th class="num">Duration</th></tr>
  </thead>
  <tbody>
    {"".join(tbody_lines)}
  </tbody>
</table>
</body>
</html>
"""
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", encoding="utf-8", newline="\n") as f:
        f.write(doc)

    print(
        f"Generated {out_file} | Total: {len(rows)} | "
        f"Passed: {status_counts.get('passed', 0)} | Failed: {status_counts.get('failed', 0)} | "
        f"Skipped: {status_counts.get('skipped', 0)} | "
        f"API/E2E/Regression: {group_counts.get('API', 0)}/{group_counts.get('E2E', 0)}/{group_counts.get('Regression', 0)} | "
        f"Sum duration: {total_duration:.2f}s"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build static HTML summary from Allure *-result.json files.")
    parser.add_argument("--results-dir", required=True, type=Path, help="Path to allure-results directory")
    parser.add_argument("--out", required=True, type=Path, help="Output HTML file path")
    parser.add_argument("--run-label", default="CI Run", help="Run label for header")
    parser.add_argument("--commit", default="unknown", help="Commit SHA for header")
    parser.add_argument("--note", default="", help="Optional footnote shown under metadata")
    args = parser.parse_args()
    build_report(args.results_dir, args.out, args.run_label, args.commit, args.note)


if __name__ == "__main__":
    main()