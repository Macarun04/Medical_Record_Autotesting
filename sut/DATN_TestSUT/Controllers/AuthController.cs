using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Text;
using DATN_TestSUT.Models.Data;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.IdentityModel.Tokens;

namespace DATN_TestSUT.Controllers
{
    [Route("api/v1/auth")]
    [ApiController]
    public class AuthController : ControllerBase
    {
        private readonly ApplicationDbContext _context;
        private readonly IConfiguration _configuration;

        public AuthController(ApplicationDbContext context, IConfiguration configuration)
        {
            _context = context;
            _configuration = configuration;
        }

        [AllowAnonymous]
        [HttpPost("login")]
        public IActionResult Login([FromBody] LoginRequest request)
        {
            if (request == null || string.IsNullOrWhiteSpace(request.TenDangNhap) || string.IsNullOrWhiteSpace(request.MatKhau))
            {
                return BadRequest(new { message = "Thiếu thông tin đăng nhập." });
            }

            var user = _context.Users.FirstOrDefault(u =>
                u.TenDangNhap == request.TenDangNhap &&
                u.MatKhau == request.MatKhau);

            if (user == null)
            {
                return Unauthorized(new { message = "Sai tài khoản hoặc mật khẩu" });
            }

            string normalizedRole = user.VaiTro switch
            {
                "Admin" => "Admin",
                "Bác sĩ" => "Doctor",
                "Bệnh nhân" => "Patient",
                _ => string.Empty
            };

            if (string.IsNullOrEmpty(normalizedRole))
            {
                return BadRequest(new { message = "Lỗi hệ thống: Phân quyền không hợp lệ." });
            }

            var jwtToken = GenerateJwtToken(user, normalizedRole);

            if (normalizedRole == "Admin")
            {
                return Ok(new
                {
                    token = jwtToken,
                    vaiTro = user.VaiTro
                });
            }

            if (normalizedRole == "Doctor")
            {
                return Ok(new
                {
                    token = jwtToken,
                    vaiTro = user.VaiTro,
                    maBacSi = user.MaBacSi
                });
            }

            return Ok(new
            {
                token = jwtToken,
                vaiTro = user.VaiTro,
                maBenhNhan = user.MaBenhNhan
            });
        }

        private string GenerateJwtToken(User user, string normalizedRole)
        {
            var jwtKey = _configuration["Jwt:Key"]
                ?? Environment.GetEnvironmentVariable("JWT_SECRET_KEY")
                ?? "MedicalRecordSystem_IsolatedTestSigningKey_2026!";
            var jwtIssuer = _configuration["Jwt:Issuer"] ?? "MedicalRecordSystem.Auth";
            var jwtAudience = _configuration["Jwt:Audience"] ?? "MedicalRecordSystem.Client";

            var claims = new List<Claim>
            {
                new Claim(JwtRegisteredClaimNames.Sub, user.TenDangNhap),
                new Claim(JwtRegisteredClaimNames.Jti, Guid.NewGuid().ToString()),
                new Claim(ClaimTypes.Name, user.TenDangNhap),
                new Claim(ClaimTypes.Role, normalizedRole),
                new Claim("vaiTro", user.VaiTro)
            };

            if (!string.IsNullOrWhiteSpace(user.MaBacSi))
            {
                claims.Add(new Claim("maBacSi", user.MaBacSi));
            }

            if (!string.IsNullOrWhiteSpace(user.MaBenhNhan))
            {
                claims.Add(new Claim("maBenhNhan", user.MaBenhNhan));
            }

            var key = new SymmetricSecurityKey(Encoding.UTF8.GetBytes(jwtKey));
            var creds = new SigningCredentials(key, SecurityAlgorithms.HmacSha256);

            var token = new JwtSecurityToken(
                issuer: jwtIssuer,
                audience: jwtAudience,
                claims: claims,
                expires: DateTime.UtcNow.AddHours(2),
                signingCredentials: creds
            );

            return new JwtSecurityTokenHandler().WriteToken(token);
        }
    }

    public class LoginRequest
    {
        public string TenDangNhap { get; set; }
        public string MatKhau { get; set; }
    }
}
