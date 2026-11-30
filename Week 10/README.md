# Week 10 - Bài 1: Dockerfile và GitHub Actions

API Flask có hai endpoint:

| Method | Endpoint | Kết quả |
| --- | --- | --- |
| GET | `/health` | `{"status":"ok"}` |
| GET | `/api/hello?name=An` | `{"message":"Hello, An!"}` |

## Chạy bằng Docker

Từ thư mục gốc repo:

```powershell
docker build -t week10-flask-api:local "Week 10"
docker run --rm -p 8000:8000 week10-flask-api:local
```

Trong terminal khác:

```powershell
curl.exe http://localhost:8000/health
curl.exe "http://localhost:8000/api/hello?name=An"
```

## GitHub Actions

Workflow nằm ở [`.github/workflows/week10-flask-image.yml`](../.github/workflows/week10-flask-image.yml). Khi đẩy thay đổi liên quan đến bài này lên nhánh `main`, hoặc chạy thủ công bằng **Actions → Week 10 Flask image → Run workflow**, workflow sẽ:

1. Build Docker image từ thư mục `Week 10`.
2. Chạy container và gọi `/health` để kiểm tra.
3. Đăng nhập GitHub Container Registry bằng `GITHUB_TOKEN` của repo.
4. Push image với tag bằng **toàn bộ git SHA** của commit chạy workflow.

Tên image có dạng `ghcr.io/<owner>/<repo>:<git-sha>` (owner và repo được đổi thành chữ thường theo quy tắc Docker). Workflow chỉ dùng `GITHUB_TOKEN` do GitHub cấp, không cần thêm secret riêng.

## Bài 2

Xem [API auth + CRUD với bốn lớp bảo vệ](Bai%202/README.md).

## Bài 3

Xem [Flask metrics, Prometheus và dashboard Grafana RED](Bai%203/README.md).
