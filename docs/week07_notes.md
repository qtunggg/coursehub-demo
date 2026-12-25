# CourseHub Week 07 - Release Candidate

## Spec / Implementation
- Branch: `week07-release-candidate` (tạo từ `week_6`, CI của `week_6` đang xanh)
- PR: `week07-release-candidate` → `main` · Reviewer: qtunggg (tự review Files changed) · CI: xanh trước khi merge
- Spec: `docs/feature_spec_week07.md`
- Feature: thêm `course_code` và giữ `available_only` (tùy chọn) cho `GET /sections`; checkbox React gọi API có query.

| AC | Kết quả | Bằng chứng |
|---|---|---|
| AC1 không tham số giữ nguyên | PASS | `test_default_preserves_current_response_and_order`, `test_no_params_keeps_old_list_order_and_fields`; HTTP thật trả DM-01, PY-01, WEB-01, WEB-02 |
| AC2 available_only | PASS | unit + HTTP test; HTTP thật trả PY-01, WEB-01, WEB-02 (đều remaining > 0) |
| AC3 course_code hoa/thường, trim | PASS | `?course_code=%20int2204%20` → WEB-01, WEB-02 |
| AC4 rỗng là 200 + [] | PASS | `?course_code=INT9999` → `200 []` |
| AC5 không đổi schema / POST / DELETE / 409 | PASS | diff chỉ chạm route GET /sections; regression 404/409 bên dưới |
| AC6 checkbox gửi query | PASS | Network trình duyệt (UI :8081): tick → `GET /api/sections?available_only=true` 200; bỏ tick → `GET /api/sections` 200; log backend khớp |

Diff quan trọng:
- `backend/app/section_filters.py` (mới): một list comprehension, 2 điều kiện nối bằng `and`.
  `(course_code or "")` để `None` không lỗi `.strip()`; `not code` → bỏ qua lọc mã;
  `not available_only` → giữ cả lớp remaining = 0. Không sort nên thứ tự `ORDER BY class_id` giữ nguyên.
- `backend/app/main.py`: chỉ thêm tham số `course_code` vào `list_sections` và gọi `filter_sections` trước `return`.
  Không đổi SQL, POST, DELETE, `FOR UPDATE`, transaction.
- `frontend/src/App.jsx`: dựng `sectionsPath`, thêm `onlyAvailable` vào dependency của `useEffect`, bỏ lọc local.

## Testing
- `python -m pytest backend/tests -q`: **20 passed**
  (3 OpenAPI contract Buổi 6 + 6 unit `test_section_filters.py` + 7 HTTP `test_sections_route.py` + 4 `test_demo_guard.py`).
- Bài 2 (đột biến): đổi `> 0` thành `>= 0` → **2 failed** (`test_available_only_excludes_full_sections`,
  `test_combined_filters`), 18 passed. Đã khôi phục `> 0`, chạy lại 20 passed.
  Ghi chú: HTTP route test không đỏ vì câu SQL vẫn còn `WHERE remaining > 0` → lớp SQL vẫn bảo vệ.
- `npm test`: **8/8 pass** · `npm run build`: **PASS** (vite, ~150 kB JS).
- Compose: `docker compose up --build` → backend `healthy`, frontend `Up`.
  Máy dev có project khác chiếm 8000/8080 nên chạy với override cổng 8001/8081 (không commit).
- Smoke: `python scripts/smoke_release.py --base-url http://127.0.0.1:8081`
  ```
  PASS GET /api/health (HTTP 200 + JSON object)
  PASS GET /api/sections?available_only=true (3 lớp)
  ```

### Luồng HTTP → log → SQL → UI (tái hiện được)
1. Browser/curl: `GET http://127.0.0.1:8080/api/sections?course_code=int2204&available_only=true`
2. Nginx `location /api/` → `proxy_pass http://backend:8000/;` → `GET /sections?course_code=int2204&available_only=true`
3. Log backend: `"GET /sections?course_code=int2204&available_only=true HTTP/1.1" 200 OK`
4. SQL đối chiếu:
   ```sql
   SELECT class_id, course_code, capacity, enrolled, remaining
   FROM v_section_summary
   WHERE remaining > 0 AND course_code = 'INT2204'
   ORDER BY class_id;
   -- WEB-01 3 2 1 | WEB-02 2 0 2 (theo dữ liệu hiện tại)
   ```
