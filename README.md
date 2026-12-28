# Medical Record Autotesting Project

**Đề tài:** Xây dựng và triển khai hệ thống kiểm thử tự động cho website quản lý hồ sơ bệnh án điện tử  
**Kho mã:** `Macarun04/Medical_Record_Autotesting` (nhánh `main`)  
**Mốc đánh giá thực nghiệm:** commit `306fc59` (15/12/2026) · nhãn `v1.0-evidence-20261210` trỏ `97fc176` (10/12/2026) · hậu kiểm đồng bộ bằng chứng đến `0abf443` (28/12/2026, mốc hậu kiểm bằng chứng 48 commit).

---

## 1. Lược đồ cơ sở dữ liệu (`sut/init-db.sql`)

### Bảng 1: `Users` (Tài khoản & Phân quyền)
| Thuộc tính | Kiểu dữ liệu SQL | Ràng buộc, ý nghĩa |
| :--- | :--- | :--- |
| `tenDangNhap` | `VARCHAR(50)` | `PRIMARY KEY` (hàm ý `NOT NULL, UNIQUE`, ID đăng nhập) |
| `matKhau` | `VARCHAR(255)` | `NOT NULL` (dữ liệu seed dạng rõ, chỉ dùng cho môi trường kiểm thử cô lập) |
| `vaiTro` | `NVARCHAR(20)` | `NOT NULL`, `CHECK (vaiTro IN (N'Admin', N'Bác sĩ', N'Bệnh nhân'))` |
| `maBacSi` | `VARCHAR(20)` | `NULL` (FK tham chiếu bảng `Doctors`) |
| `maBenhNhan` | `VARCHAR(20)` | `NULL` (FK tham chiếu bảng `Patients`) |

### Bảng 2: `Patients` (Hồ sơ bệnh nhân)
| Thuộc tính | Kiểu dữ liệu SQL | Ràng buộc, ý nghĩa |
| :--- | :--- | :--- |
| `maBenhNhan` | `VARCHAR(20)` | `PRIMARY KEY` (định danh riêng của bệnh nhân) |
| `soCCCD` | `CHAR(12)` | `NOT NULL, UNIQUE` (cố định 12 ký tự, giữ số `0` ở đầu) |
| `hoVaTen` | `NVARCHAR(100)` | `NOT NULL` (tên tiếng Việt có dấu) |
| `ngaySinh` | `DATE` | `NOT NULL` (ngày tháng năm sinh) |
| `gioiTinh` | `NVARCHAR(10)` | `NOT NULL`, `CHECK (gioiTinh IN (N'Nam', N'Nữ'))` |
| `sdt` | `VARCHAR(15)` | `NOT NULL` (bắt buộc ở DB và `POST /api/v1/patients`) |
| `diaChi` | `NVARCHAR(255)` | `NOT NULL` (bắt buộc ở DB và `POST /api/v1/patients`) |

### Bảng 3: `MedicalRecords` (Ca khám bệnh / Timeline)
| Thuộc tính | Kiểu dữ liệu SQL | Ràng buộc, ý nghĩa |
| :--- | :--- | :--- |
| `maCaKham` | `VARCHAR(20)` | `PRIMARY KEY` (định danh ca khám) |
| `maBenhNhan` | `VARCHAR(20)` | `NOT NULL` (FK tham chiếu `Patients`) |
| `maBacSi` | `VARCHAR(20)` | `NOT NULL` (FK tham chiếu `Doctors`) |
| `ngayKham` | `DATETIME` | `NOT NULL` (thời gian khám để sắp xếp Timeline) |
| `chuyenKhoa` | `NVARCHAR(100)` | Cho phép `NULL` ở DB; `POST /api/v1/records` tự suy ra từ `Doctors.chuyenKhoa` theo `maBacSi` |
| `trieuChung` | `NVARCHAR(2000)` | Cho phép `NULL` ở DB; API hiện chưa chặn rỗng, chỉ chặn vượt 2.000 ký tự |
| `chanDoan` | `NVARCHAR(1000)` | Cho phép `NULL` ở DB; bắt buộc khi gửi `POST /api/v1/records` |
| `ghiChuDonThuoc` | `NVARCHAR(MAX)` | Cho phép `NULL` (trường tùy chọn) |

