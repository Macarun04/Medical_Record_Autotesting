using DATN_TestSUT.Models;
using DATN_TestSUT.Models.Data;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using System.Linq;

namespace DATN_TestSUT.Controllers
{
    [Route("api/v1/doctors")]
    [ApiController]
    [Authorize]
    public class DoctorsController : ControllerBase
    {
        private readonly ApplicationDbContext _context;

        public DoctorsController(ApplicationDbContext context)
        {
            _context = context;
        }

        [HttpGet]
        [Authorize(Roles = "Admin,Doctor,Patient")]
        public IActionResult GetDoctors([FromQuery] string? chuyenKhoa)
        {
            var query = _context.Doctors.AsQueryable();

            if (!string.IsNullOrWhiteSpace(chuyenKhoa))
            {
                query = query.Where(d => d.ChuyenKhoa != null && d.ChuyenKhoa.ToLower() == chuyenKhoa.ToLower());
            }

            var result = query.Select(d => new
            {
                maBacSi = d.MaBacSi,
                hoVaTen = d.TenBacSi,
                chuyenKhoa = d.ChuyenKhoa
            }).ToList();

            return Ok(result);
        }

        [HttpPost]
        [Authorize(Roles = "Admin")]
        public IActionResult CreateDoctor([FromBody] Doctor model)
        {
            if (string.IsNullOrWhiteSpace(model.MaBacSi) || string.IsNullOrWhiteSpace(model.TenBacSi) || string.IsNullOrWhiteSpace(model.ChuyenKhoa))
            {
                return BadRequest(new { message = "Thiếu các trường thông tin bắt buộc" });
            }

            var existingDoctor = _context.Doctors.FirstOrDefault(d => d.MaBacSi == model.MaBacSi);
            if (existingDoctor != null)
            {
                return Conflict(new { message = "Mã bác sĩ đã tồn tại" });
            }

            var newDoctor = new Doctor
            {
                MaBacSi = model.MaBacSi,
                TenBacSi = model.TenBacSi,
                ChuyenKhoa = model.ChuyenKhoa
            };

            _context.Doctors.Add(newDoctor);
            _context.SaveChanges();

            return StatusCode(201, new
            {
                message = "Tạo bác sĩ thành công",
                data = new { maBacSi = newDoctor.MaBacSi }
            });
        }
    }
}
