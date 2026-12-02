# SPORTSHOP - Website đồ án chuyên ngành (Django 5.2 + PostgreSQL)

**Đề tài:** Xây dựng website thương mại điện tử bán dụng cụ thể thao tích hợp hệ thống gợi ý sản phẩm theo nhu cầu người dùng.

## A. Các chức năng đã viết trong bộ mã nguồn
- Giao diện responsive: trang chủ, sản phẩm, tìm kiếm/lọc, chi tiết sản phẩm, so sánh 2–3 sản phẩm cùng nhóm.
- Đăng ký, đăng nhập, đăng xuất; quyền khách hàng/quản trị qua Django Auth.
- Giỏ hàng trong session; đăng nhập khi đặt; COD mô phỏng, không thanh toán thực.
- Khách xem đơn của mình, hủy đơn khi đang chờ xác nhận.
- Admin quản lý danh mục, sản phẩm, thuộc tính, biến thể/SKU, giá, tồn kho, đơn hàng; trạng thái thay đổi bằng **Actions** trong danh sách đơn.
- Gợi ý vợt cầu lông/giày đá bóng: lọc bắt buộc trên SKU, chấm điểm tùy chọn trọng số bằng nhau, chọn mỗi Product một SKU, trả tối đa ba Product, giải thích và ghi giới hạn.
- Bộ bài test mẫu; xem `docs/ERD.mmd`, `docs/DANH_GIA.md`, `docs/LOI_THUONG_GAP.md`.

**CHƯA hoàn tất như một đồ án đã bảo vệ:** dữ liệu thật 60 sản phẩm và nguồn, ảnh sản phẩm có bản quyền, nhãn đánh giá độc lập, 30 tình huống thực nghiệm, số liệu thực đo, kiểm thử tải/đồng thời thật trên PostgreSQL, triển khai HTTPS/public. Lệnh `seed_demo` chỉ tạo **8 sản phẩm giả lập** để dễ chạy thử. Không dùng dữ liệu này để báo cáo độ chính xác thực tế.

## B. Cài đặt trực tiếp trong Visual Studio Code trên Windows

### Bước 1: Cài phần mềm
1. Python **3.12.x** từ https://www.python.org/downloads/ (đánh dấu Add Python to PATH).
2. Visual Studio Code từ https://code.visualstudio.com/; cài extension **Python** do Microsoft phát hành.
3. PostgreSQL **14+** và pgAdmin 4. Đặt mật khẩu cho tài khoản PostgreSQL `postgres` trong quá trình cài. Dùng cổng mặc định **5432** nếu chưa đổi.
4. Giải nén file ZIP `SportShop_DACN_VSCode.zip` vào nơi dễ tìm, ví dụ `D:\DACN\SportShop_DACN_VSCode`.

### Bước 2: Mở đúng thư mục dự án
VS Code → **File > Open Folder...** → chọn **SportShop_DACN_VSCode** (thư mục chứa file `manage.py`).
Chọn **Terminal > New Terminal**. Các lệnh bên dưới viết cho **PowerShell**.