5. Response: `[WEB-01, WEB-02]` – trùng SQL; UI bảng lớp hiển thị đúng hai dòng khi tick checkbox và tìm "INT2204".

### Regression (PostgreSQL trên host, dữ liệu hiện tại)
| Kịch bản | Kết quả |
|---|---|
| GET /sections mặc định | 200, 4 lớp, đúng 5 trường, thứ tự class_id |
| GET /sections?available_only=true | 200, 3 lớp, remaining > 0 |
| GET /sections?available_only=maybe | 422 |
| POST SV không tồn tại 99999999 | 404 `Khong tim thay sinh vien` |
| POST trùng 22000001 / WEB-01 | 409 `Sinh vien da dang ky lop nay` |
| POST lớp hết chỗ 22000004 / DM-01 | 409 `Lop hoc phan da het cho` |
| DELETE đăng ký không có 22000004 / WEB-02 | 404 |
| GET /students/99999999/enrollments | 404 |
| Số dòng `enrollments` sau khi chạy | 5 (không đổi) |
| POST 22000004 / WEB-02 (qua Nginx) | 201; lặp lại → 409 `Sinh vien da dang ky lop nay` |
| SQL sau POST | `enrollment_events`: (22000004, WEB-02, CREATED, api, demo); WEB-02 enrolled 0 → 1 |
| DELETE 22000004 / WEB-02 | 204 (không body); lần 2 → 404 |
| SQL sau DELETE | `enrollment_events`: (22000004, WEB-02, CANCELLED, api, demo); `enrollments` trở về 5 dòng |
| 409 tranh suất cuối RACE-01 (capacity 1, 2 request đồng thời) | 22000002 → 201, 22000004 → 409 `Lop hoc phan da het cho`; RACE-01 enrolled 1 / remaining 0 → không over-enroll |

Baseline: DB local ban đầu thiếu `enrollment_events` (migration Buổi 5 chưa chạy trên máy này), nên POST/DELETE
thành công sẽ lỗi 500. Đã chạy các migration **có sẵn** của project `001_add_enrollment_events.sql`,
`002_add_note_to_enrollment_events.sql` (có file rollback) và `08_week04_demo_setup.sql` (lớp RACE-01).
Buổi 7 không thêm migration mới, không reset dữ liệu demo.

## AI / Security
- Đề xuất AI đã dùng: helper `filter_sections` + 6 unit test theo spec. Xác minh bằng chạy pytest,
  test đột biến `>= 0` (đỏ đúng 2 test) và HTTP thật qua Nginx.
- Đề xuất / hướng đã từ chối:
  - Bỏ `WHERE remaining > 0` trong SQL để "chỉ lọc bằng Python" → giữ lại vì đó là SQL đã có từ Buổi 3,
    giúp PostgreSQL trả ít dòng hơn; spec yêu cầu không đổi câu truy vấn.
  - Chạy migration/seed lại để có dữ liệu "đẹp" cho 201/204 → không làm, vì Buổi 7 cấm đổi schema/reset dữ liệu.
  - Giữ `httpx` cho TestClient → đổi sang `httpx2` vì Starlette báo `StarletteDeprecationWarning`.
- Demo có auth? **Không**. Read-only? Có middleware `DEMO_READ_ONLY` (mặc định 0, test 403 cho POST/DELETE).
  Dữ liệu demo là dữ liệu giả (example.com). Không public lên Internet.
- Đã kiểm tra `git check-ignore`: `backend/.env`, `backend/.env.docker` bị ignore; không có secret trong commit.

## Release / Demo
- URL local: http://127.0.0.1:8080 (API: http://127.0.0.1:8080/api/sections)
- Public URL: không có (không deploy)
- Release notes: `docs/release_notes_v0.7.0-rc1.md`
- Tag `v0.7.0-rc1`: tạo **sau khi** PR được review, CI xanh và merge vào `main`.
- Lệnh dựng lại:
  ```
  python -m pip install -r backend/requirements-dev.txt
  python -m pytest backend/tests -q
  cd frontend && npm ci && npm test && npm run build && cd ..
  cp backend/.env.docker.example backend/.env.docker   # điền user/password thật
  docker compose up --build
  python scripts/smoke_release.py
  ```