### Bảng 4: `Doctors` (Danh mục Bác sĩ phụ trách)
| Thuộc tính | Kiểu dữ liệu SQL | Ràng buộc, ý nghĩa |
| :--- | :--- | :--- |
| `maBacSi` | `VARCHAR(20)` | `PRIMARY KEY` |
| `tenBacSi` | `NVARCHAR(100)` | `NOT NULL` |
| `chuyenKhoa` | `NVARCHAR(100)` | `NOT NULL` |

> **Dữ liệu seed mặc định (`sut/init-db.sql`):** 3 bác sĩ (`BS_01` — Nội tổng hợp, `BS_02` — Nhi khoa, `BS_03` — Nội khoa), 2 bệnh nhân (`BN_01`, `BN_02`), 4 tài khoản (`ADMIN_01`, `BS_NguyenVanA`, `BS_TranDangKhoa`, `BN_TranThiB`), 1 ca khám (`MK_001` gắn `BN_01`).

---

## 2. Bốn màn hình UI cốt lõi (SUT — 10 kịch bản E2E)

*(Ghi chú triển khai: frontend gồm 3 tệp HTML tĩnh — `login.html`, `search.html`, `timeline.html`; chức năng Thêm ca khám nằm ở modal `#recordModal` trong `timeline.html`.)*

### Màn hình 1: Đăng nhập và phân quyền (`login.html` — `TC_UI_01` → `TC_UI_04`)
- **Mục đích:** Xác thực người dùng và điều hướng theo vai trò (`Admin`, `Bác sĩ`, `Bệnh nhân`).
- **Input chính:** `tenDangNhap`, `matKhau`.
- **Output mong đợi:**
  - Thành công: lưu JWT token, `vaiTro`, `maBacSi`/`maBenhNhan` vào `localStorage` và chuyển hướng đến trang tương ứng.
  - Thất bại: hiển thị thông báo lỗi chữ đỏ (`"Sai tài khoản hoặc mật khẩu"`).
- **Điều kiện biên:** Bỏ trống `tenDangNhap` / `matKhau` (thuộc tính HTML5 `required`). Lưu ý: việc thực thi phân quyền nằm ở backend (`[Authorize]`), frontend chỉ ẩn/hiện phần tử bằng CSS/JS và hiện chưa có nút đăng xuất.

### Màn hình 2: Tra cứu hồ sơ bệnh án qua CCCD (`search.html` — `TC_UI_05`, `TC_UI_06`)
- **Mục đích:** Cho phép Bác sĩ tra cứu hồ sơ bệnh nhân bằng số CCCD.
- **Input chính:** `soCCCD` (chuỗi 12 chữ số).
- **Output mong đợi:**
  - Thành công: hiển thị thẻ hồ sơ gồm `maBenhNhan` (khóa chính), `soCCCD` (khóa duy nhất 12 chữ số), `hoVaTen`, `ngaySinh`, `gioiTinh`, `sdt`, `diaChi`.
  - Thất bại: hiển thị thông báo không tìm thấy bệnh nhân.
- **Điều kiện biên:** CCCD sai độ dài (< 12 hoặc > 12 số), chứa chữ/ký tự đặc biệt, CCCD hợp lệ nhưng chưa có trong hệ thống, hoặc để trống ô tìm kiếm.

### Màn hình 3: Timeline bệnh án (`timeline.html` — `TC_UI_07`, `TC_UI_10`)
- **Mục đích:** Hiển thị lịch sử các ca khám của bệnh nhân theo thứ tự thời gian giảm dần (mới nhất ở trên).
- **Input chính:** `maBenhNhan` (lấy từ query string sau khi tra cứu hoặc theo hồ sơ cá nhân của bệnh nhân).
- **Output mong đợi:**
  - Phần đầu: thông tin chung của bệnh nhân (`maBenhNhan`, `soCCCD`, `hoVaTen`, `ngaySinh`, `gioiTinh`, `sdt`, `diaChi`).
  - Phần danh sách thẻ ca khám: `maCaKham`, `ngayKham`, `tenBacSi`, `chuyenKhoa`, `trieuChung`, `chanDoan`, `ghiChuDonThuoc`.
