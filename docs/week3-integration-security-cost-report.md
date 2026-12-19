# Báo cáo Kiểm thử Tích hợp, Rà soát Bảo mật IAM và Chi phí AWS — Tuần 3

- **Dự án:** WeatherCloud Analytics
- **Sinh viên thực hiện:** Châu Hữu Nghị — MSSV: `24110036`
- **Giảng viên hướng dẫn:** Huỳnh Xuân Phụng
- **Môi trường:** AWS Academy Learner Lab (`us-east-1`, Account `975049902909`)
- **Thời điểm thực hiện:** 19/12/2026 (UTC+7)
- **Commit nền tảng đầu phiên:** `0e030e85ca88fc08ea845ee9d1fc74b6dba2d1dc`

---

## 1. Phần A — Kiểm thử tích hợp toàn bộ Pipeline Tuần 3 (End-to-End)

### 1.1. Execution hồi quy tích hợp (luồng bình thường)
- **State Machine:** `weathercloud-pipeline` (Standard Workflow)
- **Execution ARN:** `arn:aws:states:us-east-1:975049902909:execution:weathercloud-pipeline:c8256539-45c9-49a2-bde9-d4a1261f65d5`
- **Trạng thái:** `SUCCEEDED`
- **Thời gian bắt đầu:** `2026-12-19T19:35:45.863+07:00`
- **Thời gian kết thúc:** `2026-12-19T19:35:54.118+07:00` (tổng thời lượng **8,255 giây**)

Chuỗi xử lý đồng bộ qua 3 Lambda Functions:
1. **`weathercloud-thu-thap`:** thu thập thành công từ 3 nguồn (`open_meteo`, `openweather`, `visual_crossing`), ghi 4 tệp raw JSON lên `s3://weathercloud-analytics-hcm-20261210/raw/` lúc `2026-12-19T12:35:48Z`, `cac_loi: []`.
2. **`weathercloud-kiem-tra-chuan-hoa`:** xử lý **4 bản ghi hợp lệ**, **0 bản ghi quarantine**, **0 bản ghi trùng lặp** (`ty_le_loi: 0.0`, `canh_bao_batch: false`); ghi tệp JSONL đúng phân vùng `processed/.../nam=2026/thang=12/ngay=19/*_20261219_12.jsonl` lúc `19:35:52+07:00`.
3. **`weathercloud-giam-sat`:** trả về `{"trang_thai": "thanh_cong_toan_phan", "so_canh_bao": 0, "chi_tiet": []}` và đẩy bộ Custom Metrics mới lên Namespace `WeatherCloud/Pipeline` (datapoint ghi nhận tại cửa sổ `2026-12-19T19:31:00+07:00`):
   - `ThanhCongToanPhan = 1.0` (`Count`)
   - `SoNguonThanhCong = 3.0` (`Count`)
   - `SoBanGhiHopLe = 4.0` (`Count`)
   - `SoBanGhiQuarantine = 0.0` (`Count`)
   - `TyLeDuLieuHopLe = 100.0` (`Percent`)
   - `SoNguonDuLieuCu = 0.0` (`Count`)

### 1.2. Đối chiếu luồng xử lý lỗi, SQS DLQ, SNS và CloudWatch Alarms
- **Luồng lỗi đã kiểm chứng ở Phiên 3:** Execution `b07020d5-f02f-4eb7-9100-6ddd97fc4b03` kích hoạt Retry (1 lần gọi ban đầu + 3 lần Retry) → nhánh Catch đẩy thông điệp vào SQS `weathercloud-dlq` (Message ID `aa51e784-f3ba-4849-91d2-b28a0490e0bf`) → gửi email cảnh báo `[WeatherCloud] Loi thuc thi Pipeline` qua SNS Topic `weathercloud-canh-bao-topic`.
- **Luồng cảnh báo Alarm ở Phiên 5:** `weathercloud-dlq-co-loi` tự động chuyển `INSUFFICIENT_DATA → ALARM` lúc `19:18:50.970+07:00` do thông điệp minh chứng Phiên 3 trong `weathercloud-dlq`, thực thi thành công SNS Action lúc `19:18:51.020+07:00`.
- **Trạng thái kiểm tra cuối Phiên 6:**
  - `weathercloud-du-lieu-cu-stale`: `OK`
  - `weathercloud-lambda-thu-thap-loi`: `OK`
  - `weathercloud-pipeline-that-bai`: `OK`
  - `weathercloud-ty-le-hop-le-thap`: `OK`
  - `weathercloud-dlq-co-loi`: `ALARM` *(tự động đánh giá lại do giữ nguyên `1` message minh chứng Phiên 3 trong `weathercloud-dlq`)*
  - `weathercloud-eventbridge-dlq`: `0` messages
  - EventBridge Rule `weathercloud-lich-thu-thap-60p`: **`DISABLED`**

---

## 2. Phần B — Rà soát Bảo mật, IAM và Log Retention

### 2.1. IAM Role (`LabRole`)
- Toàn bộ 3 Lambda Functions, Step Functions `weathercloud-pipeline` và EventBridge Target đều sử dụng `arn:aws:iam::975049902909:role/LabRole`.
- **Đánh giá trung thực:** `LabRole` là IAM Role mặc định do môi trường AWS Academy Learner Lab cung cấp; không tự tạo IAM User/Role mới và không sửa IAM policies của `LabRole`. Vì vậy, chưa thể khẳng định `LabRole` đáp ứng hoàn toàn nguyên tắc quyền tối thiểu (*Least Privilege*) ở cấp độ chi tiết từng dịch vụ như môi trường production thực tế.

