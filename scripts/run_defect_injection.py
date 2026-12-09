import sys
import csv
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFECT_DIR = ROOT / "evidence" / "defects"
PATCH_DIR = DEFECT_DIR / "patches"
LOG_DIR = DEFECT_DIR / "logs"
PATCH_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

DEFECTS = [
    {
        "id": "D01",
        "category": "Validation",
        "target_file": "sut/DATN_TestSUT/Controllers/TimelineController.cs",
        "need_rebuild_backend": True,
        "description": "Bo kiem tra thieu truong ChanDoan khi tao ca kham (POST /api/v1/records), cho phep luu ca kham rong chan doan (201).",
        "expected_behavior": "Tra ve HTTP 400 Bad Request khi thieu chanDoan.",
        "injected_behavior": "Bo dieu kien string.IsNullOrWhiteSpace(request.ChanDoan), cho phep tao ca kham thanh cong (201).",
        "expected_tcs": ["TC_API4_03"],
        "old": 'string.IsNullOrWhiteSpace(request.MaBenhNhan) ||\n                string.IsNullOrWhiteSpace(request.ChanDoan)) // Đã thêm chặn lỗi trống Chẩn đoán',
        "new": 'string.IsNullOrWhiteSpace(request.MaBenhNhan)) // [DEFECT D01] Bo kiem tra thieu ChanDoan',
    },
    {
        "id": "D02",
        "category": "Validation",
        "target_file": "sut/DATN_TestSUT/Controllers/TimelineController.cs",
        "need_rebuild_backend": True,
        "description": "Vo hieu hoa kiem tra do dai toi da 2000 ky tu cua TrieuChung khi tao ca kham (POST /api/v1/records).",
        "expected_behavior": "Tra ve HTTP 400 Bad Request khi TrieuChung > 2000 ky tu.",
        "injected_behavior": "Bo gioi han 2000 ky tu, cho phep chuoi 2001 ky tu luu vao DB (201).",
        "expected_tcs": ["TC_API4_04"],
        "old": 'if (!string.IsNullOrEmpty(request.TrieuChung) && request.TrieuChung.Length > 2000)',
        "new": 'if (false && !string.IsNullOrEmpty(request.TrieuChung) && request.TrieuChung.Length > 2000) // [DEFECT D02]',
    },
    {
        "id": "D03",
        "category": "Validation",
        "target_file": "sut/DATN_TestSUT/Controllers/PatientsController.cs",
        "need_rebuild_backend": True,
        "description": "Bo kiem tra trung lap so CCCD khi tao ho so benh nhan moi (POST /api/v1/patients).",
        "expected_behavior": "Tra ve HTTP 409 Conflict khi trung so CCCD.",
        "injected_behavior": "Dat isExist = false, cho phep tao trung so CCCD (201).",
        "expected_tcs": ["TC_API5_02"],
        "old": 'bool isExist = _context.Patients.Any(p => p.SoCCCD == request.SoCCCD);',
        "new": 'bool isExist = false; // [DEFECT D03] Bo kiem tra trung CCCD',
    },
    {
        "id": "D04",
        "category": "RBAC",
        "target_file": "sut/DATN_TestSUT/Controllers/TimelineController.cs",
        "need_rebuild_backend": True,
        "description": "Bo kiem tra phan quyen vai tro o POST /api/v1/records, cho phep Benh nhan tao ca kham.",
        "expected_behavior": "Tra ve HTTP 403 Forbidden khi dung token Benh nhan.",
        "injected_behavior": "Vo hieu hoa kiem tra token Benh nhan, cho phep tao ca kham (201).",
        "expected_tcs": ["TC_API4_05"],
        "old": 'if (token.ToLower().Contains("patient") || token.Contains("BN_"))',
        "new": 'if (false && (token.ToLower().Contains("patient") || token.Contains("BN_"))) // [DEFECT D04]',
    },
    {
        "id": "D05",
        "category": "RBAC",
        "target_file": "sut/DATN_TestSUT/Controllers/PatientsController.cs",
        "need_rebuild_backend": True,
        "description": "Bo chan phan quyen RBAC o GET /api/v1/patients, lam ro ri danh sach benh nhan cho tai khoan Benh nhan.",
        "expected_behavior": "Tra ve HTTP 403 Forbidden khi Benh nhan goi GET /api/v1/patients.",
        "injected_behavior": "Vo hieu hoa kiem tra token.Contains(\"Patient_\"), tra ve HTTP 200 danh sach toan vien.",
        "expected_tcs": ["TC_API8_04"],
        "old": 'if (token.Contains("Patient_"))',
        "new": 'if (false && token.Contains("Patient_")) // [DEFECT D05]',
    },
    {
        "id": "D06",
        "category": "RBAC",
        "target_file": "sut/DATN_TestSUT/Controllers/DoctorsController.cs",
        "need_rebuild_backend": True,
        "description": "Bo qua kiem tra Authorization header o GET /api/v1/doctors, cho phep truy cap khong can Token.",
        "expected_behavior": "Tra ve HTTP 401 Unauthorized khi thieu Authorization header.",
        "injected_behavior": "Bo khoi kiem tra ContainsKey(\"Authorization\"), tra ve HTTP 200 danh sach bac si.",
        "expected_tcs": ["TC_API6_05"],
        "old": 'if (!Request.Headers.ContainsKey("Authorization"))\n            {\n                return Unauthorized(new { message = "Bạn chưa đăng nhập hoặc thiếu Token xác thực" });\n            }\n\n            var token = Request.Headers["Authorization"].ToString();\n            if (string.IsNullOrWhiteSpace(token) || !token.StartsWith("Bearer "))\n            {\n                return Unauthorized(new { message = "Định dạng Token không hợp lệ" });\n            }',
        "new": '// [DEFECT D06] Bo qua toan bo kiem tra Authorization header va Bearer token\n            if (false)\n            {\n                return Unauthorized(new { message = "Bạn chưa đăng nhập hoặc thiếu Token xác thực" });\n            }',
    },
    {
        "id": "D07",
        "category": "API/Schema",
        "target_file": "sut/DATN_TestSUT/Controllers/AuthController.cs",
        "need_rebuild_backend": True,
        "description": "Doi ma trang thai HTTP khi dang nhap sai mat khau tu 401 Unauthorized thanh 200 OK.",
        "expected_behavior": "Tra ve HTTP 401 Unauthorized khi sai tai khoan hoac mat khau.",
        "injected_behavior": "Tra ve HTTP 200 OK thay vi 401 khi user == null.",
        "expected_tcs": ["TC_API1_03", "TC_UI_03"],
        "old": 'if (user == null)\n            {\n                return Unauthorized(new { message = "Sai tài khoản hoặc mật khẩu" });\n            }',
        "new": 'if (user == null)\n            {\n                return Ok(new { message = "Sai tài khoản hoặc mật khẩu" }); // [DEFECT D07]\n            }',
    },
    {
        "id": "D08",
        "category": "API/Schema",
        "target_file": "sut/DATN_TestSUT/Controllers/DoctorsController.cs",
        "need_rebuild_backend": True,
        "description": "Loc chuyen khoa xu ly sai dau tieng Viet (chuyen ky tu co dau thanh khong dau), khien truy van ?chuyenKhoa=Noi khoa tra ve mang rong [].",
        "expected_behavior": "Loc ?chuyenKhoa=Noi khoa tra ve danh sach bac si chuyen khoa tuong ung.",
        "injected_behavior": "Thay the ky tu co dau chuyenKhoa.Replace(\"ộ\", \"o\"), khien SQL Server (Accent-Sensitive) tra ve mang rong [].",
        "expected_tcs": ["TC_API6_02", "TC_API6_04"],
        "old": 'query = query.Where(d => d.ChuyenKhoa != null && d.ChuyenKhoa.ToLower() == chuyenKhoa.ToLower());',
        "new": 'query = query.Where(d => d.ChuyenKhoa != null && d.ChuyenKhoa.ToLower() == chuyenKhoa.Replace("ộ", "o").ToLower()); // [DEFECT D08]',
    },
    {
        "id": "D09",
        "category": "API/Schema",
        "target_file": "sut/DATN_TestSUT/Controllers/TimelineController.cs",
        "need_rebuild_backend": True,
        "description": "Xoa truong bat buoc chanDoan khoi schema JSON response cua GET /api/v1/patients/{maBenhNhan}/record.",
        "expected_behavior": "Moi phan tu trong mang records co day du truong chanDoan.",
        "injected_behavior": "Loai bo thuoc tinh chanDoan khoi object tra ve cua API timeline.",
        "expected_tcs": ["TC_API3_01", "TC_UI_07"],
        "old": 'trieuChung = m.TrieuChung ?? "",\n                        chanDoan = m.ChanDoan ?? "",\n                        ghiChuDonThuoc = m.GhiChuDonThuoc ?? ""',
        "new": 'trieuChung = m.TrieuChung ?? "",\n                        // [DEFECT D09] Bo truong chanDoan khoi schema response\n                        ghiChuDonThuoc = m.GhiChuDonThuoc ?? ""',
    },
    {
        "id": "D10",
        "category": "UI Flow",
        "target_file": "sut/SUT_FrontEnd/login.html",
        "need_rebuild_backend": False,
        "description": "Xoa thuoc tinh HTML5 required tren input #username va #password o man hinh login.html, khong chan submit form bo trong.",
        "expected_behavior": "Kich hoat HTML5 validation tooltip va chan submit khi de trong truong.",
        "injected_behavior": "Bo required khoi #username va #password, cho phep gui request dang nhap rong len API.",
        "expected_tcs": ["TC_UI_04"],
        "old": '<input type="text" id="username" placeholder="Nhập tên đăng nhập..." required>\n            </div>\n            <div class="form-group">\n                <label for="password">Mật khẩu</label>\n                <input type="password" id="password" placeholder="Nhập mật khẩu..." required>',
        "new": '<input type="text" id="username" placeholder="Nhập tên đăng nhập...">\n            </div>\n            <div class="form-group">\n                <label for="password">Mật khẩu</label>\n                <input type="password" id="password" placeholder="Nhập mật khẩu...">',
    },
    {
        "id": "D11",
        "category": "UI Flow",
        "target_file": "sut/SUT_FrontEnd/search.html",
        "need_rebuild_backend": False,
        "description": "Vo hieu hoa lenh hien thi the ket qua #patientCard sau khi tra cuu CCCD hop le tren search.html.",
        "expected_behavior": "Hien thi #patientCard voi day du thong tin benh nhan.",
        "injected_behavior": "Khong doi display cua #patientCard thanh block sau khi nhan HTTP 200.",
        "expected_tcs": ["TC_UI_05"],
        "old": "document.getElementById('patientCard').style.display = 'block';",
        "new": "// [DEFECT D11] document.getElementById('patientCard').style.display = 'block';",
    },
    {
        "id": "D12",
        "category": "UI Flow",
        "target_file": "sut/SUT_FrontEnd/timeline.html",
        "need_rebuild_backend": False,
        "description": "Bo loi goi fetchTimeline() sau khi them ca kham moi thanh cong (201) tren timeline.html, khong cap nhat ngay giao dien.",
        "expected_behavior": "Cap nhat ngay danh sach ca kham tren giao dien Timeline sau khi luu.",
        "injected_behavior": "Dong modal nhung khong tai lai danh sach ca kham moi.",
        "expected_tcs": ["TC_UI_09"],
        "old": "alert('Thêm ca khám thành công!');\n                    closeModal();\n                    fetchTimeline();",
        "new": "alert('Thêm ca khám thành công!');\n                    closeModal();\n                    // [DEFECT D12] fetchTimeline();",
    },
]


