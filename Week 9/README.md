# Week 9 — API Versioning với Flask

Tài liệu này trình bày bốn bài thực hành trong Week 9. Mỗi bài là một demo độc lập, minh họa versioning, quản lý vòng đời API hoặc blue-green routing.

## Image 1 — URI Path Versioning với Flask Blueprint

![Image 1 — URI Path Versioning](image1.png)

### Mục tiêu

Mỗi phiên bản có URL riêng. Blueprint v1 giữ schema cũ với trường full_name; Blueprint v2 trả first_name và last_name riêng.

| Method | Endpoint | Phiên bản | Kết quả |
|---|---|---|---|
| GET | /api/v1/users/{id} | v1 | id, full_name, email |
| GET | /api/v2/users/{id} | v2 | id, first_name, last_name, email |
| POST | /api/v2/users | v2 | Tạo user, trả 201 và Location |

Dữ liệu chung nằm ở blueprints/users_data.py. Response v1 có Sunset và Link tới phiên bản kế tiếp. OpenAPI spec của Practice 1 nằm tại openapi.yaml.

Chạy Practice 1 từ thư mục Week 9:

```powershell
.\.venv\Scripts\python.exe -m app
```

Thử hai schema:

```powershell
curl.exe -i http://127.0.0.1:5000/api/v1/users/1
curl.exe -i http://127.0.0.1:5000/api/v2/users/1
```

V1 trả dạng JSON:

```json
{"id":1,"full_name":"Văn Nguyễn","email":"a@vnu.vn"}
```

V2 trả dạng JSON:

```json
{"id":1,"first_name":"Văn","last_name":"Nguyễn","email":"a@vnu.vn"}
```

## Image 2 — Header Versioning với decorator

![Image 2 — Header Versioning](image2.png)

### Mục tiêu

Tất cả phiên bản dùng cùng URL GET /users/{id}. Client chọn schema bằng request header X-API-Version. Response hợp lệ cho biết phiên bản đã dùng qua X-API-Version-Served.

| X-API-Version | Schema được trả |
|---|---|
| Không gửi | v2, phiên bản ổn định mới nhất |
| 1 | full_name |
| 2 | first_name, last_name |
| 2024-06-20 | Schema hiện tại của v2 |
| Giá trị khác | HTTP 400, không fallback |

Decorator api_version kiểm tra header trước khi gọi endpoint. Practice 2 nằm riêng tại practice2_header_versioning/ để không ghi đè ứng dụng Blueprint của Practice 1.

Chạy từ thư mục Week 9:

```powershell
.\.venv\Scripts\python.exe -m practice2_header_versioning.app
```

Thử các version:

```powershell
curl.exe -i http://127.0.0.1:5000/users/1
curl.exe -i -H "X-API-Version: 1" http://127.0.0.1:5000/users/1
curl.exe -i -H "X-API-Version: 2" http://127.0.0.1:5000/users/1
curl.exe -i -H "X-API-Version: 2024-06-20" http://127.0.0.1:5000/users/1
curl.exe -i -H "X-API-Version: 99" http://127.0.0.1:5000/users/1
```

Request cuối trả HTTP 400 với body {"error":"unsupported version"}.

## Image 3 — Sunset middleware với decorator

### Mục tiêu

Decorator @deprecate_at(date) thông báo endpoint v1 sắp ngừng hoạt động. Trước sunset, endpoint vẫn chạy và trả Sunset, Deprecation: true, Link tới endpoint thay thế. Tại hoặc sau sunset, decorator không gọi view và trả HTTP 410 Gone. Mỗi request được ghi warning log.

Practice 3 nằm riêng tại practice3_sunset_middleware/. Ngày mẫu trong app.py là 2026-12-31 23:59:59 UTC. Endpoint /api/v2/users/{id} là phiên bản thay thế.

Chạy từ thư mục Week 9:

```powershell
.\.venv\Scripts\python.exe -m practice3_sunset_middleware.app
```

Thử endpoint cũ và endpoint thay thế:

```powershell
curl.exe -i http://127.0.0.1:5000/api/v1/users/1
curl.exe -i http://127.0.0.1:5000/api/v2/users/1
```

Bài test mô phỏng đồng hồ trước, tại và sau sunset nên không cần chờ ngày hết hạn. Xem practice3_sunset_middleware/README.md để biết chi tiết decorator và lệnh test riêng.

## Practice 4 — Blue-Green Routing với Gateway

Practice 4 nằm tại `practice4_blue_green_gateway/`. Một URL `POST /orders` chọn v1 hoặc v2 theo thứ tự: cohort beta/internal, allow-list account, rồi bucket MD5 theo `V2_PERCENT`. Header `X-Order-Handler` cho biết handler đã xử lý request. Bắt đầu rollout ở 5%, nâng dần lên 100%, theo dõi 30 ngày ổn định rồi mới gỡ handler v1. Chi tiết và lệnh curl nằm trong README riêng của Practice 4.

Chạy từ thư mục Week 9:

```powershell
.\.venv\Scripts\python.exe -m practice4_blue_green_gateway.app
```

## Cài dependency và chạy test

Từ thư mục Week 9:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Các practice dùng chung Flask và pytest. Chạy toàn bộ test của cả ba bài:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Chạy riêng test từng practice:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
.\.venv\Scripts\python.exe -m pytest -q practice2_header_versioning\tests
.\.venv\Scripts\python.exe -m pytest -q practice3_sunset_middleware\tests
.\.venv\Scripts\python.exe -m pytest -q practice4_blue_green_gateway\tests
```

Mỗi ứng dụng dùng port 5000; hãy dừng ứng dụng hiện tại trước khi chạy practice khác.
