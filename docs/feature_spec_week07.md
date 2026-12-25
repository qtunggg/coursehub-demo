# Feature spec Buổi 7 - Lọc lớp học phần trên GET /sections

## 1. Yêu cầu nghiệp vụ

Người dùng chọn "Chỉ hiện lớp còn chỗ". Lớp còn chỗ là lớp có `remaining > 0` trong kết quả
hiện tại của `GET /sections` (`remaining` do view `v_section_summary` tính, không tính lại ở Frontend).

Thêm hai query parameter **tùy chọn**. Thiếu tham số thì API giữ nguyên hành vi cũ để Frontend
và các test Buổi 5-6 tiếp tục chạy.

| Tham số | Kiểu | Mặc định | Ý nghĩa |
|---|---|---|---|
| `available_only` | boolean | `false` | `true` → chỉ giữ dòng `remaining > 0` |
| `course_code` | string | không có | so khớp đúng mã học phần, bỏ khoảng trắng đầu/cuối, không phân biệt hoa/thường |

Response không đổi: mảng JSON, mỗi phần tử có đúng `class_id, course_code, capacity, enrolled, remaining`,
thứ tự `ORDER BY class_id`.

## 2. Contract

| Request | Mong đợi |
|---|---|
| `GET /sections` | Danh sách và thứ tự như trước khi sửa; HTTP 200 |
| `GET /sections?available_only=true` | Chỉ các dòng `remaining > 0`; HTTP 200, có thể trả `[]` |
| `GET /sections?course_code=INT2204` | Chỉ lớp của INT2204; chấp nhận `int2204`, `" INT2204 "` |
| `GET /sections?course_code=INT2204&available_only=true` | Cả hai điều kiện cùng thỏa; không đổi tên trường |
| `GET /sections?course_code=INT9999` | HTTP 200 và `[]`, **không** đổi thành 404 |
| `GET /sections?available_only=maybe` | HTTP 422 (FastAPI validate boolean) |

## 3. Acceptance criteria

- **AC1** – Không tham số: kết quả cũ và thứ tự hiển thị được giữ nguyên.
- **AC2** – `available_only=true`: không còn lớp `remaining = 0` hoặc âm.
- **AC3** – `course_code` lọc đúng, không phân biệt hoa/thường, bỏ khoảng trắng đầu/cuối.
- **AC4** – Kết quả rỗng là `[]` + 200; không biến thành lỗi không tìm thấy.
- **AC5** – Không đổi bảng, view, dữ liệu, `POST /enrollments`, `DELETE /enrollments` hay HTTP 409.
- **AC6** – Bấm checkbox ở React tạo request có query parameter và nhận dữ liệu mới từ server;
  không chỉ lọc state tại client.

## 4. Ví dụ input → expected output (viết trước khi code)

```
INPUT: WEB-01 (INT2204, remaining=0)
       WEB-02 (INT2204, remaining=2)
       DM-01  (INT2205, remaining=1)

(không tham số)        -> [WEB-01, WEB-02, DM-01]
available_only=true    -> [WEB-02, DM-01]
course_code=int2204    -> [WEB-01, WEB-02]
combined               -> [WEB-02]
course_code=INT9999    -> []
```

## 5. Thiết kế

- `backend/app/section_filters.py`: hàm thuần `filter_sections(rows, *, course_code, available_only)`,
  giữ thứ tự nguồn, không sort, không sửa row, không mở connection.
- `GET /sections` giữ nguyên câu SQL cũ (đã có `WHERE remaining > 0` từ Buổi 3 khi
  `available_only=true`) rồi gọi `filter_sections` trước khi trả về.
- React: checkbox `onlyAvailable` dựng `/sections?available_only=true`, thêm vào dependency của
  `useEffect`; bỏ điều kiện lọc local `row.remaining > 0`.

**Giới hạn CSDL:** lọc `course_code` bằng Python vẫn đọc mọi dòng của view từ PostgreSQL. Với bảng lớn
cần đẩy `WHERE course_code = :course_code` + `LIMIT`/keyset xuống SQL bằng bind parameter, không nối chuỗi.
