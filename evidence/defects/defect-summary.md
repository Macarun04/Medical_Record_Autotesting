# Bao cao Thi nghiem Cay 12 Defect & Do Kha nang Phat hien Loi (Muc 06)

- **Tong so defect khoa truoc khi chay:** `12` (chia deu 4 nhom: Validation, RBAC, API/Schema, UI Flow — moi nhom 3 ca)
- **So defect bo test tu dong phat hien duoc:** `12 / 12`
- **Ty le phat hien loi (Defect Detection Rate):** **`100.00%`** (`12 / 12 x 100%`)
- **So defect bi sot:** `0` (Khong co)

## Ma tran ket qua 12 Defect

| Ma | Nhom | Tep SUT | Test ky vong | Test thuc te bat duoc | Trang thai | Patch | Log |
| :-: | :--- | :--- | :--- | :--- | :-: | :--- | :--- |
| **D01** | Validation | `sut/DATN_TestSUT/Controllers/TimelineController.cs` | `TC_API4_03` | `test_api4_03_create_record_missing` | **YES** | `evidence/defects/patches/D01.patch` | `evidence/defects/logs/D01.log` |
| **D02** | Validation | `sut/DATN_TestSUT/Controllers/TimelineController.cs` | `TC_API4_04` | `test_api4_04_create_record_max_len` | **YES** | `evidence/defects/patches/D02.patch` | `evidence/defects/logs/D02.log` |
| **D03** | Validation | `sut/DATN_TestSUT/Controllers/PatientsController.cs` | `TC_API5_02` | `test_api5_02_create_patient_duplicate` | **YES** | `evidence/defects/patches/D03.patch` | `evidence/defects/logs/D03.log` |
| **D04** | RBAC | `sut/DATN_TestSUT/Controllers/TimelineController.cs` | `TC_API4_05` | `test_api4_05_create_record_wrong_role` | **YES** | `evidence/defects/patches/D04.patch` | `evidence/defects/logs/D04.log` |
| **D05** | RBAC | `sut/DATN_TestSUT/Controllers/PatientsController.cs` | `TC_API8_04` | `test_api8_04_get_patients_wrong_role` | **YES** | `evidence/defects/patches/D05.patch` | `evidence/defects/logs/D05.log` |
| **D06** | RBAC | `sut/DATN_TestSUT/Controllers/DoctorsController.cs` | `TC_API6_05` | `test_api6_05_doctors_no_auth` | **YES** | `evidence/defects/patches/D06.patch` | `evidence/defects/logs/D06.log` |
| **D07** | API/Schema | `sut/DATN_TestSUT/Controllers/AuthController.cs` | `TC_API1_03; TC_UI_03` | `test_api1_03_login_wrong_password; test_tc_ui_03_login_wrong_password[chromium]` | **YES** | `evidence/defects/patches/D07.patch` | `evidence/defects/logs/D07.log` |
| **D08** | API/Schema | `sut/DATN_TestSUT/Controllers/DoctorsController.cs` | `TC_API6_02; TC_API6_04` | `test_api6_02_doctors_filter_exist; test_api6_04_doctors_encoding` | **YES** | `evidence/defects/patches/D08.patch` | `evidence/defects/logs/D08.log` |
| **D09** | API/Schema | `sut/DATN_TestSUT/Controllers/TimelineController.cs` | `TC_API3_01; TC_UI_07` | `test_api3_01_timeline_has_data` | **YES** | `evidence/defects/patches/D09.patch` | `evidence/defects/logs/D09.log` |
| **D10** | UI Flow | `sut/SUT_FrontEnd/login.html` | `TC_UI_04` | `test_tc_ui_04_login_empty_fields[chromium]` | **YES** | `evidence/defects/patches/D10.patch` | `evidence/defects/logs/D10.log` |
| **D11** | UI Flow | `sut/SUT_FrontEnd/search.html` | `TC_UI_05` | `test_tc_ui_05_doctor_search_patient_success[chromium]; test_tc_ui_07_doctor_view_timeline[chromium]; test_tc_ui_08_doctor_add_record_missing_fields[chromium]; test_tc_ui_09_doctor_add_record_success[chromium]` | **YES** | `evidence/defects/patches/D11.patch` | `evidence/defects/logs/D11.log` |
| **D12** | UI Flow | `sut/SUT_FrontEnd/timeline.html` | `TC_UI_09` | `test_tc_ui_09_doctor_add_record_success[chromium]` | **YES** | `evidence/defects/patches/D12.patch` | `evidence/defects/logs/D12.log` |

## Bo sung Doi chieu Qua trinh Gia co Assertion (Vong 1 vs. Vong 2)

| Vong thuc nghiem | So defect phat hien | Ty le phat hien (DDR) | Danh sach defect bi sot | Nguyen nhan & Bien phap khac phuc |
| :--- | :---: | :---: | :--- | :--- |
| **Vong 1 (Baseline)** | `9 / 12` | **`75.00%`** | `D06`, `D08`, `D09` (3 ca) | `D08`: Thieu `assert len(data) > 0` khi loc tra ve `[]`; `D09`: Thieu kiem tra truong `chanDoan` trong tung item cua `records`; `D06`: Bo qua chua tron khoi kiem tra Bearer token. |
| **Vong 2 (Sau gia co)** | `12 / 12` | **`100.00%`** | Khong co (`0` ca) | Bo sung assertion kiem tra do dai danh sach va schema bat buoc trong `test_doctor_list_api.py` va `test_timeline_api.py`, bat tron ven `12/12` defect. |
