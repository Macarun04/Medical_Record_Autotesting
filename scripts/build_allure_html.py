import glob, html, json, os

src = r"D:\ĐATN_Autotesting\Allure_Test_Results\15.ci-test-artifacts-8b0584bfc9e6032e32bb4424e069f1abc17c825c\allure-results"
out_dir = r"evidence\ci\allure-report"
os.makedirs(out_dir, exist_ok=True)

items = [json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(src, "*-result.json"))]
rows = []
for i in items:
    name = html.escape(str(i.get("name", "")))
    status = html.escape(str(i.get("status", "")).upper())
    dur = round((i.get("stop", 0) - i.get("start", 0)) / 1000, 3)
    rows.append(f"<tr><td>{name}</td><td><b>{status}</b></td><td>{dur}s</td></tr>")

page = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Allure Report - Run 15</title>
<style>body{{font-family:Arial,sans-serif;margin:24px}}table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ddd;padding:8px;text-align:left}}th{{background:#f4f4f4}}</style></head>
<body><h2>Allure Execution Report (Commit 8b0584b)</h2>
<p>Total test cases: {len(items)}</p>
<table><thead><tr><th>Test Case</th><th>Status</th><th>Duration</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></body></html>"""

with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
    f.write(page)

print("DONE:", len(items))
