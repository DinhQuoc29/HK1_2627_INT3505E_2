# Week 10 - Bài 3: Prometheus, Grafana và RED dashboard

![Dashboard Grafana 4 panel RED](dashboard.png)

Stack trong `compose.yml` gồm Flask API gắn `prometheus_flask_exporter`, Prometheus thật scrape `/metrics` mỗi 5 giây và Grafana có dashboard cùng một alert rule được provision tự động.

## Chạy stack

Từ thư mục `Week 10/Bai 3`:

```powershell
docker compose up -d --build
```

| Dịch vụ | URL trên máy cá nhân |
| --- | --- |
| Flask API | `http://127.0.0.1:8003/health` và `/metrics` |
| Prometheus | `http://127.0.0.1:9091/targets` |
| Grafana RED dashboard | `http://127.0.0.1:3001/d/week10-red/week-10-7c-flask-red` |

Grafana cho phép xem dashboard bằng quyền Viewer trên `127.0.0.1`; tài khoản quản trị demo là `admin` / `week10-demo`. Có thể đặt mật khẩu khác qua biến môi trường `GRAFANA_ADMIN_PASSWORD` trước lần chạy Compose đầu tiên.

Kiểm tra Prometheus scrape thực tế:

```powershell
curl.exe http://127.0.0.1:8003/metrics
curl.exe http://127.0.0.1:9091/api/v1/targets
```

Target `flask-api` đã được kiểm tra ở trạng thái `up`, scrape URL là `http://api:8000/metrics`.

## Bốn panel RED

Dashboard JSON ở `grafana/dashboards/red-dashboard.json` chứa đúng bốn panel:

| Panel | PromQL / ý nghĩa |
| --- | --- |
| R · Request rate | `rate(flask_http_request_duration_seconds_count[1m])` cộng trên các request, đơn vị req/s |
| E · 5xx error rate | Tốc độ response có `status=~"5.."`, đơn vị req/s |
| E · 5xx error ratio | 100 × tốc độ 5xx / tốc độ tất cả request, đơn vị % |
| D · p95 request duration | `histogram_quantile(0.95, rate(..._bucket[1m]))`, đơn vị giây |

Alert rule trong `grafana/provisioning/alerting/error-ratio.yml` giám sát panel error ratio: **trên 5% liên tục 30 giây** thì chuyển sang `firing`. Quy tắc được Grafana provision và đánh giá trực tiếp từ datasource Prometheus. Bài lab chưa cấu hình nơi nhận thông báo; xem trạng thái tại **Alerting → Alert rules**.

## Tạo dữ liệu và xuất PNG

API có `/api/work?delay_ms=20&fail=0`. Script sau gửi request thành công, request chậm và khoảng 10% response `503` để các biểu đồ và alert có dữ liệu:

```powershell
python load.py --seconds 90
```

Để xuất lại ảnh từ dashboard Grafana đang chạy, cài Playwright cùng Chromium trên máy host rồi chạy:

```powershell
python -m pip install playwright
python -m playwright install chromium
python export_dashboard.py
```

Kết quả là [`dashboard.png`](dashboard.png). Lần chạy kiểm tra đã gửi **635 request, gồm 63 response 503**; bốn truy vấn Prometheus đều trả dữ liệu và alert có trạng thái `firing`. Ảnh PNG trong thư mục này là kết quả từ dashboard Grafana thật sau khi chạy tải.

Khi hoàn tất, dừng stack bằng `docker compose down` (thêm `-v` nếu muốn xóa dữ liệu Prometheus và Grafana đã lưu).

Tài liệu tham khảo: [metric mặc định của prometheus_flask_exporter](https://github.com/rycus86/prometheus_flask_exporter/blob/master/README.md), [Grafana provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/) và [provision alert rule](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/file-provisioning/).
