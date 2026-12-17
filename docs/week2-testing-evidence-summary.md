# Tổng hợp Kiểm thử và Minh chứng Kỹ thuật Tuần 2 (Phiên 5)

- **Ngày rà soát**: `17/12/2026` (Nhánh: `develop`, Region: `us-east-1`, không triển khai tài nguyên Tuần 3).

## 1. Làm rõ chênh lệch bộ kiểm thử (`40`/`44` test trước đây vs `28` test hiện tại)

| Nhánh | Số tệp test | Số hàm `def test_` | Số pytest items | Phạm vi bao phủ |
|---|---:|---:|---:|---|
| `backup/prepared-code` | `9` | `41` | `44` *(40 trước giai đoạn R)* | Bao gồm cả Tuần 2, Tuần 3–4 (Step Functions, EventBridge, SNS, SQS DLQ, CloudWatch metrics, xuất Dashboard) |
| `develop` *(hiện tại)* | `6` | `25` | **`28`** | Chỉ giữ và bổ sung các test thuộc **phạm vi Tuần 2** |

- **Chi tiết `28` test items trên nhánh `develop`**:
  - `tests/test_api_adapters.py` (`6` items): Adapter 3 API, thiếu key, retry `429`, không retry `401`, hết số lần retry.
  - `tests/test_chuan_hoa_va_schema.py` (`4` items): Chuẩn hóa giữ `null`, tách thang AQI `openweather_1_5` vs `european_aqi`, lịch sử & hiện tại.
  - `tests/test_data_quality.py` (`4` items): Kiểm tra hợp lệ, trùng lặp, ngoài ngưỡng/tương lai vào quarantine, ghi JSONL idempotent.
  - `tests/test_xu_ly_loi_va_backfill_j.py` (`7` hàm / `10` parametrized items): `401/403`, retry `429/500/503`, mất kết nối/timeout, JSON lỗi/rỗng, lô hỗn hợp, ranh giới `UTC`/`UTC+7`, backfill `30` ngày.
  - `tests/test_aws_tuan2.py` (`2` items): Đóng gói `weathercloud-lambda.zip` tương thích Linux và kiểm tra `weathercloud-tuan2.yaml` không chứa tài nguyên Tuần 3 hay tạo IAM Role mới.
  - `tests/test_lambda_tuan2.py` (`2` items): `lambda_thu_thap` đọc Secrets Manager không lộ key khi lỗi; `lambda_chuan_hoa` chạy lại cùng đầu vào không sinh bản ghi trùng.
- **5 tệp test giữ lại trên `backup/prepared-code` (thuộc Tuần 3–4, không đưa vào Tuần 2)**: `test_aws_audit_va_dong_goi.py`, `test_backfill_va_aws.py`, `test_hoi_quy_r.py`, `test_tich_hop_va_bien.py`, `test_tin_cay_va_stubber.py`.

## 2. Kết quả kiểm thử toàn bộ dự án (trên `develop`)

- **`pytest -v`**: **`28 passed in 0.94s`** (`0` failed, `0` skipped).
- **`python -m compileall -q src tests scripts`**: **`exit=0`** (không có lỗi cú pháp Python).
- **`cfn-lint` trên `infrastructure/cloudformation/weathercloud-tuan2.yaml`**: **`exit=0`** (không có lỗi hay cảnh báo cấu hình CloudFormation).

## 3. Đối chiếu tính nhất quán giữa Mã nguồn – Cấu hình AWS – Báo cáo Tuần 2

| Thành phần | Tài liệu / Cấu hình đối chiếu | Trạng thái khớp |
|---|---|---|
| Lambda & Secrets Manager | `weathercloud-tuan2.yaml`, `src/lambda_handlers/`, `docs/week2-lambda-verification.md` | Khớp 100% (`python3.11`, `256 MB`, `120s`/`60s`, `LabRole`, `weathercloud/api-keys`) |
| S3 Data Lake & Backfill | `src/storage/`, `src/validation/`, `docs/week2-s3-dq-athena-report.md` | Khớp 100% (`2.832` lịch sử = `98,33%`, `48h` thiếu từ raw OpenWeather, `96` quarantine, `4` `hien_tai`, tổng `2.836`) |
| Glue ETL & Athena Parquet | `scripts/glue/glue_etl_tong_hop.py`, `sql/tao_bang_athena.sql`, `docs/week2-glue-athena-report.md` | Khớp 100% (`SUCCEEDED` `145s`, `124` tệp Parquet `791,332 bytes`, giảm `42,5%` lưu trữ & `95,37%`–`95,38%` quét Athena) |
| Bảo mật & Chi phí | `.gitignore`, CloudWatch Logs, `docs/week2-security-cost-report.md` | Khớp 100% (`0` lộ secret trong `82` tệp & logs, `retention=14` ngày trên 4 Log Groups, ước tính `~0,036 USD` vs `0 USD` Cost Explorer) |

## 4. Tổng hợp Minh chứng Kỹ thuật Tuần 2 & An toàn thông tin

- **Minh chứng kỹ thuật đã xác minh qua AWS CLI / Logs / Báo cáo** (không chứa credentials hay API Key):
  1. **Lambda & Secrets Manager**: `docs/week2-lambda-verification.md` (cấu hình runtime, CloudWatch `Init Duration`/`Max Memory Used`, idempotency `2` lần chạy `StatusCode 200`).
  2. **S3 Data Lake & Historical Backfill**: `docs/week2-s3-dq-athena-report.md` (đối chiếu `raw`/`processed`/`quarantine`, `2.832/2.880 = 98,33%`, phân tích raw 48h thiếu & 96 quarantine, 5 truy vấn Athena).
  3. **Glue ETL & Athena Parquet**: `docs/week2-glue-athena-report.md` (`JobRunId` `SUCCEEDED`, `124` Parquet files, bảng `thoi_tiet_curated` & `chat_luong_khong_khi_curated`, giảm `95,37%` quét).
  4. **Bảo mật & Chi phí**: `docs/week2-security-cost-report.md` (S3 security, `LabRole`, `retention = 14 ngày`, Cost Explorer & ước tính chi phí).
- **Ảnh chụp màn hình Console (`evidence/week-02/github-public/`)**: Đã bổ sung và kiểm tra bảo mật đầy đủ `6` ảnh minh chứng AWS Console (`01-lambda-functions.png`, `02-secrets-manager.png`, `03-s3-datalake.png`, `04-glue-etl-job.png`, `05a-athena-repair-partitions.png`, `06-cloudwatch-logs.png`), không chứa API Key, AWS credentials hay session token.
