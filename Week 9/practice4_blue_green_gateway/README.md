# Practice 4 — Blue-Green Routing với Gateway

Project độc lập minh họa một URL `POST /orders` chọn handler v1 hoặc v2 theo thứ tự ưu tiên:

1. Header `X-Cohort: beta` hoặc `internal` luôn chọn v2.
2. Account nằm trong allow-list `acct_42`, `acct_99` luôn chọn v2.
3. Các account còn lại dùng bucket ổn định `MD5(account_id) % 100` so với `V2_PERCENT`.

Response có header `X-Order-Handler: v1|v2`. V1 trả HTTP 200, v2 trả HTTP 201. Cấu hình mặc định là `V2_PERCENT=5`; giá trị hợp lệ là từ 0 đến 100.

## Chạy API

Từ thư mục `Week 9`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r practice4_blue_green_gateway\requirements.txt
.\.venv\Scripts\python.exe -m practice4_blue_green_gateway.app
```

Thử các case cohort, allow-list, account theo phần trăm:

```powershell
curl.exe --% -i -X POST http://127.0.0.1:5000/orders -H "Content-Type: application/json" -H "X-Cohort: beta" -d "{\"account_id\":\"ordinary_1\"}"
curl.exe --% -i -X POST http://127.0.0.1:5000/orders -H "Content-Type: application/json" -d "{\"account_id\":\"acct_42\"}"
curl.exe --% -i -X POST http://127.0.0.1:5000/orders -H "Content-Type: application/json" -d "{\"account_id\":\"ordinary_1\"}"
```

Kiểm tra `X-Order-Handler` trong response. Case phần trăm phụ thuộc bucket ổn định của account; gửi cùng account nhiều lần sẽ luôn đi cùng handler ở cùng cấu hình.

## Rollout và rollback

- Bắt đầu ở 5%, quan sát metric lỗi, latency và số order theo handler.
- Tăng `V2_PERCENT` theo từng đợt; đặt thành 100 để chuyển mọi account thông thường sang v2. Cohort và allow-list vẫn được kiểm tra trước bucket.
- Nếu cần rollback, đặt `V2_PERCENT=0`; beta/internal và allow-list vẫn được chuyển sang v2 để giữ thứ tự ưu tiên, nên tắt các rule đó nếu cần rollback toàn bộ.
- Sau khi 100% traffic ổn định, giữ v1 trong 30 ngày quan sát. Chỉ sau khi xác nhận không còn client phụ thuộc v1 mới gỡ `v1_create_order` và nhánh fallback trong đợt triển khai riêng. Bài lab không tự xóa handler theo timer.

Trong môi trường chạy local, có thể đặt phần trăm lúc khởi động:

```powershell
$env:V2_PERCENT = "100"
.\.venv\Scripts\python.exe -m practice4_blue_green_gateway.app
```

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest -q practice4_blue_green_gateway\tests
```