### Bước 3: Tạo môi trường Python và cài thư viện
Dùng Python trong `.venv` trực tiếp để tránh lỗi ExecutionPolicy:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m django --version
```

Kết quả phải là phiên bản Django **5.2.x**. VS Code: `Ctrl+Shift+P` → `Python: Select Interpreter` → chọn `.venv\Scripts\python.exe`.

### Bước 4: Tạo database bằng pgAdmin 4
1. Mở pgAdmin 4 → kết nối server PostgreSQL bằng tài khoản `postgres`.
2. Mở **Query Tool** trong database `postgres` (không phải database mẫu nào khác).
3. Chạy **riêng** từng lệnh sau; chọn 1 lệnh, nhấn Run, sau đó mới chọn lệnh kế tiếp:

```sql
CREATE ROLE sportshop_user WITH LOGIN PASSWORD 'doi_mat_khau_nay';
```

```sql
CREATE DATABASE sportshop_db OWNER sportshop_user ENCODING 'UTF8';
```

**Quan trọng:** thay mật khẩu bằng mật khẩu mạnh tự chọn. Chỉ chạy mỗi câu lệnh một lần; nếu đã tồn tại thì không tạo lại. `CREATE DATABASE` không chạy trong transaction block. Khi xong, bấm Refresh tại mục Databases, sẽ thấy `sportshop_db`.

### Bước 5: Cấu hình `.env`
Trong VS Code terminal, chạy:

```powershell
Copy-Item .env.example .env
```

Mở `.env`, thay giá trị `DB_PASSWORD` đúng với mật khẩu tạo tại Bước 4. Giữ `DATABASE_ENGINE=postgresql`. Cũng hãy đặt giá trị `SECRET_KEY` riêng đủ dài cho máy của bạn; `.env` không được đưa lên Git.

### Bước 6: Tạo bảng Django trong PostgreSQL
Chạy trong VS Code terminal:

```powershell
.\.venv\Scripts\python.exe manage.py makemigrations catalog orders
.\.venv\Scripts\python.exe manage.py migrate
```

Kết quả: các bảng `catalog_category`, `catalog_product`, `catalog_productvariant`, `catalog_productfeature`, `catalog_productimage`, `orders_order`, `orders_orderitem`, cùng các bảng xác thực/mặc định xuất hiện trong pgAdmin.

**Lưu ý:** file ZIP chứa models.py chứ **không kèm migration tự sinh**. Bạn tạo chúng đúng một lần bằng `makemigrations` và commit migration lên Git để quản lý phiên bản sau đó.

### Bước 7: Tạo dữ liệu giả lập để có sản phẩm xem ngay

```powershell
.\.venv\Scripts\python.exe manage.py seed_demo
```

Kết quả: tạo hai danh mục, **8 sản phẩm giả lập** và SKU của chúng. Nếu chạy lần hai sẽ không tạo trùng theo slug/SKU, nhưng lệnh này không phải công cụ cập nhật toàn bộ dữ liệu đã nhập.

### Bước 8: Tạo tài khoản quản trị

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Nhập tên đăng nhập, email, mật khẩu. Mật khẩu không hiển thị khi gõ (bình thường).

### Bước 9: Chạy web

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Mở trình duyệt: http://127.0.0.1:8000/.

- Trang quản trị: http://127.0.0.1:8000/admin/.
- Danh sách sản phẩm: http://127.0.0.1:8000/products/.
- So sánh: chọn 2–3 sản phẩm trong danh sách → **So sánh đã chọn**.
- Gợi ý: http://127.0.0.1:8000/recommend/.
- Tài khoản khách: http://127.0.0.1:8000/accounts/register/.

Để dừng server: `Ctrl+C` trong Terminal.

### Bước 10: Kiểm tra các chức năng theo luồng thực tế
1. Trên trang `/recommend/`, chọn Vợt cầu lông, ngân sách 800000, trình độ Mới chơi, mục đích Tập luyện. Xem điểm và lý do của từng kết quả giả lập.
2. Chọn Giày đá bóng, ngân sách 800000, cỡ 42, sân TF; có thể thêm ưu tiên kiểu cổ/chất liệu.
3. Mở chi tiết sản phẩm → chọn SKU → thêm giỏ hàng.
4. Đăng ký tài khoản khách hàng → đăng nhập → đặt hàng COD mô phỏng → xem trạng thái tại `/orders/`.
5. Đăng nhập Admin → **Đơn hàng** → chọn đơn → chọn action **Xác nhận đơn đã chọn**; sau đó có thể chuyển sang đang giao, hoàn tất theo đúng thứ tự.
6. Tạo đơn khác đang chờ xác nhận; hủy từ tài khoản khách và kiểm tra tồn kho SKU đã tăng trở lại.
7. Thử mở `/orders/<id>/` của tài khoản khác để kiểm chứng khách không được xem đơn không thuộc quyền sở hữu.

### Bước 11: Chạy kiểm thử tự động
Lần đầu trên PostgreSQL, PostgreSQL user cần quyền tạo database kiểm thử. Trong Query Tool dưới tài khoản quản trị chạy nếu cần:

```sql
ALTER ROLE sportshop_user CREATEDB;
```

Sau đó trong VS Code terminal chạy:

```powershell
.\.venv\Scripts\python.exe manage.py test accounts catalog cart orders recommender
```

Nếu bạn chỉ muốn kiểm tra sơ bộ mà chưa cài PostgreSQL, có thể **tạm thời** sửa `.env` thành `DATABASE_ENGINE=sqlite`, chạy lại migration/seed/test để dùng SQLite. Khi làm đúng đề cương, trả về PostgreSQL; nhớ rằng SQLite không thay thế kiểm thử khóa bản ghi và hai đơn đồng thời trên PostgreSQL.

### Bước 12: Chuẩn bị báo cáo và sản phẩm cuối
1. Vẽ sơ đồ Use Case cho Khách, Quản trị; ERD tham khảo trong `docs/ERD.mmd`.
2. Chuẩn hóa dữ liệu thật theo nguồn (thông số, giá, size/SKU, nhãn), dự kiến **60 Product cơ sở** chia đều hai nhóm.
3. Thực hiện **10 tình huống phát triển + 20 tình huống đánh giá** độc lập với `docs/DANH_GIA.md`.
4. Kiểm thử G01–G07 và B01–B05 trong phụ lục báo cáo; lưu ảnh chụp, tình huống, kết quả mong đợi/kết quả thật.
5. Viết chương triển khai, kiểm thử, kết luận; nộp mã nguồn, database dump, `.env.example`, hướng dẫn và dữ liệu đã kiểm tra bản quyền.

## C. Cấu trúc tệp chính

```
SportShop_DACN_VSCode/
├── manage.py
├── requirements.txt
├── .env.example
├── db_setup.sql
├── config/            # settings, URL routing, ASGI, WSGI
├── accounts/          # đăng ký, đăng nhập Django Auth
├── catalog/           # danh mục, sản phẩm, SKU, dữ liệu mẫu
├── cart/              # giỏ trong session
├── orders/            # đặt COD, quản lý trạng thái, trừ/hoàn tồn kho
├── recommender/       # biểu mẫu nhu cầu, lọc và chấm điểm
├── templates/         # HTML các trang
├── static/css/main.css
├── static/js/main.js
├── docs/               # ERD, kế hoạch đánh giá, lỗi thường gặp
└── .vscode/            # cấu hình F5 debug
```

## D. Giải thích thuật toán gợi ý
- Loại sản phẩm trước, sau đó nhập ngân sách (và cỡ/sân với giày); các yêu cầu này **bắt buộc**.
- Lọc các SKU đúng điều kiện và đang có hàng trước khi tính điểm.
- Với Vợt: ưu tiên `level`/`purpose`; với Giày: ưu tiên `collar`/`material`.
- Điểm = `100 * số ưu tiên khớp / số ưu tiên đã chọn` (tương đương trọng số bằng nhau); thiếu thuộc tính ⇒ không cộng điểm nhưng không giảm mẫu số cho ứng viên khác.
- Chọn một SKU tốt nhất cho mỗi Product, rồi trả tối đa 3 Product khác nhau; nếu bằng điểm thì rẻ hơn đứng trước.
- Không có ưu tiên ⇒ không tính điểm, chỉ lọc và sắp giá. Không có sản phẩm ⇒ thông báo rõ, không tự nới ràng buộc.
- Giải thích được tạo từ dữ liệu đã kiểm tra, có ghi chú về tiêu chí ưu tiên không khớp hoặc chưa biết.

## E. Các giới hạn cần biết trước khi bảo vệ
- Đây là **bản mã nguồn khởi đầu để chạy và phát triển**, chưa phải một website thương mại đã triển khai công khai. Không có cổng thanh toán, vận chuyển thực tế, bảo vệ chống bot nâng cao, email xác thực, đồng bộ hãng sản phẩm.
- Cần kiểm tra hành vi concurrent checkout thật trên PostgreSQL; test trong ZIP chỉ bao phủ một phần tính đúng đắn chức năng.
- Demo không chứa sẵn 60 sản phẩm được kiểm chứng, và chưa có kết quả Precision@3 thực đo.
- Ảnh sản phẩm trong dữ liệu demo dùng emoji thay vì ảnh thương mại chưa được cấp phép.

## F. Tham khảo
- Django 5.2 tutorial: https://docs.djangoproject.com/en/5.2/intro/tutorial01/
- Django 5.2 PostgreSQL: https://docs.djangoproject.com/en/5.2/ref/databases/
- Django 5.2 transaction: https://docs.djangoproject.com/en/5.2/topics/db/transactions/
