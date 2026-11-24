# Practice 3 — Sunset middleware decorator

Project độc lập minh họa decorator `@deprecate_at(date)` theo bài Sunset middleware. Trước ngày sunset, endpoint cũ vẫn hoạt động và trả các header thông báo. Từ đúng thời điểm sunset trở đi, decorator không gọi view nữa và trả `410 Gone`.

## Hành vi

- `Sunset` chứa ngày giờ HTTP-date theo UTC.
- Trước sunset: trả response của view, giữ nguyên status code, thêm `Sunset`, `Deprecation: true` và `Link` tới successor.
- Tại hoặc sau sunset: trả `410 Gone`, gồm `error`, `sunset`, `use_instead`; thêm `Sunset` và `Link`.
- Mỗi request tới endpoint deprecated ghi một warning có method, path, địa chỉ client và trạng thái sunset.
- Ngày phải timezone-aware; thời gian so sánh được chuẩn hóa về UTC.

Header `Sunset` dùng HTTP-date GMT theo [RFC 8594](https://www.rfc-editor.org/rfc/rfc8594.html). Giá trị `Deprecation: true` được giữ theo đúng quy ước của slide bài tập.

Ngày mẫu trong `app.py` là `2026-12-31 23:59:59 UTC`. V1 chạy trước mốc này; sau mốc sẽ trả 410. Endpoint `/api/v2/users/{id}` là đường thay thế.

## Chạy

Từ thư mục `Week 9`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r practice3_sunset_middleware\requirements.txt
.\.venv\Scripts\python.exe -m practice3_sunset_middleware.app
```

Terminal khác:

```powershell
curl.exe -i http://127.0.0.1:5000/api/v1/users/1
curl.exe -i http://127.0.0.1:5000/api/v2/users/1
```

Test mô phỏng thời gian trước, đúng tại và sau sunset nên không cần chờ tới ngày hết hạn:

```powershell
.\.venv\Scripts\python.exe -m pytest -q practice3_sunset_middleware\tests
```

Để chạy toàn bộ test Week 9, dùng `python -m pytest -q` tại thư mục `Week 9`.
