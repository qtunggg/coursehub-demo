# CourseHub Demo

Project thực hành học phần **Cơ sở dữ liệu Web và hệ thống thông tin**: tra cứu và đăng ký lớp học phần.

```
Browser → Nginx (React build, :8080) → /api/... → FastAPI (backend:8000) → PostgreSQL (host)
```

## Cấu trúc

```
backend/app/main.py             FastAPI routes (transaction + row lock cho POST/DELETE)
backend/app/section_filters.py  Bộ lọc GET /sections (Buổi 7)
backend/app/demo_guard.py       DEMO_READ_ONLY=1 chặn method ghi (tùy chọn, mặc định tắt)
backend/tests/                  pytest (không cần database)
frontend/                       React + Vite, Nginx reverse proxy /api
database/                       schema, seed, view, migrations
scripts/smoke_release.py        smoke test read-only qua Nginx
docs/                           ghi chú từng buổi, spec và release notes Buổi 7
```

## Chạy

Yêu cầu: Python 3.13+, Node 22.12+, Docker Desktop, PostgreSQL trên máy host đã có database `coursehub`
(chạy `database/01_schema.sql`, `02_seed.sql`, `04_views.sql`, `database/migrations/001_*.sql`, `002_*.sql`).

```bash
# Backend test
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -q

# Frontend test + build
cd frontend && npm ci && npm test && npm run build && cd ..

# Tích hợp bằng Docker (KHÔNG commit file .env.docker)
cp backend/.env.docker.example backend/.env.docker   # điền DB_USER / DB_PASSWORD
docker compose up --build
# UI:  http://127.0.0.1:8080
# API: http://127.0.0.1:8080/api/sections?available_only=true

# Smoke test (terminal khác)
python scripts/smoke_release.py
```

Chạy không Docker: `python -m uvicorn backend.app.main:app --reload` (cần `backend/.env`) và
`npm run dev` trong `frontend/` (http://127.0.0.1:5173).

## API GET /sections (Buổi 7)

| Request | Kết quả |
|---|---|
| `GET /sections` | 200, mọi lớp, thứ tự `class_id` |
| `GET /sections?available_only=true` | 200, chỉ `remaining > 0` (có thể `[]`) |
| `GET /sections?course_code=int2204` | 200, lớp của INT2204 (trim, không phân biệt hoa/thường) |
| `GET /sections?course_code=INT9999` | 200, `[]` |

## Bảo mật

Chưa có authentication/authorization: ô mã sinh viên chỉ chọn dữ liệu demo. Không đưa dữ liệu thật lên Internet.
Public demo (nếu có) phải dùng database giả riêng và đặt `DEMO_READ_ONLY=1` ở Backend.

## Tài liệu
- `docs/feature_spec_week07.md`, `docs/week07_notes.md`, `docs/release_notes_v0.7.0-rc1.md`
- Ghi chú Buổi 2–6 trong `docs/`
