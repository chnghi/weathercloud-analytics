# Hướng dẫn sử dụng Weather & Air Quality Dashboard

## 1. Kiến trúc và Cơ chế dữ liệu

**Weather & Air Quality Dashboard** là giao diện web tĩnh (`dashboard/index.html`, `dashboard/css/style.css`, `dashboard/js/app.js`) sử dụng Chart.js (`4.4.3`) để trực quan hóa dữ liệu thời tiết và chất lượng không khí tại TP. Hồ Chí Minh.

- **Nguồn dữ liệu:** Dashboard đọc tệp snapshot cục bộ `dashboard/data/latest.json` được xuất trực tiếp từ Amazon S3 (`s3://weathercloud-analytics-hcm-20261210/processed/` và `quarantine/`) thông qua script `scripts/xuat_dashboard_tu_aws.py`.
- **Phân biệt Snapshot và Realtime:** Dashboard **không** gọi API trực tiếp tới Open-Meteo/OpenWeather/Visual Crossing hay S3 từ trình duyệt. Dữ liệu hiển thị là **snapshot S3 tại thời điểm xuất** (`metadata.generated_at` / `cap_nhat_luc_utc`). Nút **Tải lại snapshot** tải lại tệp `data/latest.json` từ HTTP server cục bộ (có tham số chống cache); để cập nhật dữ liệu mới nhất từ AWS S3, cần chạy lại script `scripts/xuat_dashboard_tu_aws.py`.

---

## 2. Cài đặt và Xuất dữ liệu Snapshot từ AWS S3

### Bước 1–3: Chuẩn bị môi trường

```bash
git clone https://github.com/chnghi/weathercloud-analytics.git
cd weathercloud-analytics
git checkout develop
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
aws configure --profile learnerlab
```

### Bước 4: Chạy script xuất dữ liệu AWS (chỉ đọc)

Yêu cầu profile `learnerlab` (hoặc credentials hợp lệ) tại region `us-east-1`:

```bash
python scripts/xuat_dashboard_tu_aws.py `
  --profile learnerlab `
  --region us-east-1 `
  --bucket weathercloud-analytics-hcm-20261210 `
  --output dashboard/data/latest.json
```

*Lưu ý:* `dashboard/data/latest.json` thuộc thư mục `data/` đang được `.gitignore` loại trừ khỏi Git nên cần chạy lệnh trên sau khi clone để tạo snapshot cục bộ.

Script thực hiện:
- Duyệt phân trang (`Paginator`) toàn bộ các object dưới `processed/thoi_tiet/` và `processed/chat_luong_khong_khi/`.
- Chuẩn hóa mốc thời gian về định dạng UTC ISO8601 (`Z`), lọc các trường hiển thị cần thiết và sắp xếp tăng dần theo thời gian.
- Thống kê số lượng bản ghi trong `quarantine/` theo từng loại dữ liệu và nguồn API.
- Ghi tệp an toàn qua tệp tạm `.json.tmp` trước khi thay thế `dashboard/data/latest.json`, kèm khối `metadata` (`generated_at`, `source_bucket`, `so_object_da_doc`, `so_ban_ghi_thoi_tiet`, `so_ban_ghi_khong_khi`, `so_ban_ghi_bo_qua`, `thoi_diem_quan_sat_som_nhat_utc`, `thoi_diem_quan_sat_gan_nhat_utc`, `cac_nguon_api`).

---

## 3. Khởi chạy, Sử dụng và Cập nhật Snapshot

### Bước 5: Khởi động HTTP server tại localhost

Do trình duyệt chặn `fetch()` qua giao thức `file://`, cần chạy HTTP server tại thư mục gốc dự án:

```bash
python -m http.server 8000 --bind 127.0.0.1
```

### Bước 6: Mở Dashboard trên trình duyệt

Mở địa chỉ: `http://127.0.0.1:8000/dashboard/`

- **Xử lý khi chưa có `latest.json`:** Giao diện hiển thị thông báo lỗi rõ ràng (`Lỗi tải dữ liệu snapshot (HTTP 404: Không tìm thấy tệp dữ liệu.). Vui lòng chạy scripts/xuat_dashboard_tu_aws.py.`) và giữ trạng thái trống an toàn ở các thẻ KPI/bảng.
- **Thư viện biểu đồ & khả năng offline:** Dashboard tải **Chart.js phiên bản `4.4.3`** từ CDN `https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js`. Khi mất kết nối Internet (offline), các thẻ KPI và bảng thống kê vẫn hiển thị bình thường, nhưng 4 biểu đồ Chart.js sẽ không vẽ được (`typeof Chart === "undefined"`).

### Bước 7: Cập nhật snapshot và Thao tác lọc

- **Cập nhật snapshot mới nhất:** Chạy lại `python scripts/xuat_dashboard_tu_aws.py ...`, sau đó bấm nút **Tải lại snapshot** trên giao diện.
- **Bộ lọc Thời gian:** `24 giờ cuối`, `7 ngày cuối`, `30 ngày` (mặc định), `Tất cả`.
- **Bộ lọc Nguồn:** `Tất cả nguồn` (mặc định), `Open-Meteo`, `OpenWeather`, `Visual Crossing`.
- **Hiển thị múi giờ:** Dữ liệu gốc lưu theo UTC, giao diện tự động định dạng theo múi giờ **`Asia/Ho_Chi_Minh` (UTC+7)**.
- **Trạng thái dữ liệu:** Cảnh báo `Snapshot cũ (> 90 phút)` khi mốc quan sát gần nhất chậm hơn **90 phút** so với thời điểm hiện tại; ngược lại hiển thị `Dữ liệu mới`.
- **Thang đo AQI độc lập:** Biểu đồ AQI dùng 2 trục tung riêng biệt — **European AQI (0–500)** cho Open-Meteo (trục trái, 727 bản ghi thực tế) và **OpenWeather AQI (1–5)** cho OpenWeather (trục phải, 678 bản ghi thực tế), tuyệt đối không trộn hoặc tính trung bình hai thang đo khác chuẩn. Thang `us_aqi` không xuất hiện trong snapshot thực tế hiện tại (`0` bản ghi) và được ghi nhận trung thực như vậy.
- **Lưu ý phạm vi chất lượng dữ liệu:** Bảng *Chất lượng dữ liệu & Nguồn Snapshot AWS* chỉ phản ánh các bản ghi hợp lệ đã qua xử lý trong `processed/` cùng thống kê `quarantine/`, không suy diễn thành tỷ lệ Data Quality 100% của toàn bộ pipeline thô.