### 2.2. CloudWatch Log Groups & Retention (14 ngày)
Toàn bộ 5 CloudWatch Log Groups thuộc dự án đều đã thiết lập chính sách lưu giữ **14 ngày** (không có Log Group nào để `Never expire`):

| Log Group | Retention (ngày) |
|---|---|
| `/aws/lambda/weathercloud-thu-thap` | `14` |
| `/aws/lambda/weathercloud-kiem-tra-chuan-hoa` | `14` |
| `/aws/lambda/weathercloud-giam-sat` | `14` |
| `/aws-glue/jobs/logs-v2` | `14` |
| `/aws-glue/jobs/error` | `14` |

### 2.3. Bảo mật lưu trữ, Secrets và Repository
- **Amazon S3 (`weathercloud-analytics-hcm-20261210`):** Block Public Access bật cả 4 cờ (`true`), Default Encryption `AES256` (SSE-S3), Bucket Versioning `Enabled`.
- **Secrets Manager (`weathercloud/api-keys`):** kiểm tra metadata hoạt động bình thường (`LastChangedDate: 2026-12-17T10:04:00.543+07:00`), gắn đủ 4 Resource Tags; tuyệt đối không truy xuất hay lưu giá trị Secret.
- **Amazon SNS (`weathercloud-canh-bao-topic`):** `SubscriptionsConfirmed = 1`, `SubscriptionsPending = 0`.
- **Quét mã nguồn & ảnh minh chứng:** `git grep` trên mã nguồn và rà soát 14 ảnh trong `evidence/week-03/github-public/` không phát hiện API Key, AWS Access Key, Secret Key, Session Token hay link hủy đăng ký SNS.

---

## 3. Phần C — Thống kê Tài nguyên và Đánh giá Chi phí AWS

### 3.1. Bảng thống kê tài nguyên đang triển khai (Tuần 1 – Tuần 3)

| Giai đoạn | Dịch vụ | Tên tài nguyên / định danh | Trạng thái |
|---|---|---|---|
| Tuần 1–2 | Amazon S3 | `weathercloud-analytics-hcm-20261210` | Active (Private, AES256, Versioning) |
| Tuần 2 | Secrets Manager | `weathercloud/api-keys` | Active (1 Secret) |
| Tuần 2 | AWS Lambda | `weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa` | Active (Python 3.11) |
| Tuần 2 | AWS Glue & Athena | `weathercloud_db`, `weathercloud-etl-tong-hop`, `weathercloud-workgroup` | Active (chạy theo nhu cầu, không chạy theo giờ) |
| Tuần 3 | AWS Lambda | `weathercloud-giam-sat` | Active (Python 3.11, 256 MB) |
| Tuần 3 | Step Functions | `weathercloud-pipeline` | Active (Standard Workflow) |
| Tuần 3 | Amazon SQS | `weathercloud-dlq`, `weathercloud-eventbridge-dlq` | Active |
| Tuần 3 | Amazon SNS | `weathercloud-canh-bao-topic` | Active (1 Email Confirmed) |
| Tuần 3 | EventBridge | `weathercloud-lich-thu-thap-60p` | `DISABLED` (`rate(60 minutes)`) |
| Tuần 3 | CloudWatch | 5 Alarms (`weathercloud-*`), Namespace `WeatherCloud/Pipeline`, 5 Log Groups (14 ngày) | Active |

### 3.2. Chi phí thực tế (Cost Explorer) vs Chi phí ước tính Tuần 3
- **Chi phí thực tế ghi nhận trên AWS Cost Explorer (`01/12/2026` – `20/12/2026`, `UnblendedCost`, `Estimated: true`):** tổng cộng **`0,0972 USD`**:
  - `AWS Secrets Manager`: `0,0258 USD`
  - `AmazonCloudWatch`: `0,0218 USD`
  - `AWS Cost Explorer`: `0,0200 USD`
  - `AWS Glue`: `0,0193 USD`
  - `Amazon Simple Storage Service`: `0,0096 USD`
  - `Amazon Athena`: `0,0007 USD`
  - `AWS Key Management Service`: `0,000006 USD`
- **Chi phí ước tính và ghi nhận riêng cho nhóm dịch vụ Tuần 3 trong giai đoạn kiểm thử:**
  - Step Functions Standard (~10 executions × 6 transitions = ~60 transitions), AWS Lambda, Amazon SQS, Amazon SNS và EventBridge Scheduled Rules: đều nằm trong hạn mức miễn phí (Free Tier) nên chưa phát sinh chi phí trên hóa đơn (`0,00 USD` theo Cost Explorer).
  - Amazon CloudWatch (`0,0218 USD` trên Cost Explorer): đã phản ánh mức sử dụng thực tế (Custom Metrics, CloudWatch Logs và các lệnh gọi API/truy vấn metrics) phát sinh trong quá trình triển khai và kiểm thử trên môi trường Learner Lab (không khẳng định chi phí CloudWatch Tuần 3 bằng `0 USD`).
  - AWS Cost Explorer (`0,0200 USD`): là phí gọi Cost Explorer API (`0,01 USD/request`) khi thực hiện kiểm tra chi phí tự động qua AWS CLI ở Tuần 2 và Tuần 3.
- **Biện pháp tối ưu chi phí đã áp dụng:** giữ EventBridge Rule `DISABLED` ngoài thời điểm kiểm thử, không lập lịch chạy Glue ETL theo giờ, và đặt Log Retention `14` ngày cho toàn bộ Log Groups.