- **Điều kiện biên:** Bệnh nhân mới tạo hồ sơ, chưa có lịch sử ca khám (hiển thị empty state `"Chưa có dữ liệu ca khám"`).

### Màn hình 4: Thêm ca khám mới (Modal `#recordModal` trong `timeline.html` — `TC_UI_08`, `TC_UI_09`)
- **Mục đích:** Bác sĩ nhập thông tin khám bệnh và tạo ca khám mới cho bệnh nhân.
- **Input chính:** `chuyenKhoa`, `trieuChung`, `chanDoan`, `ghiChuDonThuoc` (tùy chọn).
- **Output mong đợi:**
  - Thành công: thông báo tạo ca khám thành công, tự sinh `maCaKham` và cập nhật ngay lên Timeline.
  - Thất bại: cảnh báo thiếu trường dữ liệu bắt buộc.
- **Điều kiện biên:** Bỏ trống trường bắt buộc, nhập `trieuChung > 2000` ký tự. *(Ghi chú: kịch bản chống double-click nút lưu là tình huống biên thiết kế, chưa nằm trong 10 test E2E hiện hành.)*

---

## 3. Tám API nghiệp vụ (40 kịch bản API) và 10 kịch bản hồi quy

Tổng bộ kịch bản hiện hành: **60 test case** = **40 API** (8 endpoint × 5 case) + **10 E2E** + **10 hồi quy RBAC/JWT**.  
*(Phạm vi đóng băng đo 20 lượt CI và cấy lỗi gồm 50 test: 40 API + 10 E2E; luồng CI chính chạy cả 60 test.)*

### API 1: Xác thực & Đăng nhập (`POST /api/v1/auth/login`)
- **Quyền:** Anonymous.
- **Request Body (JSON):**
  ```json
  {
    "tenDangNhap": "BS_NguyenVanA",
    "matKhau": "<test_password>"
  }
  ```
- **Response mẫu (`200 OK`):** JWT HMAC-SHA256 hạn 2 giờ (`token`) và `vaiTro`, kèm `maBacSi` (nếu `vaiTro` là `"Bác sĩ"`) hoặc `maBenhNhan` (nếu `"Bệnh nhân"`); tài khoản `"Admin"` chỉ trả `token` và `vaiTro`.
- **Test case:**
  - `TC_API1_01` (Happy Path — Bác sĩ): `tenDangNhap`/`matKhau` hợp lệ của Bác sĩ → `HTTP 200 OK`, trả về JWT token, `vaiTro` là `"Bác sĩ"` và `maBacSi`.
  - `TC_API1_02` (Happy Path — Bệnh nhân): `tenDangNhap`/`matKhau` hợp lệ của Bệnh nhân → `HTTP 200 OK`, trả về JWT token, `vaiTro` là `"Bệnh nhân"` và `maBenhNhan`.
  - `TC_API1_03` (Negative — Sai mật khẩu): `tenDangNhap` đúng, `matKhau` sai → `HTTP 401 Unauthorized`.
  - `TC_API1_04` (Validation — Dữ liệu trống): bỏ trống `tenDangNhap` hoặc `matKhau` → `HTTP 400 Bad Request`.
  - `TC_API1_05` (Validation — Sai định dạng Payload): gửi body dạng text thay vì JSON → `HTTP 400 Bad Request` *(kịch bản hiện chấp nhận `in [400, 415]`)*.

### API 2: Tra cứu hồ sơ qua CCCD (`GET /api/v1/patients/search?cccd={soCCCD}`)
- **Quyền:** `Admin`, `Doctor` (`401` nếu thiếu token, `403` nếu vai trò `Patient`).
- **Response mẫu (`200 OK`):**
  ```json
  {
    "maBenhNhan": "BN_01",
    "soCCCD": "012345678912",
    "hoVaTen": "Trần Thị B",
    "ngaySinh": "1990-01-01",
    "gioiTinh": "Nữ",
    "sdt": "0987654321",
    "diaChi": "Hà Nội"
  }
  ```
