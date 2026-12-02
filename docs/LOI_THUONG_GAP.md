# Xử lý lỗi trên Windows + VS Code

**`py` not recognized**: cài Python 3.12, chọn "Add python.exe to PATH", mở lại VS Code rồi chạy `py -3.12 --version`.

**Không kích hoạt được `.venv` trong PowerShell**: mở Command Prompt trong terminal rồi dùng `.venv\Scripts\activate.bat`, hoặc dùng trực tiếp `.venv\Scripts\python.exe` mà không kích hoạt.

**`ModuleNotFoundError: No module named django`**: dùng đúng môi trường ảo; VS Code: `Ctrl+Shift+P > Python: Select Interpreter > .venv\Scripts\python.exe`; kiểm tra `python -m django --version`.

**`connection refused` ở 5432**: PostgreSQL chưa chạy hoặc nhầm cổng; vào Windows Services khởi động dịch vụ PostgreSQL, kiểm tra kết nối qua pgAdmin.

**`password authentication failed`**: mật khẩu `sportshop_user` trong `.env` không trùng mật khẩu khi `CREATE ROLE`.

**`database ... does not exist`**: chưa chạy `CREATE DATABASE` ở Query Tool, hoặc cấu hình `DB_NAME` không trùng.

**`relation ... does not exist`**: chưa chạy `python manage.py makemigrations` và `python manage.py migrate`.

**`NoReverseMatch`**: chưa chép đủ các tệp URL của dự án, hoặc thay đổi tên `app_name`.

**Hình ảnh sản phẩm thiếu**: demo dùng emoji làm ảnh placeholder, sau có thể nhập URL ảnh hợp lệ và nguồn bản quyền phù hợp trong Admin.

**Lỗi không tạo được PostgreSQL test database**: người dùng DB cần quyền `CREATEDB` cho test, hoặc chạy kiểm thử sơ bộ với `DATABASE_ENGINE=sqlite`; kiểm thử đồng thời thực tế phải thực hiện trên PostgreSQL.
