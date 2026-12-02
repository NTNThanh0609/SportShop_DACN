# SPORTSHOP - BAT DAU TRONG VS CODE (WINDOWS)

Day la ban huong dan thao tac rut gon, lam theo thu tu tu 1 den 15. Xem README.md de doc ban huong dan tieng Viet day du co dau.

## 1. Cai cong cu
- Python 3.12, Visual Studio Code va extension Python (Microsoft).
- PostgreSQL 14+ va pgAdmin 4. Nho mat khau postgres va cong (thuong 5432).

## 2. Giai nen va mo dung thu muc
- Giai nen ZIP vao D:\\DACN (hoac thu muc ban tu chon).
- Trong VS Code: File > Open Folder, chon thu muc SportShop_DACN_VSCode CO file manage.py.
- Terminal > New Terminal, chon PowerShell.
- Kiem tra: Get-ChildItem manage.py

## 3. Tao moi truong va cai Django
```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m django --version
```
Neu PowerShell chan Activate.ps1, KHONG can activate; goi truc tiep .venv\Scripts\python.exe nhu tren.
Trong VS Code: Ctrl+Shift+P > Python: Select Interpreter > .venv\Scripts\python.exe.

## 4. Tao PostgreSQL database trong pgAdmin 4
Mo database postgres > Query Tool, chay HAI LENH RIENG, lan luot:
```sql
CREATE ROLE sportshop_user WITH LOGIN PASSWORD 'doi_mat_khau_nay';
```
```sql
CREATE DATABASE sportshop_db OWNER sportshop_user ENCODING 'UTF8';
```
Khong chay CREATE DATABASE trong transaction block. Neu role/database da co, bo qua lenh tao lai.

## 5. Cau hinh ket noi
```powershell
Copy-Item .env.example .env
```
Mo file .env va sua DB_PASSWORD giong buoc 4. Giu DATABASE_ENGINE=postgresql; kiem tra DB_NAME=sportshop_db, DB_USER=sportshop_user, DB_HOST=127.0.0.1, DB_PORT=5432. Thay SECRET_KEY bang chuoi bi mat rieng. KHONG chia se file .env.

## 6. Kiem tra config va tao bang
```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations catalog orders
.\.venv\Scripts\python.exe manage.py migrate
```
Mo pgAdmin 4 > sportshop_db > Schemas > public > Tables. Neu khong thay cac bang moi, bam Refresh.

## 7. Tao 8 san pham GIAP LAP de demo
```powershell
.\.venv\Scripts\python.exe manage.py seed_demo
```

## 8. Tao admin
```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

## 9. Chay website
```powershell
.\.venv\Scripts\python.exe manage.py runserver
```
Mo http://127.0.0.1:8000/ va http://127.0.0.1:8000/admin/. Dung server: Ctrl+C.

## 10. Xem cac trang can co
- Trang chu: /
- San pham: /products/
- Chon 2-3 san pham cung nhom de so sanh.
- Dang ky: /accounts/register/
- Gio hang: /cart/
- Theo doi don: /orders/
- Goi y theo nhu cau: /recommend/
- Quan tri: /admin/

## 11. Luong demo mua hang
Vao /products/ > chon Product > chon SKU, so luong > Them gio > Dang ky/dang nhap > Dat hang COD mo phong > Xem don. Qua /admin/ > Orders > chon don > Action xac nhan/chuyen dang giao/hoan tat. Tao mot don khac de thu huy va hoan ton.

## 12. Luong demo goi y
- Vot cau long: budget 800000, level beginner, purpose practice.
- Giay: budget 800000, size 42, surface TF, collar low, material synthetic.
- Kiem tra toi da 3 Product khac nhau, diem, li do, rang buoc va luu y.

## 13. Mo file nao de lap trinh tiep
- Giao dien chung: templates/base.html va static/css/main.css.
- Danh sach/chi tiet/so sanh: templates/catalog/, catalog/views.py, catalog/models.py.
- Dang ky/dang nhap: accounts/.
- Gio hang: cart/.
- Dat hang, huy don, ton kho: orders/services.py, orders/views.py.
- Form goi y: recommender/forms.py; thuat toan: recommender/services.py.
- Quan tri: catalog/admin.py va orders/admin.py.
- Schema ERD: docs/ERD.mmd.

## 14. Chay tests
Neu PostgreSQL tu choi tao test database: trong pgAdmin Query Tool cua tai khoan postgres chay:
```sql
ALTER ROLE sportshop_user CREATEDB;
```
Sau do trong terminal:
```powershell
.\.venv\Scripts\python.exe manage.py test accounts catalog cart orders recommender
```
Sau khi test, co the thu hoi quyen tao database voi:
```sql
ALTER ROLE sportshop_user NOCREATEDB;
```
Can thuc hien them kiem thu dong thoi (hai khach mua mon ton cuoi) tren PostgreSQL that.

## 15. De hoan thanh dung bao cao do an
- Thay du lieu demo bang khoang 60 san pham co nguon, chia hai nhom vot cau long va giay da bong; SKU tinh rieng.
- Nhan thuoc tinh va can cu, anh co quyen su dung, ghi ngay thu thap.
- Tao 10 tinh huong dieu chinh quy tac + 20 tinh huong danh gia doc lap.
- Do Precision@3 dung quy tac trong bao cao va doi chieu xep theo gia.
- Kiem tra nhom G01-G07 va B01-B05; chup anh minh chung; xuat SQL database va nop ma nguon.
- Chi demo COD va trang thai giao hang; khong can cong thanh toan truc tuyen hoac don vi van chuyen that.

## Loi thuong gap
- 'py' not recognized: cai Python 3.12 va mo lai VS Code.
- 'No module named django': cai requirements bang .venv\Scripts\python.exe.
- 'password authentication failed': DB_PASSWORD trong .env sai.
- 'connection refused': PostgreSQL service hoac cong 5432 chua dung.
- 'relation ... does not exist': chua migrate.
- 'no such table': kiem tra DATABASE_ENGINE; khong tranh dung sqlite va postgres.

Can chu y: Day la bo code MVP/demonstration theo de cuong, chua co san 60 san pham thuc te, chua co ket qua do do chinh xac thuc nghiem va chua deploy HTTPS. Khong tu nhan da test end-to-end neu ban chua chay tren may cua minh.
