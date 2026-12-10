# Danh sách tài nguyên AWS và Chiến lược tối ưu chi phí
## 1. Quy tắc đặt tên và Resource Tags

### 1.1. Quy tắc đặt tên
- Tiền tố chung: `weathercloud-` (viết thường, nối bằng dấu gạch ngang `-`; riêng Glue Database dùng dấu gạch dưới `weathercloud_db` theo chuẩn Hive/Athena).
- S3 Bucket (tên toàn cục duy nhất, đã tạo thực tế Tuần 1): `weathercloud-analytics-hcm-20261210` (Region: `us-east-1`).

### 1.2. Resource Tags bắt buộc
Mọi tài nguyên hỗ trợ tagging trong CloudFormation và script triển khai đều phải gắn đủ 2 tag sau để quản lý chi phí trên AWS Learner Lab:

| Key | Value |
|---|---|
| `Project` | `WeatherCloud-Analytics` |
| `Owner` | `chnghi` |
| `Environment` | `learner-lab` |

### 1.3. Chính sách IAM trên AWS Learner Lab
- **Bắt buộc sử dụng `LabRole` có sẵn** (`arn:aws:iam::<ACCOUNT_ID>:role/LabRole`).
- **Không tạo IAM User, IAM Role hoặc IAM Policy mới** (Learner Lab chặn các thao tác `iam:CreateRole`, `iam:CreateUser`).

---

## 2. Danh sách tài nguyên AWS

| STT | Dịch vụ AWS | Tên tài nguyên dự kiến | Vai trò trong hệ thống |
|---|---|---|---|
| 1 | **Amazon S3** | `weathercloud-analytics-hcm-20261210` *(Đã tạo)* | Lưu trữ `raw/`, `processed/`, `quarantine/`, `athena-results/` và script Glue. |
| 2 | **AWS Secrets Manager** | `weathercloud/api-keys` | Lưu trữ an toàn `OPENWEATHER_API_KEY` và `VISUAL_CROSSING_API_KEY`. |
| 3 | **AWS Lambda** | `weathercloud-thu-thap` | Gọi 3 API, lưu JSON thô vào S3 `raw/`. |
| 4 | **AWS Lambda** | `weathercloud-kiem-tra-chuan-hoa` | Đọc `raw/`, chuẩn hóa, chạy Data Quality, ghi vào `processed/` hoặc `quarantine/`. |
| 5 | **AWS Lambda** | `weathercloud-giam-sat-canh-bao` | Kiểm tra AQI vượt ngưỡng và phát hiện dữ liệu cũ (stale data), gửi cảnh báo SNS. |
| 6 | **AWS Step Functions** | `weathercloud-pipeline-state-machine` | Điều phối luồng chạy tuần tự 3 bước, cấu hình `Retry` và `Catch` đẩy lỗi vào SQS DLQ. |
| 7 | **Amazon EventBridge** | `weathercloud-lich-thu-thap-60p` | Rule `rate(60 minutes)` kích hoạt Step Functions tự động. |
| 8 | **Amazon SQS** | `weathercloud-dlq` | Dead-Letter Queue lưu các sự kiện lỗi sau khi Step Functions đã retry hết số lần. |
| 9 | **Amazon SNS** | `weathercloud-canh-bao-topic` | Gửi email cảnh báo khi có lỗi pipeline hoặc chỉ số AQI cao. |
| 10 | **AWS Glue Data Catalog** | `weathercloud_db` | Cơ sở dữ liệu chứa metadata bảng `thoi_tiet` và `chat_luong_khong_khi`. |
| 11 | **AWS Glue ETL Job** | `weathercloud-etl-tong-hop` | Job PySpark gộp các file nhỏ theo ngày và tối ưu phân vùng cho Athena. |
| 12 | **Amazon Athena** | `weathercloud-workgroup` | Workgroup thực thi truy vấn SQL, giới hạn dung lượng quét mỗi truy vấn để tránh tốn phí. |
| 13 | **Amazon CloudWatch** | `WeatherCloud-Pipeline-Dashboard` | Dashboard & Alarms theo dõi Lambda errors, Step Functions failures, SQS DLQ depth. |

---

## 3. Phân tích S3 Lifecycle (90 ngày) & Điều kiện 128 KB