- **Test case:**
  - `TC_API2_01` (Happy Path): `?cccd=` đúng 12 chữ số có trong `Patients` → `HTTP 200 OK`, trả về object JSON hồ sơ bệnh nhân.
  - `TC_API2_02` (Negative — Không tồn tại): `?cccd=` gồm 12 số hợp lệ nhưng không có trong DB → `HTTP 404 Not Found`.
  - `TC_API2_03` (Validation — Sai độ dài): `?cccd=` 9 số hoặc 13 số → `HTTP 400 Bad Request`.
  - `TC_API2_04` (Validation — Chứa ký tự lạ): `?cccd=` chứa chữ cái hoặc ký tự đặc biệt → `HTTP 400 Bad Request`.
  - `TC_API2_05` (Validation — Thiếu tham số): không truyền `?cccd=` → `HTTP 400 Bad Request`.

### API 3: Lấy Timeline bệnh án (`GET /api/v1/patients/{maBenhNhan}/record`)
- **Quyền:** `Admin`, `Doctor`, `Patient` (kiểm tra quyền sở hữu đối với `Patient` → `403 Forbidden` nếu xem hồ sơ người khác; `401` nếu thiếu token).
- **Cấu trúc phản hồi (`200 OK`):** Trả về object gồm `patient` (thông tin bệnh nhân) và `records` (mảng ca khám xếp `ngayKham` giảm dần). Mỗi phần tử trong `records` gồm `maCaKham`, `ngayKham`, `maBacSi`, `chuyenKhoa`, `trieuChung`, `chanDoan`, `ghiChuDonThuoc` (không trả `tenBacSi`).
- **Test case:**
  - `TC_API3_01` (Happy Path — Có dữ liệu): `maBenhNhan` đã có ca khám → `HTTP 200 OK`, trả về danh sách ca khám giảm dần theo `ngayKham`, kiểm tra từng bản ghi đủ `maCaKham`, `ngayKham`, `trieuChung`, `chanDoan`.
  - `TC_API3_02` (Happy Path — Empty State): `maBenhNhan` hợp lệ nhưng chưa có ca khám → `HTTP 200 OK`, `"records": []`.
  - `TC_API3_03` (Negative — Không tồn tại): `maBenhNhan` không có trong bảng `Patients` → `HTTP 404 Not Found`.
  - `TC_API3_04` (Security — Không xác thực): không đính kèm JWT token → `HTTP 401 Unauthorized`.
  - `TC_API3_05` (Security — SQL Injection): truyền payload SQLi (vd: `BN01' OR '1'='1`) → `HTTP 400 Bad Request` hoặc `404 Not Found`.

### API 4: Thêm ca khám mới (`POST /api/v1/records`)
- **Quyền:** Chỉ `Doctor` và phải khớp claim `maBacSi` (`401` thiếu token, `403` nếu vai trò `Patient` hoặc giả mạo `maBacSi` bác sĩ khác).
- **Request Body (JSON):**
  ```json
  {
    "maBenhNhan": "BN_01",
    "maBacSi": "BS_01",
    "trieuChung": "Ho có đờm, rát họng",
    "chanDoan": "Viêm họng cấp",
    "ghiChuDonThuoc": "Paracetamol 500mg"
  }
  ```
  *(Bắt buộc `maBenhNhan`, `chanDoan` và `maBacSi` hợp lệ; `chuyenKhoa` được backend tự lấy từ bảng `Doctors`; `trieuChung` hiện mới kiểm tra giới hạn 2.000 ký tự ở tầng API.)*
- **Response mẫu (`201 Created`):** `{ "message": "Thêm ca khám thành công!", "data": { ... } }` (chứa `maCaKham` tự sinh).
- **Test case:**
  - `TC_API4_01` (Happy Path): đủ các trường với token Bác sĩ → `HTTP 201 Created`, trả về `maCaKham` tự sinh.
  - `TC_API4_02` (Boundary — Khuyết trường tùy chọn): bỏ trống/`null` `ghiChuDonThuoc` → `HTTP 201 Created`.
  - `TC_API4_03` (Validation — Thiếu trường bắt buộc): để trống `chanDoan` (`""`) → `HTTP 400 Bad Request`.
  - `TC_API4_04` (Validation — Quá giới hạn ký tự): `trieuChung` dài hơn 2.000 ký tự → `HTTP 400 Bad Request`.
  - `TC_API4_05` (Security — Phân quyền sai): dùng token Bệnh nhân gọi API → `HTTP 403 Forbidden`.

