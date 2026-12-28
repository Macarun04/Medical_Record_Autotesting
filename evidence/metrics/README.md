# Báo cáo Kết quả Đo lường Mốc 04: Độ bao phủ nhánh (Branch Coverage) và Độ ổn định (Flaky Rate)

## 1. Giao thức đo lường (Measurement Protocol)
- **Phạm vi kiểm thử:**
  - Độ bao phủ (CI #27, `306fc59`): 60 test case (40 API + 10 E2E + 10 RBAC/JWT regression).
  - Giao thức 20 run (`97fc176`): 50 test case đã đóng băng (40 API test + 10 E2E UI test), không gồm `tests/regression`.
- **Môi trường thực thi:** GitHub Actions (`ubuntu-latest`), Docker Compose (`docker-compose.ci.yml`), SQL Server 2022, .NET 10.0 (`DATN_TestSUT`), Python 3.12.16, PyTest + Playwright 1.49.0 (Chromium 131).
- **Commit & nguồn tham chiếu:**
  - Dữ liệu 20 run liên tiếp: đợt đo trên `97fc176` (tag `v1.0-evidence-20261210`, run `48490800974`); `evidence/metrics/runs-20-summary.csv` đã cập nhật sang `97fc176` tại `e4ab861` (artifact chỉ gồm CSV, 20 tệp `junit-run-*` hết hạn 14 ngày).
  - Dữ liệu Branch Coverage: lấy từ artifact CI run #27 (`49583107149`, commit `306fc59`, 15/12/2026), đồng bộ vào `evidence/metrics/coverage.xml` tại `0773d30`.
- **Lệnh thực thi thực nghiệm:**
  - Khởi chạy SUT có bật thu thập coverage trên container backend:
    `ENABLE_COVERAGE=true docker compose -f docker-compose.ci.yml up -d --build`
  - Chạy toàn bộ suite ở CI #27:
    `pytest tests/api tests/e2e tests/regression -v --alluredir=allure-results`
  - Xuất báo cáo Cobertura XML từ tiến trình backend và sinh biểu đồ:
    `dotnet-coverage collect -f cobertura -o /coverage/coverage.xml dotnet DATN_TestSUT.dll`
    `python scripts/generate_coverage_chart.py evidence/metrics/coverage.xml evidence/metrics/coverage-chart.png`
- **Lưu ý phương pháp:**
  - Ngưỡng 75% (sau mốc `97fc176`, thay cho 70% trong kế hoạch) hiện chỉ là tham chiếu/đường kẻ biểu đồ, chưa có cổng chặn tự động trong CI.
  - Coverage chỉ đo backend .NET (không bao gồm JS frontend hay framework Python); parser cần xử lý ký tự `<Main>$` (`parse_cobertura_safe`).

---

## 2. Kết quả đo Branch Coverage (Backend SUT - `DATN_TestSUT`, CI #27 / `306fc59`)
- **Tệp bằng chứng:** `evidence/metrics/coverage.xml` (đồng bộ từ artifact run #27 `49583107149`), lưu trữ ngoài repo `artifacts/coverage.xml`
- **Kết quả tổng hợp:**
  - **Branch Coverage:** **86,29%** (`107 / 124` nhánh điều kiện được thực thi) — **Đạt** (vượt ngưỡng 75% là `+11,29%`, vượt ngưỡng cũ 70% là `+16,29%`).
  - **Line Coverage:** **97,72%** (`257 / 263` dòng lệnh được thực thi).

| Thành phần (`Class` / `Controller`) | Branch Coverage | Line Coverage | Số nhánh phủ / Tổng nhánh | Ghi chú |
| :--- | :---: | :---: | :---: | :--- |
| `AuthController` | 87,50% | 97,01% | — | Đối chiếu theo XML artifact run #27 |
| `DoctorsController` | 100,00% | 100,00% | — | Đối chiếu theo XML artifact run #27 |
| `PatientsController` | 95,83% | 100,00% | — | Đối chiếu theo XML artifact run #27 |
| `TimelineController` | 78,57% | 95,71% | — | Đối chiếu theo XML artifact run #27 |
| `Program` (nền tảng + lambda) | 78,57% | 96,00% | — | Đối chiếu theo XML artifact run #27 |
| `ApplicationDbContext` | — | 100,00% | — | Chỉ có số dòng trong XML |
| **Tổng cộng (`DATN_TestSUT`)** | **86,29%** | **97,72%** | **107 / 124** | **Đạt ngưỡng `≥ 75%`** |

*(Ghi chú: Bản `coverage.xml` cũ trước `0773d30` — 84,75% nhánh / 94,42% dòng, timestamp `1795752328` — thuộc đợt đo trước khi có JWT thật và 10 test regression, không còn là số hiện hành.)*

---

## 3. Kết quả đo Flaky Rate qua 20 lần chạy CI liên tiếp (`97fc176` / run `48490800974`)
- **Tệp bằng chứng:** `evidence/metrics/runs-20-summary.csv` (đã cập nhật tại `e4ab861`), `evidence/metrics/flaky-20.csv`
- **Kết quả tổng hợp:**
  - **Tổng số run:** 20 run liên tiếp trên Commit SHA `97fc176` (`20/20` run đạt trạng thái `PASS`, run ID `48490800974`).
  - **Tổng số lượt thực thi ở cấp test case:** `50 test cases × 20 runs = 1.000 lượt`.
  - **Số lượt thực thi không nhất quán (Flaky):** `0 / 1.000` lượt (**Flaky rate = 0,00%**) — **Đạt** (thấp hơn ngưỡng `< 2%`).
  - **Thời gian thực thi PyTest:** `min 8,46s`, trung vị `9,68s`, trung bình `9,53s`, `max 10,56s`.
  - **Lưu ý công cụ:** `scripts/analyze_20_runs.py` đã được cập nhật tại `e26c4d8` để tách nhãn trạng thái và bỏ gán cứng `total == 50`; khi đối chiếu đợt đo `97fc176`, bám theo số `passed`/`failed` trong `runs-20-summary.csv` và nhật ký CI.