Theo tài liệu chính thức của AWS S3 Lifecycle:
- **Mục tiêu**: Chuyển dữ liệu cũ sau **90 ngày** trong `raw/` và `processed/` sang lớp lưu trữ chi phí thấp hơn (**S3 Standard-IA** hoặc **S3 Glacier Instant Retrieval**), và tự động xóa dữ liệu tạm trong `athena-results/` sau 30 ngày.
- **Điều kiện quan trọng của AWS (128 KB Minimum Object Size)**:
  - S3 Standard-IA và S3 Intelligent-Tiering tính phí tối thiểu **128 KB cho mỗi object**. Nếu một file JSON thu thập theo giờ chỉ nặng ~2–5 KB mà chuyển sang Standard-IA, AWS **vẫn tính tiền như file 128 KB** cộng thêm phí chuyển lớp ($0.01 / 1,000 requests), làm **tăng chi phí** thay vì tiết kiệm.
  - Mặc định, S3 Lifecycle tự động bỏ qua (không chuyển lớp) các object nhỏ hơn **128 KB** trừ khi cấu hình filter ghi đè.
- **Giải pháp kỹ thuật áp dụng**:
  1. Giữ nguyên quy tắc lọc mặc định `ObjectSizeGreaterThan: 131072` (128 KB) trong Lifecycle Rule cho `raw/` và `processed/` sau 90 ngày.
  2. Dùng **AWS Glue ETL Job** gộp các file JSON nhỏ hàng giờ thành file tổng hợp theo ngày/tháng (> 128 KB) trước khi dữ liệu đủ 90 ngày tuổi, giúp S3 Lifecycle chuyển lớp hiệu quả và giảm chi phí lưu trữ thực tế.

---

## 4. Phương án đánh giá AWS Glue Worker Sizing

Theo tài liệu chính thức của AWS Glue:
- 1 DPU chuẩn = 4 vCPU, 16 GB RAM. Giá on-demand tại `us-east-1` là **$0.44 / DPU-hour** (tính theo giây, tối thiểu 1 phút cho Glue 3.0/4.0).
- Các loại Worker phổ biến:
  - **`G.025X`** (0.25 DPU: 2 vCPU, 4 GB RAM, ~$0.11/giờ): chỉ hỗ trợ cho **Glue Streaming** (Glue 3.0+), không dùng cho Batch ETL tiêu chuẩn.
  - **`G.1X`** (1 DPU: 4 vCPU, 16 GB RAM, $0.44/giờ): phù hợp nhất cho **Batch ETL** quy mô vừa và nhỏ.
  - **`G.2X`** (2 DPU: 8 vCPU, 32 GB RAM, $0.88/giờ): chỉ dùng khi job bị lỗi thiếu bộ nhớ (OOM).
- **Lựa chọn cho WeatherCloud Analytics**:
  - Dữ liệu thời tiết & không khí 30 ngày cho 1 thành phố có dung lượng rất nhỏ (< 50 MB).
  - Chọn **`WorkerType: G.1X`** với **`NumberOfWorkers: 2`** (tối thiểu cho Spark driver + executor), `GlueVersion: "4.0"`, `ExecutionClass: "FLEX"` (giá thấp hơn ~34%, khoảng $0.29/DPU-hour vì job tổng hợp không yêu cầu thời gian thực khắt khe).
  - Nếu chạy mỗi ngày 1 lần mất ~2 phút, chi phí ước tính chỉ khoảng **$0.02/ngày** (~$0.60/tháng), rất an toàn cho ngân sách $50–$100 của AWS Learner Lab.

---

## 5. Danh sách quyền AWS cần xác minh trên Learner Lab (Phiên tiếp theo)

Trước khi triển khai CloudFormation lên AWS thật, sinh viên cần khởi động Learner Lab và chạy lệnh kiểm tra với AWS CLI để xác nhận `LabRole` có đủ các quyền sau hay không:

1. **STS & IAM**: `aws sts get-caller-identity` (lấy Account ID, xác nhận session đang hoạt động).
2. **Amazon S3**: Tạo bucket, cấu hình Lifecycle, `PutObject`, `GetObject`.
3. **AWS Secrets Manager**: Tạo secret `weathercloud/api-keys` (`secretsmanager:CreateSecret`, `GetSecretValue`).
4. **AWS Lambda**: Tạo/cập nhật hàm với `--role arn:aws:iam::<ACCOUNT_ID>:role/LabRole`.
5. **AWS Step Functions**: Tạo State Machine sử dụng `LabRole` (`states:CreateStateMachine`).
6. **Amazon EventBridge**: Tạo scheduled rule (`events:PutRule`, `PutTargets`).
7. **Amazon SQS & SNS**: Tạo queue DLQ và SNS topic (`sqs:CreateQueue`, `sns:CreateTopic`, `sns:Subscribe`).
8. **AWS Glue & Athena**: Tạo Glue Database, Crawler/Job và Athena Workgroup (một số phiên bản Learner Lab có thể giới hạn Glue ETL hoặc yêu cầu bật thủ công).
9. **CloudFormation**: `cloudformation:CreateStack` / `ValidateTemplate`.