### API 5: Tạo mới bệnh nhân (`POST /api/v1/patients` — API hỗ trợ Test Data Setup)
- **Quyền:** `Admin`, `Doctor` (`401` thiếu token, `403` nếu vai trò `Patient`). Không có màn hình UI tương ứng; dùng để sinh dữ liệu phục vụ kiểm thử tự động.
- **Test case:**
  - `TC_API5_01` (Happy Path): `soCCCD` mới và đầy đủ thông tin bắt buộc → `HTTP 201 Created`, trả về `maBenhNhan` mới.
  - `TC_API5_02` (Negative — Trùng lặp CCCD): `soCCCD` đã tồn tại → `HTTP 409 Conflict`.
  - `TC_API5_03` (Validation — Thiếu trường bắt buộc): bỏ trống/`null` `soCCCD`, `hoVaTen` hoặc `ngaySinh` → `HTTP 400 Bad Request`.
  - `TC_API5_04` (Boundary — Thiếu trường liên hệ): bỏ trống hoặc không truyền `sdt` và `diaChi` → `HTTP 400 Bad Request`.
  - `TC_API5_05` (Validation — Sai định dạng DateTime): `ngaySinh` không hợp lệ (ví dụ: ngày `32/13`) → `HTTP 400 Bad Request`.

### API 6: Lấy danh sách bác sĩ (`GET /api/v1/doctors`)
- **Quyền:** `Admin`, `Doctor`, `Patient` (`401` nếu thiếu token).
- **Query Parameter tùy chọn:** `?chuyenKhoa={ten_khoa}`.
- **Test case:**
  - `TC_API6_01` (Happy Path — Lấy tất cả): không truyền `?chuyenKhoa=` → `HTTP 200 OK`, trả về mảng toàn bộ bác sĩ.
  - `TC_API6_02` (Happy Path — Lọc có dữ liệu): `?chuyenKhoa=Nội khoa` (khớp `BS_03` trong seed) → `HTTP 200 OK`, danh sách khác rỗng và đúng chuyên khoa `Nội khoa`.
  - `TC_API6_03` (Boundary — Lọc không có dữ liệu): `?chuyenKhoa=Nha khoa` → `HTTP 200 OK`, mảng rỗng `[]`.
  - `TC_API6_04` (Validation — URL Encoding): `?chuyenKhoa=Nội%20khoa` → `HTTP 200 OK`, giải mã UTF-8 đúng và trả về bác sĩ `Nội khoa`.
  - `TC_API6_05` (Security — Không truyền Token): thiếu `Authorization` header → `HTTP 401 Unauthorized`.

### API 7: Tạo hồ sơ bác sĩ (`POST /api/v1/doctors` — API quản trị)
- **Quyền:** Chỉ `Admin` (`401` thiếu token, `403` nếu vai trò `Doctor`/`Patient`).
- **Test case:**
  - `TC_API7_01` (Happy Path): tạo bác sĩ mới với token `Admin` → `HTTP 201 Created`.
  - `TC_API7_02` (Negative — Trùng mã): mã `maBacSi` đã tồn tại → `HTTP 409 Conflict`.
  - `TC_API7_03` (Validation — Thiếu trường): thiếu trường bắt buộc → `HTTP 400 Bad Request`.
  - `TC_API7_04` (Security — Sai quyền): dùng token không phải `Admin` → `HTTP 403 Forbidden`.
  - `TC_API7_05` (Security — Không xác thực): không truyền token → `HTTP 401 Unauthorized`.

