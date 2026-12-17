# Xác minh Cấu hình IAM, S3 và Secrets Manager — Tuần 2

- **Thời điểm xác minh**: `17/12/2026` (phiên `learnerlab`, Region `us-east-1`)
- **Account**: `********2909` (đã che Account ID đầy đủ)

## 1. Kết quả kiểm tra STS & IAM

- `aws sts get-caller-identity --profile learnerlab --region us-east-1`: Hợp lệ (`assumed-role/voclabs/...`).
- `LabRole`: `arn:aws:iam::********2909:role/LabRole` — khả dụng.

## 2. Kết quả kiểm tra S3 Bucket (`weathercloud-analytics-hcm-20261210`)

- Tồn tại tại Region `us-east-1`.
- Block Public Access: `4/4` (`BlockPublicAcls`, `IgnorePublicAcls`, `BlockPublicPolicy`, `RestrictPublicBuckets` đều `true`).
- Default Encryption: `SSE-S3` (`AES256`).
- Bucket Versioning: `Enabled`.
- Resource Tags: `Project=WeatherCloud-Analytics`, `Owner=student`, `Environment=Learner-Lab`, `Week=Week-01`.

## 3. Kiểm tra quyền dịch vụ & AWS Secrets Manager

- Quyền truy cập các dịch vụ Tuần 2 (`secretsmanager`, `lambda`, `glue`, `athena`): **OK** (không ghi nhận `AccessDenied`).
- Đã khởi tạo secret **`weathercloud/api-keys`** trong AWS Secrets Manager (`us-east-1`) chứa `OPENWEATHER_API_KEY` và `VISUAL_CROSSING_API_KEY` (không lưu giá trị bí mật vào Git hay tài liệu), gắn đủ 4 tags (`Project`, `Owner`, `Environment`, `Week=Week-02`).
