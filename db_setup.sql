-- CHAY TUNG LENH TRONG pgAdmin Query Tool (database postgres).
-- Thay mat khau ben duoi, sau do ghi trung vao .env.
-- CREATE DATABASE khong chay ben trong BEGIN/COMMIT.
CREATE ROLE sportshop_user WITH LOGIN PASSWORD 'doi_mat_khau_nay';
CREATE DATABASE sportshop_db OWNER sportshop_user ENCODING 'UTF8';