def run_cmd(cmd, capture=True):
    return subprocess.run(
        cmd,
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=capture,
    )


def wait_backend_ready(timeout=120):
    import socket
    deadline = time.time() + timeout
    while time.time() < deadline:
        ps = run_cmd(["docker", "ps", "--filter", "name=sut-backend", "--format", "{{.Status}}"])
        if "Up" in ps.stdout:
            try:
                with socket.create_connection(("127.0.0.1", 7053), timeout=2):
                    time.sleep(2)
                    return True
            except OSError:
                pass
        time.sleep(2)
    return False


def restore_file(rel_path: str):
    run_cmd(["git", "checkout", "--", rel_path])


def parse_failed_tests(pytest_output: str):
    failed = []
    for line in pytest_output.splitlines():
        m = re.match(r"^FAILED\s+([^\s]+)", line.strip())
        if m:
            nodeid = m.group(1)
            short_name = nodeid.split("::")[-1]
            failed.append(short_name)
    return failed


def main():
    print("=== BAT DAU THI NGHIEM CAY 12 DEFECT (MUC 06) ===")
    results = []
    backend_dirty = False

    for d in DEFECTS:
        did = d["id"]
        rel_path = d["target_file"]
        full_path = ROOT / rel_path
        print(f"\n--- [{did}] {d['category']} | {rel_path} ---")

        restore_file(rel_path)
        original_text = full_path.read_text(encoding="utf-8")
        normalized_text = original_text.replace("\r\n", "\n")

        if d["old"] not in normalized_text:
            raise RuntimeError(f"[{did}] Khong tim thay doan code muc tieu trong {rel_path}")

        patched_text = normalized_text.replace(d["old"], d["new"], 1)
        if "\r\n" in original_text:
            patched_text = patched_text.replace("\n", "\r\n")
        full_path.write_text(patched_text, encoding="utf-8")

        # Luu git diff patch
        diff_res = run_cmd(["git", "diff", "--", rel_path])
        patch_file = PATCH_DIR / f"{did}.patch"
        patch_file.write_text(diff_res.stdout, encoding="utf-8")

        try:
            if d["need_rebuild_backend"]:
                print(f"[{did}] Dang rebuild container sut-backend...")
                up_res = run_cmd(["docker", "compose", "up", "-d", "--build", "--no-deps", "backend"])
                if up_res.returncode != 0:
                    raise RuntimeError(f"Docker build loi: {up_res.stderr}")
                if not wait_backend_ready(120):
                    raise RuntimeError("Backend khong san sang sau 120s")
                backend_dirty = True
            else:
                if backend_dirty:
                    print(f"[{did}] Khoi phuc container sut-backend ve ban sach truoc khi chay test UI...")
                    up_res = run_cmd(["docker", "compose", "up", "-d", "--build", "--no-deps", "backend"])
                    if up_res.returncode != 0:
                        raise RuntimeError(f"Docker build loi: {up_res.stderr}")
                    if not wait_backend_ready(120):
                        raise RuntimeError("Backend khong san sang sau 120s")
                    backend_dirty = False
                time.sleep(1)

            print(f"[{did}] Dang chay bo 50 test case (pytest -v --tb=short)...")
            t0 = time.perf_counter()
            test_res = run_cmd([sys.executable, "-m", "pytest", "tests", "-v", "--tb=short"])
            duration = round(time.perf_counter() - t0, 2)

            log_file = LOG_DIR / f"{did}.log"
            log_content = (
                f"=== DEFECT EXPERIMENT LOG: {did} ({d['category']}) ===\n"
                f"Target File: {rel_path}\n"
                f"Description: {d['description']}\n"
                f"Expected Catching Test Cases: {', '.join(d['expected_tcs'])}\n"
                f"Duration: {duration}s | Exit Code: {test_res.returncode}\n"
                f"{'=' * 60}\n\n"
                f"{test_res.stdout}\n{test_res.stderr}"
            )
            log_file.write_text(log_content, encoding="utf-8")

            failed_tests = parse_failed_tests(test_res.stdout)
            detected = len(failed_tests) > 0
            status_str = "CAUGHT" if detected else "MISSED"
            print(f"[{did}] Ket qua: {status_str} | Failed ({len(failed_tests)}): {failed_tests}")

            results.append({
                "defect_id": did,
                "category": d["category"],
                "target_file": rel_path,
                "description": d["description"],
                "expected_tcs": "; ".join(d["expected_tcs"]),
                "actual_failed_tcs": "; ".join(failed_tests) if failed_tests else "NONE",
                "failed_count": len(failed_tests),
                "detected": "YES" if detected else "NO",
                "duration_sec": f"{duration:.2f}",
                "patch_file": f"evidence/defects/patches/{did}.patch",
                "log_file": f"evidence/defects/logs/{did}.log",
            })
        finally:
            print(f"[{did}] Khoi phuc {rel_path}...")
            restore_file(rel_path)

    # Khoi phuc lai sut-backend sach sau cung
    print("\n=== KHOI PHUC SUT-BACKEND VE TRANG THAI SACH ===")
    run_cmd(["docker", "compose", "up", "-d", "--build", "--no-deps", "backend"])
    wait_backend_ready(120)

    # Xuat defect-matrix.csv
    matrix_csv = DEFECT_DIR / "defect-matrix.csv"
    fieldnames = [
        "defect_id", "category", "target_file", "description",
        "expected_tcs", "actual_failed_tcs", "failed_count",
        "detected", "duration_sec", "patch_file", "log_file"
    ]
    with matrix_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    caught_count = sum(1 for r in results if r["detected"] == "YES")
    missed_list = [r for r in results if r["detected"] == "NO"]
    rate = (caught_count / len(results)) * 100.0

    # Xuat defect-summary.md
    summary_md = DEFECT_DIR / "defect-summary.md"
    lines = [
        "# Bao cao Thi nghiem Cay 12 Defect & Do Kha nang Phat hien Loi (Muc 06)\n",
        f"- **Tong so defect khoa truoc khi chay:** `{len(results)}` (chia deu 4 nhom: Validation, RBAC, API/Schema, UI Flow — moi nhom 3 ca)",
        f"- **So defect bo test tu dong phat hien duoc:** `{caught_count} / {len(results)}`",
        f"- **Ty le phat hien loi (Defect Detection Rate):** **`{rate:.2f}%`** (`{caught_count} / 12 x 100%`)",
        f"- **So defect bi sot:** `{len(missed_list)}` ({', '.join(m['defect_id'] for m in missed_list) if missed_list else 'Khong co'})\n",
        "## Ma tran ket qua 12 Defect\n",
        "| Ma | Nhom | Tep SUT | Test ky vong | Test thuc te bat duoc | Trang thai | Patch | Log |",
        "| :-: | :--- | :--- | :--- | :--- | :-: | :--- | :--- |",
    ]
    for r in results:
        lines.append(
            f"| **{r['defect_id']}** | {r['category']} | `{r['target_file']}` | `{r['expected_tcs']}` | `{r['actual_failed_tcs']}` | **{r['detected']}** | `{r['patch_file']}` | `{r['log_file']}` |"
        )
    summary_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n" + "=" * 60)
    print(f"HOAN TAT THI NGHIEM: Phat hien {caught_count}/12 defect ({rate:.2f}%)")
    print(f"Da xuat: {matrix_csv}")
    print(f"Da xuat: {summary_md}")
    print("=" * 60)


if __name__ == "__main__":
    main()


