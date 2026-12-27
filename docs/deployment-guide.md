# Hướng dẫn Tái triển khai Toàn Hệ thống Từ Đầu (Deployment Guide)

Tài liệu này tổng hợp quy trình tái triển khai đầy đủ hệ thống **WeatherCloud Analytics** theo đúng thứ tự phụ thuộc trên AWS (`us-east-1`), sử dụng placeholder cho mọi thông tin nhạy cảm hoặc thay đổi theo môi trường.

---

## 1. Phân biệt Hạ tầng IaC và Tài nguyên Triển khai Thủ công

| Nhóm tài nguyên | Hình thức thực tế trong đồ án | Ghi chú |
|---|---|---|
| **Tuần 1–2 (Nền tảng & Core):** S3 Bucket, Secrets Manager, Lambda `thu-thap`, Lambda `kiem-tra-chuan-hoa`, Glue Database `weathercloud_db`, Glue Job `weathercloud-etl-tong-hop`, Athena `weathercloud-workgroup`, Log Groups | **Triển khai trực tiếp qua AWS CLI / Console** | Tệp [weathercloud-tuan2.yaml](../infrastructure/cloudformation/weathercloud-tuan2.yaml) được kiểm tra tĩnh bằng `cfn-lint` làm tài liệu tham chiếu tái lập, **không phải** stack đã deploy trực tiếp cho Tuần 2. |
| **Tuần 3 (Điều phối & Giám sát):** Stack `weathercloud-tuan3` (`giam-sat` Lambda, Step Functions `weathercloud-pipeline`, EventBridge `weathercloud-lich-thu-thap-60p`, `weathercloud-dlq`, `weathercloud-eventbridge-dlq`, SNS Topic, 5 Alarms, Log Group) | **Triển khai bằng CloudFormation** | Tham chiếu ARN của 2 Lambda Tuần 2 và `LabRole`. |
| **Tuần 4 (Dashboard & Vòng đời S3):** Stack `weathercloud-tuan4` (`WeatherCloud-Pipeline-Dashboard`) + S3 Lifecycle (`lifecycle-tuan4.json`) | **CloudFormation (`tuan4`) + Script boto3 (`cau_hinh_s3_lifecycle.py`)** | Weather Dashboard (`dashboard/`) chạy cục bộ từ snapshot `dashboard/data/latest.json`. |

---

## 2. Chuẩn bị Môi trường & Biến Cấu hình

- **Yêu cầu công cụ:** Python `3.11+`, Node.js `20+`, AWS CLI v2.
- **Biến môi trường mẫu (không hardcode credentials):**

```powershell
$env:AWS_PROFILE = "learnerlab"
$env:AWS_REGION = "us-east-1"
$env:ACCOUNT_ID = "<AWS_ACCOUNT_ID>"
$env:S3_BUCKET = "<TEN_BUCKET_DUY_NHAT>"
$env:ROLE_ARN = "arn:aws:iam::<AWS_ACCOUNT_ID>:role/<EXECUTION_ROLE>"
$env:ALERT_EMAIL = "<EMAIL_NHAN_CANH_BAO>"
```

1. **Cài đặt local & chạy kiểm thử nền:**
   ```powershell
   git clone -b develop https://github.com/chnghi/weathercloud-analytics.git
   cd weathercloud-analytics
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   pytest -v
   ```
2. **Xác thực AWS CLI (lấy credentials từ giao diện AWS Academy chính thức):**
   ```powershell
   aws sts get-caller-identity --profile $env:AWS_PROFILE --region $env:AWS_REGION
   ```

---

## 3. Thứ tự Triển khai Chuẩn (18 Bước theo Phụ thuộc)

1. **Xác nhận Account & Region:** Đúng `$env:ACCOUNT_ID` và `us-east-1`.
2. **Kiểm tra IAM Role:** Xác nhận `$env:ROLE_ARN` (`LabRole` trên Learner Lab, hoặc các role tách biệt theo [least-privilege-design.md](security/least-privilege-design.md) trên Production).
3. **Kiểm tra VPC (nếu dùng VPC):** Các Lambda hiện tại không gắn VPC riêng (dùng mạng mặc định để gọi HTTPS public APIs và AWS Services).
4. **Khởi tạo Amazon S3 Bucket:** Tạo `$env:S3_BUCKET`, bật `BlockPublicAccess` (4/4), `SSE-S3` (`AES256`), `Versioning = Enabled` và Resource Tags.
5. **Tạo Secret trên Secrets Manager:**
   ```powershell
   aws secretsmanager create-secret --name weathercloud/api-keys --secret-string '{"OPENWEATHER_API_KEY":"<KEY>","VISUAL_CROSSING_API_KEY":"<KEY>"}' --profile $env:AWS_PROFILE --region $env:AWS_REGION
   ```
6. **Đóng gói và upload Lambda ZIP lên S3:**
   ```powershell
   python scripts/dong_goi_lambda.py
   aws s3 cp outputs/weathercloud-lambda.zip "s3://$env:S3_BUCKET/code/weathercloud-lambda.zip" --profile $env:AWS_PROFILE --region $env:AWS_REGION
   ```