### API 8: Lấy danh sách bệnh nhân (`GET /api/v1/patients`)
- **Quyền:** `Admin`, `Doctor` (`401` thiếu token, `403` nếu vai trò `Patient`).
- **Query Parameter tùy chọn:** `?search=` (tìm theo `hoVaTen` hoặc `soCCCD`; chưa hỗ trợ phân trang).
- **Test case:**
  - `TC_API8_01` (Happy Path): lấy toàn bộ danh sách bệnh nhân → `HTTP 200 OK`.
  - `TC_API8_02` (Boundary — Lọc rỗng): điều kiện lọc không có kết quả → `HTTP 200 OK`, danh sách rỗng.
  - `TC_API8_03` (Boundary — Tham số phân trang không hợp lệ): hiện backend chưa hỗ trợ tham số phân trang nên kịch bản chấp nhận `HTTP 200` hoặc `400`.
  - `TC_API8_04` (Security — Sai quyền): dùng token Bệnh nhân xem danh sách toàn viện → `HTTP 403 Forbidden`.
  - `TC_API8_05` (Security — Không xác thực): không truyền token → `HTTP 401 Unauthorized`.

### Bộ 10 kịch bản hồi quy bảo mật RBAC & JWT (`tests/regression/test_rbac_jwt_regression.py`)
*(Bổ sung sau mốc đóng băng `97fc176`, chỉ chạy trong luồng CI chính, chưa thuộc giao thức 20 run và thí nghiệm cấy lỗi.)*

1. `TC_REG_RBAC_01` (`test_reg_rbac_01_doctors_create_role_enforcement`)
2. `TC_REG_RBAC_02` (`test_reg_rbac_02_patient_cannot_create_doctor`)
3. `TC_REG_RBAC_03` (`test_reg_rbac_03_patients_list_role_enforcement`)
4. `TC_REG_RBAC_04` (`test_reg_rbac_04_patient_cannot_search_cccd`)
5. `TC_REG_RBAC_05` (`test_reg_rbac_05_patient_cannot_create_patient`)
6. `TC_REG_RBAC_06` (`test_reg_rbac_06_records_create_doctor_only`)
7. `TC_REG_RBAC_07` (`test_reg_rbac_07_doctor_cannot_spoof_other_doctor_id`)
8. `TC_REG_RBAC_08` (`test_reg_rbac_08_patient_timeline_ownership_isolation`)
9. `TC_REG_RBAC_09` (`test_reg_rbac_09_forged_signature_jwt_rejected`)
10. `TC_REG_RBAC_10` (`test_reg_rbac_10_expired_jwt_rejected`)

---

## 4. Kiến trúc Page Object Model (POM) & Trạng thái hiện thực

- `pages/base_page.py`: lớp cha chứa các hàm/locator dùng chung (`navigate`, `get_toast_text`, `get_error_text`).
- `pages/login_page.py`: locator và hành vi Màn hình 1 (`login.html`).
- `pages/search_page.py`: locator và hành vi Màn hình 2 (`search.html`).
- `pages/timeline_page.py`: locator Màn hình 3 (`timeline.html`); thao tác modal hiện viết trong `tests/e2e/test_doctor_ui.py`.
- `pages/add_record_page.py`: khung locator cho modal Thêm ca khám (chưa được kịch bản nào import).
- **Thành phần chưa hoàn tất:** `core/api_client.py` và `core/config.py` còn trống (`0 byte`); `core/data_generator.py` chưa được import; 3 fixture trong `conftest.py` (`fake_record_data`, `doctor_state_path`, `doctor_page`) chưa có kịch bản tham chiếu; SUT chưa gắn thuộc tính `data-testid` nên locator thực chạy dựa vào `id`/CSS.

---

## 5. Kết quả thực nghiệm (Mốc 4, Cấy lỗi & Hậu kiểm)

