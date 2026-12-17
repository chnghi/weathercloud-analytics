# Phạm vi và Danh sách File khôi phục Tuần 2

Tài liệu xác định các tệp được khôi phục **có chọn lọc** từ nhánh `backup/prepared-code` (`446bc8b`) sang `develop`, đảm bảo **không** đưa mã nguồn Tuần 3–4 (Step Functions, EventBridge, SNS, SQS DLQ, CloudWatch, Dashboard, Benchmark) vào Tuần 2.

## 1. Danh sách file khôi phục theo giai đoạn

### Giai đoạn 2 — Thu thập, Chuẩn hóa, Data Quality & Lưu trữ
- `src/__init__.py`, `src/cau_hinh.py`
- `src/ingestion/__init__.py`, `base_adapter.py`, `open_meteo.py`, `openweather.py`, `visual_crossing.py`
- `src/transformation/__init__.py`, `chuan_hoa.py`
- `src/validation/__init__.py`, `kiem_tra_chat_luong.py`
- `src/storage/__init__.py`, `luu_tru.py`
- `scripts/thu_thap_hien_tai.py`, `scripts/thu_thap_lich_su.py` (loại bỏ phụ thuộc Dashboard nếu không cần)

### Giai đoạn 3 — Kiểm thử Tuần 2
- `tests/test_api_adapters.py`
- `tests/test_chuan_hoa_va_schema.py`
- `tests/test_data_quality.py`
- `tests/test_xu_ly_loi_va_backfill_j.py`
- `tests/test_backfill_va_aws.py` (tách riêng phần thuộc Tuần 2, loại bỏ import `src.alerts` / `src.monitoring` của Tuần 3)

### Giai đoạn 4 — Hạ tầng AWS Tuần 2
- `src/lambda_handlers/__init__.py`, `lambda_thu_thap.py`, `lambda_chuan_hoa.py` *(loại bỏ lời gọi SNS của Tuần 3 trong `lambda_chuan_hoa.py` hoặc để tùy chọn an toàn khi chưa cấu hình SNS)*
- `scripts/dong_goi_lambda.py`
- `scripts/glue/glue_etl_tong_hop.py`
- `sql/tao_bang_athena.sql`, `sql/truy_van_phan_tich.sql`
- `infrastructure/cloudformation/weathercloud-tuan2.yaml` *(template tách riêng cho Tuần 2: Secrets Manager, 2 Lambda `ThuThap` & `ChuanHoa`, Glue Database/Job, Athena Workgroup, tham chiếu S3 Bucket `weathercloud-analytics-hcm-20261210` đã tạo ở Tuần 1 và `LabRoleArn`)*

## 2. Kiểm tra Dependency (Phụ thuộc giữa Tuần 2 và Tuần 3–4)

- `src/lambda_handlers/lambda_chuan_hoa.py` trên `backup/prepared-code` có `from src.alerts.canh_bao_sns import gui_canh_bao_sns` (thuộc Tuần 3). Khi khôi phục vào Tuần 2, cần bỏ phụ thuộc cứng này (chỉ ghi log cảnh báo batch thay vì gọi `src.alerts`) để đảm bảo độc lập hoàn toàn với Tuần 3.
- `scripts/thu_thap_hien_tai.py` có hàm `xuat_du_lieu_dashboard` ghi ra `dashboard/data/latest.json` (có thể giữ hàm ghi JSON nhưng không thêm giao diện Dashboard HTML/CSS/JS của Tuần 3).
