# Báo cáo Tiến độ Tuần 2 — WeatherCloud Analytics

- **Thời gian**: 11/12/2026 – 18/12/2026 (Triển khai thực tế: `17/12/2026`)
- **Nhánh Git**: `develop`
- **Region AWS**: `us-east-1` (AWS Academy Learner Lab, sử dụng `LabRole`)

---

## 1. Công việc đã hoàn thành (Mã nguồn & Triển khai AWS thực tế)

1. **Khôi phục có chọn lọc mã nguồn Tuần 2**:
   - Đưa 3 API adapters (`open_meteo`, `openweather`, `visual_crossing`), chuẩn hóa UTC, Data Quality (7 quy tắc + Quarantine), lưu trữ idempotent và script Historical Backfill 30 ngày vào `develop`.
2. **Kiểm thử cục bộ & Dữ liệu lịch sử 30 ngày (`09/11`–`08/12/2026`)**:
   - Chạy `pytest -v`: **26/26 test PASS** (`0.96s`).
   - Dữ liệu lịch sử thực tế TP. Hồ Chí Minh: **`2.832` bản ghi hợp lệ** (`open_meteo` thời tiết 720, `visual_crossing` thời tiết 720, `open_meteo` không khí 720, `openweather` không khí 672 — thiếu 48h từ nguồn gốc OpenWeather; `96` bản ghi quarantine ngày `09/12/2026`).
3. **Đóng gói Lambda & Kiểm tra tĩnh CloudFormation**:
   - Đóng gói `outputs/weathercloud-lambda.zip` bằng wheel Linux `manylinux2014_x86_64` Python 3.11 (`1.27 MB`, `308` tệp, có `rpds/*.so`, không có DLL Windows).
   - Chạy `cfn-lint` trên `infrastructure/cloudformation/weathercloud-tuan2.yaml`: **0 lỗi**.
4. **Triển khai thực tế trên AWS Learner Lab (`us-east-1`)**:
   - **AWS Secrets Manager**: Tạo secret `weathercloud/api-keys` lưu `OPENWEATHER_API_KEY` và `VISUAL_CROSSING_API_KEY`.
   - **AWS Lambda**: Tạo và kiểm thử thành công 2 hàm (`python3.11`, `256 MB`, `LabRole`):
     - `weathercloud-thu-thap`: Invoke trả về `StatusCode: 200`, đọc Secrets Manager, gọi 3 API thật, ghi 4 file vào `s3://weathercloud-analytics-hcm-20261210/raw/`.
     - `weathercloud-kiem-tra-chuan-hoa`: Invoke trả về `StatusCode: 200`, kiểm tra DQ `4/4` hợp lệ, ghi vào `processed/`.
   - **Amazon S3 Data Lake**: Đồng bộ đầy đủ dữ liệu 30 ngày lên S3 (`raw/`: 12 tệp / 510.24 KB; `processed/`: 124 tệp / 1,344.75 KB; `quarantine/`: 5 tệp / 69.39 KB; xác minh đủ `2.832` bản ghi lịch sử).
   - **AWS Glue & Amazon Athena**: Tạo Glue Database `weathercloud_db`, Glue Job `weathercloud-etl-tong-hop` (`G.1X` × 2, `FLEX`), Athena Workgroup `weathercloud-workgroup` (`100 MB` cutoff). Chạy `MSCK REPAIR TABLE` và truy vấn SQL xác nhận đếm đúng trên S3 (`thoi_tiet`: `open_meteo=721`, `visual_crossing=721`; `chat_luong_khong_khi`: `open_meteo=721`, `openweather=673`).

---

## 2. Giới hạn phạm vi & Công việc Tuần 3 (Chưa triển khai)

- Chưa triển khai Step Functions, EventBridge, SQS DLQ, SNS, CloudWatch Dashboard/Alarms và Web Dashboard (thuộc lộ trình **Tuần 3**).
- Chưa chạy Glue ETL Job chuyển Parquet (`curated/`) và chưa bật S3 Lifecycle 90 ngày (thuộc bước tối ưu Tuần 3–4).