- **Lượt chạy CI #27 (`306fc59`, run `49583107149`, 15/12/2026 — 60 test):** `60 passed / 0 failed / 0 skipped` trong `10,78 s` (tổng thời gian các ca trong Allure: `8,28 s`); log Linux tại `evidence/ci/full-suite.log` (`a80ccac`), báo cáo HTML dựng lại tại `evidence/ci/allure-report/index.html` qua `scripts/build_allure_html.py` (`460df43`).
- **Độ bao phủ mã nguồn (`evidence/metrics/coverage.xml`, CI #27 / `306fc59` — 60 test):** Branch Coverage đạt **86,29% (`107/124`)**, Line Coverage đạt **97,72% (`257/263`)**, biểu đồ `evidence/metrics/coverage-chart.png` vẽ lại ở `0abf443` (vượt ngưỡng gốc 70% trong kế hoạch và ngưỡng cập nhật 75% từ `97fc176`; chỉ đo backend .NET, chưa có cổng chặn tự động trong CI).
- **Độ ổn định trên CI (`evidence/metrics/runs-20-summary.csv` & `flaky-20.csv`, `97fc176` / run `48490800974` — 50 test):** `20/20` run đạt `PASS` (`1.000/1.000` lượt), tỷ lệ flaky **0,00%**, thời gian trung bình **9,53 s/run** (`min 8,46 s · trung vị 9,68 s · max 10,56 s`). *(Ghi chú: 20 tệp lẻ `junit-run-*` hết hạn lưu 14 ngày trên GitHub Actions từ 24/12/2026; gói đối chiếu 18/12 đã xác nhận đủ 20 tệp đạt `failures=0, errors=0, skipped=0`; `scripts/analyze_20_runs.py` đã sửa tách trạng thái `STABLE_PASS`/`CONSISTENT_FAIL`/`INCOMPLETE` và bỏ gán cứng `total == 50` ở `e26c4d8`.)*
- **Thí nghiệm cấy 12 lỗi (`evidence/defects/` — 50 test):**
  - Vòng sau siết: **12/12** lỗi bị phát hiện (`17` lượt thất bại, `258,12 s`), đủ 12 log pytest thô tại `evidence/defects/logs/`.
  - Vòng cơ sở đối chứng (tái lập có kiểm soát ở commit `9d36f62` trên `ff6fbfc`, `265,29 s`): **9/12** (bỏ sót `D06`, `D08`, `D09`), lưu 12 log pytest thô tại `evidence/defects/logs/baseline/` và `relaxed-assertions.patch`. *(Lưu ý: chuỗi `[200, 401]` của `D06` không tồn tại trong lịch sử Git mà chỉ dùng để tái lập kịch bản kiểm chứng lỏng.)*
- **Phụ thuộc Python (`requirements.txt`):** gồm `pytest==8.1.1`, `playwright==1.49.0`, `pytest-playwright==0.6.0`, `Faker==24.4.0`, `allure-pytest==2.13.5`, `requests==2.31.0`, và `matplotlib>=3.8.0` (bổ sung ở `0773d30`/`0eefc14`).

---

## 6. Bảo mật RBAC (JWT HMAC-SHA256) & Lưu ý công bố an toàn

- **Kiến trúc xác thực:** Backend (`DATN_TestSUT`) sử dụng `JwtBearer` kiểm tra chữ ký `HMAC-SHA256`, `Issuer`, `Audience`, thời hạn `exp` (`ClockSkew = TimeSpan.Zero`) và `ClaimTypes.Role` (`Admin`, `Doctor`, `Patient`), loại bỏ cơ chế bỏ qua kiểm tra chữ ký và token giả.
- **Lưu ý môi trường cô lập:** Không lưu trữ khóa bí mật production, dữ liệu cá nhân thật (PII) hay payload khai thác. Kho mã **vẫn chứa** tài khoản thử nghiệm ghi cứng (`conftest.py`), mật khẩu dạng rõ trong dữ liệu seed (`sut/init-db.sql`), lời gọi HTTP tắt kiểm tra TLS (`verify=False`), và khóa ký JWT dự phòng chỉ dành cho môi trường kiểm thử cô lập (hai luồng CI hiện chưa đặt biến môi trường `JWT_SECRET_KEY`).

---

## 7. Lệnh chạy lại nhanh

```bash
docker compose -f docker-compose.ci.yml up -d --build
docker exec ci-sqlserver /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -i /init-db.sql
pytest tests/api tests/e2e tests/regression -v --alluredir=allure-results
docker stop -t 30 ci-backend && docker cp ci-backend:/coverage/coverage.xml ./coverage.xml
python scripts/generate_coverage_chart.py evidence/metrics/coverage.xml evidence/metrics/coverage-chart.png
python scripts/build_allure_html.py --results-dir allure-results --out evidence/ci/allure-report/index.html --run-label "CI Run #27" --commit 306fc59
python scripts/analyze_20_runs.py <thu_muc_junit> <thu_muc_ra> <commit_sha>
python scripts/run_defect_injection.py
```