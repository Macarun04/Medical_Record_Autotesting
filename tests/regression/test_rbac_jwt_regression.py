import base64
import hashlib
import hmac
import json
import time
import allure
import pytest
import requests

BASE_URL = "http://localhost:7053/api/v1"


def _build_ephemeral_test_jwt(secret: str, role: str, exp_offset_sec: int = 300) -> str:
    """Sinh JWT tạm thời trong bộ nhớ chỉ phục vụ kiểm thử từ chối chữ ký/hết hạn."""
    header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    payload_obj = {
        "sub": "isolated_test_subject",
        "role": role,
        "iss": "MedicalRecordSystem.Auth",
        "aud": "MedicalRecordSystem.Client",
        "exp": int(time.time()) + exp_offset_sec,
    }
    payload = base64.urlsafe_b64encode(json.dumps(payload_obj).encode()).rstrip(b"=").decode()
    signing_input = f"{header}.{payload}".encode()
    sig = base64.urlsafe_b64encode(hmac.new(secret.encode(), signing_input, hashlib.sha256).digest()).rstrip(b"=").decode()
    return f"{header}.{payload}.{sig}"


@allure.epic("Security Regression - Real JWT RBAC")
@allure.feature("Kiểm thử hồi quy phân quyền RBAC bằng JWT thật")
class TestRbacRealJwtRegression:

    @allure.title("TC_REG_RBAC_01: Chỉ Admin (JWT thật) mới được tạo Bác sĩ; Bác sĩ bị chặn 403")
    @pytest.mark.security
    @pytest.mark.regression
    def test_reg_rbac_01_doctors_create_role_enforcement(self, admin_headers, doctor_headers, fake_doctor_data):
        res_deny = requests.post(f"{BASE_URL}/doctors", json=fake_doctor_data, headers=doctor_headers)
        assert res_deny.status_code == 403, f"JWT thật của Bác sĩ phải bị chặn 403, nhận được {res_deny.status_code}"

        res_allow = requests.post(f"{BASE_URL}/doctors", json=fake_doctor_data, headers=admin_headers)
        assert res_allow.status_code == 201, f"JWT thật của Admin phải được phép 201, nhận được {res_allow.status_code}"

    @allure.title("TC_REG_RBAC_02: Bệnh nhân (JWT thật) bị chặn 403 khi tạo tài khoản Bác sĩ")
    @pytest.mark.security
    @pytest.mark.regression
    def test_reg_rbac_02_patient_cannot_create_doctor(self, patient_headers, fake_doctor_data):
        res = requests.post(f"{BASE_URL}/doctors", json=fake_doctor_data, headers=patient_headers)
        assert res.status_code == 403, f"JWT thật của Bệnh nhân phải bị chặn 403, nhận được {res.status_code}"

    @allure.title("TC_REG_RBAC_03: Chỉ Bác sĩ/Admin (JWT thật) xem được danh sách bệnh nhân; Bệnh nhân bị chặn 403")
    @pytest.mark.security
    @pytest.mark.regression
    def test_reg_rbac_03_patients_list_role_enforcement(self, doctor_headers, patient_headers):
        res_deny = requests.get(f"{BASE_URL}/patients", headers=patient_headers)
        assert res_deny.status_code == 403, f"JWT thật của Bệnh nhân phải bị chặn 403, nhận được {res_deny.status_code}"

        res_allow = requests.get(f"{BASE_URL}/patients", headers=doctor_headers)
        assert res_allow.status_code == 200, f"JWT thật của Bác sĩ phải được phép 200, nhận được {res_allow.status_code}"

    @allure.title("TC_REG_RBAC_04: Bệnh nhân (JWT thật) bị chặn 403 khi tra cứu hồ sơ theo CCCD")
    @pytest.mark.security
    @pytest.mark.regression
    def test_reg_rbac_04_patient_cannot_search_cccd(self, patient_headers):
        res = requests.get(f"{BASE_URL}/patients/search?cccd=012345678912", headers=patient_headers)
        assert res.status_code == 403, f"JWT thật của Bệnh nhân phải bị chặn 403 khi tra cứu CCCD, nhận được {res.status_code}"

    @allure.title("TC_REG_RBAC_05: Bệnh nhân (JWT thật) bị chặn 403 khi tạo mới hồ sơ bệnh nhân")
    @pytest.mark.security
    @pytest.mark.regression
    def test_reg_rbac_05_patient_cannot_create_patient(self, patient_headers, fake_patient_data):
        res = requests.post(f"{BASE_URL}/patients", json=fake_patient_data, headers=patient_headers)
        assert res.status_code == 403, f"JWT thật của Bệnh nhân phải bị chặn 403 khi tạo bệnh nhân, nhận được {res.status_code}"

    @allure.title("TC_REG_RBAC_06: Chỉ Bác sĩ (JWT thật) được tạo ca khám; Bệnh nhân và Admin bị chặn 403")
    @pytest.mark.security
    @pytest.mark.regression
    def test_reg_rbac_06_records_create_doctor_only(self, doctor_headers, patient_headers, admin_headers):
        payload = {
            "maBenhNhan": "BN_01",
            "maBacSi": "BS_01",
            "trieuChung": "Kiểm thử hồi quy RBAC",
            "chanDoan": "Hợp lệ quyền Bác sĩ",
        }
        assert requests.post(f"{BASE_URL}/records", json=payload, headers=patient_headers).status_code == 403
        assert requests.post(f"{BASE_URL}/records", json=payload, headers=admin_headers).status_code == 403
        assert requests.post(f"{BASE_URL}/records", json=payload, headers=doctor_headers).status_code == 201

    @allure.title("TC_REG_RBAC_07: Bác sĩ (JWT thật) bị chặn 403 nếu mạo danh mã bác sĩ khác khi tạo ca khám")
    @pytest.mark.security
    @pytest.mark.regression
    def test_reg_rbac_07_doctor_cannot_spoof_other_doctor_id(self, doctor_headers):
        payload = {
            "maBenhNhan": "BN_01",
            "maBacSi": "BS_02",
            "trieuChung": "Kiểm tra khớp claim maBacSi",
            "chanDoan": "Chặn mạo danh bác sĩ",
        }
        res = requests.post(f"{BASE_URL}/records", json=payload, headers=doctor_headers)
        assert res.status_code == 403, f"Phải chặn 403 khi maBacSi lệch claim JWT, nhận được {res.status_code}"

    @allure.title("TC_REG_RBAC_08: Bệnh nhân (JWT thật) xem được timeline của mình (200) nhưng bị chặn 403 khi xem hồ sơ người khác")
    @pytest.mark.security
    @pytest.mark.regression
    def test_reg_rbac_08_patient_timeline_ownership_isolation(self, patient_headers):
        res_own = requests.get(f"{BASE_URL}/patients/BN_01/record", headers=patient_headers)
        assert res_own.status_code == 200, f"Bệnh nhân BN_01 phải xem được hồ sơ của mình, nhận được {res_own.status_code}"

        res_other = requests.get(f"{BASE_URL}/patients/BN_02/record", headers=patient_headers)
        assert res_other.status_code == 403, f"Bệnh nhân BN_01 phải bị chặn 403 khi xem BN_02, nhận được {res_other.status_code}"

    @allure.title("TC_REG_RBAC_09: Từ chối 401 đối với JWT sai chữ ký (không chấp nhận token giả mạo)")
    @pytest.mark.security
    @pytest.mark.regression
    def test_reg_rbac_09_forged_signature_jwt_rejected(self):
        forged_jwt = _build_ephemeral_test_jwt("InvalidSecretKeyForNegativeVerification_32B!", "Admin", 300)
        headers = {"Authorization": f"Bearer {forged_jwt}"}
        assert requests.get(f"{BASE_URL}/doctors", headers=headers).status_code == 401
        assert requests.get(f"{BASE_URL}/patients", headers=headers).status_code == 401

    @allure.title("TC_REG_RBAC_10: Từ chối 401 đối với JWT đã hết hạn (exp)")
    @pytest.mark.security
    @pytest.mark.regression
    def test_reg_rbac_10_expired_jwt_rejected(self):
        expired_jwt = _build_ephemeral_test_jwt("MedicalRecordSystem_IsolatedTestSigningKey_2026!", "Doctor", -120)
        headers = {"Authorization": f"Bearer {expired_jwt}"}
        assert requests.get(f"{BASE_URL}/doctors", headers=headers).status_code == 401
        assert requests.get(f"{BASE_URL}/patients/BN_01/record", headers=headers).status_code == 401