7. **Triển khai 2 Lambda Tuần 2 (`python3.11`, `256 MB`):**
   - `weathercloud-thu-thap` (handler `src.lambda_handlers.lambda_thu_thap.lambda_handler`, timeout `120s`, env `S3_BUCKET`, `SECRET_NAME=weathercloud/api-keys`).
   - `weathercloud-kiem-tra-chuan-hoa` (handler `src.lambda_handlers.lambda_chuan_hoa.lambda_handler`, timeout `60s`, env `S3_BUCKET`).
8. **Triển khai Stack Tuần 3 (`weathercloud-tuan3`):** Bao gồm `weathercloud-giam-sat`, Step Functions `weathercloud-pipeline` (Retry/Catch), 2 SQS DLQ (`weathercloud-dlq`, `weathercloud-eventbridge-dlq`), SNS Topic, EventBridge Rule (`DISABLED` mặc định) và 5 CloudWatch Alarms:
   ```powershell
   aws cloudformation deploy --stack-name weathercloud-tuan3 --template-file infrastructure/cloudformation/weathercloud-tuan3.yaml --parameter-overrides BucketName=$env:S3_BUCKET AlertEmail=$env:ALERT_EMAIL LambdaRoleArn=$env:ROLE_ARN --capabilities CAPABILITY_NAMED_IAM --profile $env:AWS_PROFILE --region $env:AWS_REGION
   ```
9. **Xác nhận SNS Email Subscription:** Mở email của `$env:ALERT_EMAIL` và bấm `Confirm subscription`.
10. **Kiểm tra trạng thái EventBridge mặc định:** Đảm bảo `weathercloud-lich-thu-thap-60p` đang `DISABLED` để kiểm soát chi phí.
11. **Triển khai Stack Tuần 4 (`weathercloud-tuan4`):** Tạo `WeatherCloud-Pipeline-Dashboard`:
    ```powershell
    aws cloudformation deploy --stack-name weathercloud-tuan4 --template-file infrastructure/cloudformation/weathercloud-tuan4.yaml --profile $env:AWS_PROFILE --region $env:AWS_REGION
    ```
12. **Cấu hình Log Retention 14 ngày** cho các Log Groups Lambda & Glue.
13. **Khởi tạo Glue Database, Catalog Tables & Glue ETL Job:** Upload `scripts/glue/glue_etl_tong_hop.py` lên `s3://$env:S3_BUCKET/scripts/`, tạo `weathercloud_db` và job `weathercloud-etl-tong-hop` (`Glue 4.0`, `2` workers `G.1X`).
14. **Khởi tạo Athena Workgroup & Tables:** Chạy DDL trong `sql/` trên `weathercloud-workgroup` (`s3://$env:S3_BUCKET/athena-results/`).
15. **Áp dụng S3 Lifecycle 90 ngày (chạy `--dry-run` trước):**
    ```powershell
    python scripts/cau_hinh_s3_lifecycle.py --bucket $env:S3_BUCKET --dry-run --profile $env:AWS_PROFILE --region $env:AWS_REGION
    python scripts/cau_hinh_s3_lifecycle.py --bucket $env:S3_BUCKET --profile $env:AWS_PROFILE --region $env:AWS_REGION
    ```
16. **Chạy Smoke Test thủ công 1 execution Step Functions** và kiểm tra `SUCCEEDED` + dữ liệu trong `raw/`, `processed/`.
17. **Xuất snapshot & mở Weather Dashboard cục bộ:**
    ```powershell
    python scripts/xuat_dashboard_tu_aws.py --bucket $env:S3_BUCKET --output dashboard/data/latest.json --profile $env:AWS_PROFILE --region $env:AWS_REGION
    python -m http.server 8080 --directory dashboard
    ```
18. **Bật EventBridge (chỉ khi vận hành định kỳ / đo SLA được chấp thuận):**
    ```powershell
    aws events enable-rule --name weathercloud-lich-thu-thap-60p --profile $env:AWS_PROFILE --region $env:AWS_REGION
    ```

---

## 4. Kiểm chứng Tái triển khai & Rollback / Cleanup

- **Phạm vi đã kiểm chứng tự động:** Cài đặt môi trường sạch (`requirements.txt`), `97/97` pytest PASS, `cfn-lint` trên cả 3 template Tuần 2–4, `dong_goi_lambda.py`, `cau_hinh_s3_lifecycle.py --dry-run`, `xuat_dashboard_tu_aws.py`.
- **Giới hạn:** Chưa thực hiện deploy lại toàn bộ lên một AWS Account mới hoàn toàn; các bước Tuần 1–2 và xác nhận SNS Email vẫn cần thao tác hoặc xác nhận thủ công.
- **Rollback / Cleanup sau bảo vệ:** Thực hiện theo [cleanup-guide.md](cleanup-guide.md).
