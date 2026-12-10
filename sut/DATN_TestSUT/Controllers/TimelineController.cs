using DATN_TestSUT.Models;
using DATN_TestSUT.Models.Data;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using System.Linq;

namespace DATN_TestSUT.Controllers
{
    [Route("api/v1")]
    [ApiController]
    [Authorize]
    public class TimelineController : ControllerBase
    {
        private readonly ApplicationDbContext _context;

        public TimelineController(ApplicationDbContext context)
        {
            _context = context;
        }

        [HttpGet("patients/{maBenhNhan}/record")]
        [Authorize(Roles = "Admin,Doctor,Patient")]
        public IActionResult GetPatientTimeline(string maBenhNhan)
        {
            if (User.IsInRole("Patient"))
            {
                var claimPatientId = User.FindFirst("maBenhNhan")?.Value;
                if (string.IsNullOrWhiteSpace(claimPatientId) ||
                    !string.Equals(claimPatientId, maBenhNhan, StringComparison.OrdinalIgnoreCase))
                {
                    return StatusCode(403, new { message = "Bạn không có quyền xem lịch sử khám của bệnh nhân khác." });
                }
            }

            try
            {
                var patient = _context.Patients.FirstOrDefault(p => p.MaBenhNhan == maBenhNhan);
                if (patient == null)
                {
                    return NotFound(new { message = "Không tìm thấy bệnh nhân." });
                }

                var records = _context.MedicalRecords
                    .Where(m => m.MaBenhNhan == maBenhNhan)
                    .OrderByDescending(m => m.NgayKham)
                    .Select(m => new
                    {
                        maCaKham = m.MaCaKham ?? "",
                        ngayKham = m.NgayKham,
                        maBacSi = m.MaBacSi ?? "",
                        chuyenKhoa = m.ChuyenKhoa ?? "",
                        trieuChung = m.TrieuChung ?? "",
                        chanDoan = m.ChanDoan ?? "",
                        ghiChuDonThuoc = m.GhiChuDonThuoc ?? ""
                    })
                    .ToList();

                return Ok(new
                {
                    patient = new
                    {
                        maBenhNhan = patient.MaBenhNhan ?? "",
                        soCCCD = patient.SoCCCD ?? "",
                        hoVaTen = patient.HoVaTen ?? "",
                        ngaySinh = patient.NgaySinh,
                        gioiTinh = patient.GioiTinh ?? "",
                        sdt = patient.Sdt ?? "",
                        diaChi = patient.DiaChi ?? ""
                    },
                    records = records
                });
            }
            catch (Exception ex)
            {
                return StatusCode(500, new { message = "Lỗi Server: " + ex.Message });
            }
        }

        [HttpPost("records")]
        [Authorize(Roles = "Doctor")]
        public IActionResult CreateMedicalRecord([FromBody] CreateRecordRequest request)
        {
            if (request == null ||
                string.IsNullOrWhiteSpace(request.MaBenhNhan) ||
                string.IsNullOrWhiteSpace(request.ChanDoan))
            {
                return BadRequest(new { message = "Thông tin ca khám không hợp lệ. Mã bệnh nhân và Chẩn đoán là bắt buộc!" });
            }

            var claimDoctorId = User.FindFirst("maBacSi")?.Value;
            if (!string.IsNullOrWhiteSpace(claimDoctorId) &&
                !string.IsNullOrWhiteSpace(request.MaBacSi) &&
                !string.Equals(claimDoctorId, request.MaBacSi, StringComparison.OrdinalIgnoreCase))
            {
                return StatusCode(403, new { message = "Không được phép tạo ca khám dưới mã bác sĩ khác." });
            }

            if (!string.IsNullOrEmpty(request.TrieuChung) && request.TrieuChung.Length > 2000)
            {
                return BadRequest(new { message = "Triệu chứng không được vượt quá 2000 ký tự." });
            }

            var doctor = _context.Doctors.FirstOrDefault(d => d.MaBacSi == request.MaBacSi);
            if (doctor == null)
            {
                return BadRequest(new { message = "Không tìm thấy thông tin Bác sĩ phụ trách." });
            }

            var newRecord = new MedicalRecord
            {
                MaCaKham = "MK_" + DateTime.Now.Ticks.ToString().Substring(10),
                NgayKham = DateTime.Now,
                MaBenhNhan = request.MaBenhNhan,
                MaBacSi = request.MaBacSi,
                TrieuChung = request.TrieuChung,
                ChanDoan = request.ChanDoan,
                GhiChuDonThuoc = request.GhiChuDonThuoc,
                ChuyenKhoa = doctor.ChuyenKhoa
            };

            _context.MedicalRecords.Add(newRecord);
            _context.SaveChanges();

            return StatusCode(201, new { message = "Thêm ca khám thành công!", data = newRecord });
        }
    }

    public class CreateRecordRequest
    {
        public string? MaBenhNhan { get; set; }
        public string? MaBacSi { get; set; }
        public string? TrieuChung { get; set; }
        public string? ChanDoan { get; set; }
        public string? GhiChuDonThuoc { get; set; }
    }
}
