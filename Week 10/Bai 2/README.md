# Week 10 - Bài 2: Bảo vệ API auth + CRUD

Thư mục `Week 6` trong repo chỉ có [OpenAPI](../../Week%206/openapi.yaml) và [security audit](../../Week%206/SecurityAudit.md), không có mã Flask chạy được. Bài này dựng API bài viết theo các tài nguyên `/auth/login` và `/posts` của tài liệu đó, rồi áp dụng bốn lớp bảo vệ:

| Lớp | Cách áp dụng | Kết quả `curl` đã chạy |
| --- | --- | --- |
| Auth | Bearer token có chữ ký, hết hạn sau 15 phút; mọi thao tác `/posts` yêu cầu token | Không có token: `401`; token hợp lệ: CRUD thành công |
| Talisman | Ép HTTPS mặc định, CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff` | HTTP mặc định: `302` sang HTTPS; khi chạy local, các header có mặt trên response |
| Flask-Limiter | Tối đa 3 lần đăng nhập/phút/IP, giới hạn mặc định 60 request/phút | Bốn lần đăng nhập sai: `401`, `401`, `401`, `429` |
| Input validation | Marshmallow kiểm tra JSON, kiểu, trường bắt buộc, độ dài và trường lạ | `title` chỉ có khoảng trắng: `400 VALIDATION_ERROR` |

API hỗ trợ `GET /posts`, `POST /posts`, `GET /posts/<id>`, `PUT /posts/<id>`, `PATCH /posts/<id>` và `DELETE /posts/<id>`. Dữ liệu bài viết và bộ đếm rate limit nằm trong bộ nhớ để dễ chạy bài lab; khởi động lại server sẽ xóa chúng.

## Khởi động trên Windows PowerShell

Từ thư mục `Week 10/Bai 2`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:APP_SECRET_KEY = 'replace-with-a-long-random-secret'
$env:DEMO_EMAIL = 'student@example.com'
$env:DEMO_PASSWORD = 'DemoPassword123!'
$env:LOCAL_HTTP = '1'
.\.venv\Scripts\python.exe app.py
```

`LOCAL_HTTP=1` chỉ dùng để gọi `curl` qua HTTP trên máy cá nhân. Bỏ biến này khi đặt ứng dụng sau một reverse proxy có HTTPS; Talisman sẽ chuyển request HTTP sang HTTPS. Demo chỉ có một tài khoản lấy từ biến môi trường, không phải hệ thống người dùng cho production.

## Lệnh curl kiểm tra bốn lớp

Chạy trong **terminal PowerShell thứ hai**. Các lệnh gửi JSON qua stdin để giữ nguyên dấu nháy khi dùng `curl.exe` trên Windows.

### 1. Auth

```powershell
curl.exe -i http://127.0.0.1:5001/posts
```

Kết quả đã chạy: `HTTP/1.1 401 UNAUTHORIZED`, body `{"code":"UNAUTHORIZED","message":"Bearer token required"}`.

Lấy token để thử các thao tác được phép:

```powershell
$login = '{"email":"student@example.com","password":"DemoPassword123!"}' | curl.exe -sS -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:5001/auth/login | ConvertFrom-Json
$auth = "Authorization: Bearer $($login.access_token)"
curl.exe -i -H $auth http://127.0.0.1:5001/posts
```

### 2. Talisman

```powershell
curl.exe -D - -o NUL http://127.0.0.1:5001/health
```

Kết quả đã chạy trên local: `200 OK`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'` và `Referrer-Policy: no-referrer`. Nếu bỏ `LOCAL_HTTP=1` rồi khởi động lại server, cùng lệnh trả `302 FOUND` với `Location: https://127.0.0.1:5001/health`. Server phát triển không phục vụ TLS ở địa chỉ này; cần reverse proxy HTTPS cho môi trường triển khai.

### 3. Input validation

```powershell
'{"title":"   ","content":"Test"}' | curl.exe -i -H $auth -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:5001/posts
```

Kết quả đã chạy: `400 BAD REQUEST`, body chứa `"code":"VALIDATION_ERROR"` và `"title":["Must not be blank."]`.

### 4. Flask-Limiter

Khởi động lại server trước bước này để đặt lại bộ đếm trong bộ nhớ, rồi chạy:

```powershell
1..4 | ForEach-Object {
    '{"email":"student@example.com","password":"wrong"}' | curl.exe -sS -o NUL -w 'HTTP %{http_code}' -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:5001/auth/login
    Write-Output ''
}
```

Kết quả đã chạy:

```text
HTTP 401
HTTP 401
HTTP 401
HTTP 429
```

Response `429` có `X-RateLimit-Limit: 3` và `Retry-After`.

## Kiểm tra CRUD với token hợp lệ

Sau khi đăng nhập và gán `$auth` như trên, chạy trên server mới khởi động:

```powershell
'{"title":"First post","content":"Hello"}' | curl.exe -i -H $auth -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:5001/posts
curl.exe -i -H $auth http://127.0.0.1:5001/posts/1
'{"title":"Updated post"}' | curl.exe -i -X PATCH -H $auth -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:5001/posts/1
curl.exe -i -X DELETE -H $auth http://127.0.0.1:5001/posts/1
```

Kết quả đã chạy lần lượt: `201 CREATED`, `200 OK`, `200 OK`, `204 NO CONTENT`.
