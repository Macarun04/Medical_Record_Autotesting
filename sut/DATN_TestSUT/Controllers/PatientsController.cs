using DATN_TestSUT.Models;
using DATN_TestSUT.Models.Data;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using System;
using System.Linq;

namespace DATN_TestSUT.Controllers
{
    [Route("api/v1/patients")]
    [ApiController]
    [Authorize]
    public class PatientsController : ControllerBase
    {
        private readonly ApplicationDbContext _context;

        public PatientsController(ApplicationDbContext context)
        {
            _context = context;
        }

        [HttpGet("search")]
        [Authorize(Roles = "Admin,Doctor")]
        public IActionResult SearchPatient([FromQuery] string cccd)
        {
            if (string.IsNullOrEmpty(cccd) || cccd.Length != 12 || !cccd.All(char.IsDigit))
            {
                return BadRequest(new { message = "Số CCCD không đúng định dạng" });
            }

            var patient = _context.Patients.FirstOrDefault(p => p.SoCCCD == cccd);
            if (patient == null)
            {
                return NotFound(new { message = "Không tìm thấy hồ sơ bệnh nhân" });
            }

            return Ok(patient);
        }

        public class CreatePatientRequest
        {
            public string? SoCCCD { get; set; }
            public string? HoVaTen { get; set; }
            public DateTime NgaySinh { get; set; }
            public string? GioiTinh { get; set; }
            public string Sdt { get; set; }
            public string DiaChi { get; set; }
        }

        [HttpPost]
        [Authorize(Roles = "Admin,Doctor")]
        public IActionResult CreatePatient([FromBody] CreatePatientRequest request)
        {
            if (string.IsNullOrWhiteSpace(request.SoCCCD) ||
                string.IsNullOrWhiteSpace(request.HoVaTen) ||
                request.NgaySinh == default ||
                string.IsNullOrWhiteSpace(request.Sdt) ||
                string.IsNullOrWhiteSpace(request.DiaChi))
            {
                return BadRequest(new { message = "Thiếu thông tin bắt buộc (CCCD, Họ tên, Ngày sinh, SĐT, Địa chỉ)." });
            }

            bool isExist = _context.Patients.Any(p => p.SoCCCD == request.SoCCCD);
            if (isExist)
            {
                return StatusCode(409, new { message = "Số CCCD đã tồn tại trong hệ thống." });
            }

            Random rand = new Random();
            string newMaBenhNhan = "BN_" + DateTime.Now.ToString("HHmmssfff") + rand.Next(10, 99);

            var newPatient = new Patient
            {
                MaBenhNhan = newMaBenhNhan,
                SoCCCD = request.SoCCCD,
                HoVaTen = request.HoVaTen,
                NgaySinh = request.NgaySinh,
                GioiTinh = string.IsNullOrWhiteSpace(request.GioiTinh) ? "Khác" : request.GioiTinh,
                Sdt = request.Sdt,
                DiaChi = request.DiaChi,
            };

            _context.Patients.Add(newPatient);
            _context.SaveChanges();

            return Created("", new
            {
                maBenhNhan = newMaBenhNhan,
                message = "Tạo hồ sơ bệnh nhân thành công"
            });
        }

        [HttpGet]
        [Authorize(Roles = "Admin,Doctor")]
        public IActionResult GetAllPatients([FromQuery] string? search)
        {
            var query = _context.Patients.AsQueryable();

            if (!string.IsNullOrWhiteSpace(search))
            {
                query = query.Where(p => (p.HoVaTen != null && p.HoVaTen.Contains(search)) ||
                                         (p.SoCCCD != null && p.SoCCCD.Contains(search)));
            }

            var result = query.ToList();
            return Ok(result);
        }
    }
}
