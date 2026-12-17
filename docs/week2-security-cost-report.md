# Báo cáo Rà soát Bảo mật IAM và Chi phí AWS (Phiên 4)

- **Ngày kiểm tra**: `17/12/2026` (AWS Region: `us-east-1`, Account: `********2909`, Nhánh: `develop`).

## 1. Rà soát IAM `LabRole` & Quyền truy cập Lambda

- **IAM Role sử dụng**: Toàn bộ 2 hàm Lambda (`weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`) và Glue Job (`weathercloud-etl-tong-hop`) đều dùng `LabRole` có sẵn của AWS Academy Learner Lab (không tự tạo IAM User/Role mới).
- **Chính sách gắn trên `LabRole`**: Gồm 4 AWS Managed Policies (`AmazonSSMManagedInstanceCore`, `AmazonEKSClusterPolicy`, `AmazonEC2ContainerRegistryReadOnly`, `AmazonEKSWorkerNodePolicy`) và 3 Learner Lab Managed Policies (`VocLabPolicy1`, `VocLabPolicy2`, `VocLabPolicy3`), `0` inline policy.
- **Cấu hình an toàn của 2 Lambda Function**:
  - `weathercloud-thu-thap`: `python3.11`, `256 MB`, `Timeout = 120s`, biến môi trường chỉ chứa `AWS_SECRET_NAME = weathercloud/api-keys`, `S3_BUCKET_NAME`, `LOCATION_NAME`, `LATITUDE`, `LONGITUDE` — **không** lưu API Key trực tiếp trong biến môi trường.
  - `weathercloud-kiem-tra-chuan-hoa`: `python3.11`, `256 MB`, `Timeout = 60s`, không cần quyền đọc Secrets Manager.
- **Lưu ý đặc thù Learner Lab**: `LabRole` là IAM Role được cung cấp sẵn bởi môi trường AWS Academy Learner Lab với phạm vi quyền dùng chung cho nhiều dịch vụ, vì vậy **chưa thể khẳng định đáp ứng hoàn toàn nguyên tắc quyền tối thiểu (Least Privilege)**; không thay đổi IAM policies của `LabRole` trong phạm vi đồ án và khi chuyển sang môi trường production cần tách Execution Role riêng cho từng Lambda/Glue Job.

## 2. Kiểm tra Bảo mật Amazon S3 (`weathercloud-analytics-hcm-20261210`)

| Hạng mục kiểm tra | Kết quả thực tế trên AWS | Đánh giá |
|---|---|---|
| Block Public Access | `BlockPublicAcls = true`, `IgnorePublicAcls = true`, `BlockPublicPolicy = true`, `RestrictPublicBuckets = true` | Đạt chuẩn |
| Default Encryption | `SSEAlgorithm = AES256` (SSE-S3) | Đạt chuẩn |
| Versioning | `Status = Enabled` | Đạt chuẩn |
| Object Ownership | `BucketOwnerEnforced` (tắt ACL) | Đạt chuẩn |
| Bucket Policy | `NoSuchBucketPolicy` (không có policy công khai) | Đạt chuẩn |
| Resource Tags | `Project=WeatherCloud-Analytics`, `Owner=student`, `Environment=Learner-Lab`, `Week=Week-01` | Đạt đủ 4 tag |

## 3. Kiểm tra Secrets Manager, Mã nguồn & `.gitignore`

- **Secrets Manager (`weathercloud/api-keys`)**: Đã lưu key API an toàn ngoài mã nguồn, gắn đủ 4 Resource Tags (`Project`, `Owner`, `Environment`, `Week=Week-02`), `RotationEnabled = null`.
- **Quét mã nguồn & Git**:
  - `git ls-files` chỉ theo dõi `.env.example` (không theo dõi `.env`, `.pem`, `.key`, `.zip`, `data/`).
  - Quét `82` tệp đang theo dõi trong repository đối với các mẫu `AKIA...`, `ASIA...`, `aws_secret_access_key`, `aws_session_token`, `OPENWEATHER_API_KEY`, `VISUAL_CROSSING_API_KEY`: **`0` phát hiện lộ bí mật**.
- **Rà soát `.gitignore`**: Che chắn đúng `.env`, `.env.*` (ngoại trừ `!.env.example`), `.venv/`, `data/`, `*.zip`, `evidence/private/`, và `evidence/**/*.png` (hiện mở ngoại lệ `github-public/` cho `week-01`; nếu bổ sung ảnh công khai cho `week-02` cần thêm ngoại lệ tương ứng).
- **CloudWatch Logs**: Kiểm tra các log stream gần nhất của `/aws/lambda/weathercloud-thu-thap`, `/aws/lambda/weathercloud-kiem-tra-chuan-hoa` và `/aws-glue/jobs/error` cho thấy **`0` phát hiện chuỗi API Key hay AWS credentials**. Đã thiết lập và xác minh thời gian lưu giữ **`14` ngày** (`put-retention-policy --retention-in-days 14`) cho cả 4 Log Groups thuộc dự án (thay vì `Never expire`).

## 4. Thống kê tài nguyên AWS đang sử dụng (Phạm vi Tuần 1–2)

| Dịch vụ | Tài nguyên thực tế tại `us-east-1` | Trạng thái / Dung lượng |
|---|---|---|
| Amazon S3 | Bucket `weathercloud-analytics-hcm-20261210` | `310` objects, **`4,142,199 bytes`** (~`3.95 MB`) |
| AWS Secrets Manager | Secret `weathercloud/api-keys` | Hoạt động (`Week-02` tags) |
| AWS Lambda | `weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa` | `Active` (`python3.11`, `256 MB`) |
| AWS Glue | DB `weathercloud_db` (`4` bảng), Job `weathercloud-etl-tong-hop` | Đã chạy 1 lần (`SUCCEEDED`, `145s`) |
| Amazon Athena | Workgroup `weathercloud-workgroup` | `ENABLED` |
| CloudWatch Logs | `4` Log Groups (`/aws/lambda/...`, `/aws-glue/jobs/...`) | Hoạt động (`Retention = 14 ngày`) |

*Ghi chú: Không có tài nguyên Tuần 3 (EventBridge, Step Functions, SNS, SQS DLQ) được triển khai trong phiên này.*

## 5. Phân tích Chi phí thực tế & Ước tính (`us-east-1`)

- **Phân biệt chi phí trên hóa đơn và chi phí ước tính**:
  - **Chi phí đã ghi nhận trên hóa đơn (`aws ce get-cost-and-usage`)**: Tại thời điểm kiểm tra (`2026-12-01` → `2026-12-18`), Cost Explorer ghi nhận **`UnblendedCost = 0 USD`** (do độ trễ cập nhật dữ liệu billing của AWS).
  - **Chi phí ước tính phát sinh từ các phiên kiểm thử thực tế (~`0,036 USD`)**:
    - **AWS Glue ETL** (`1` lần chạy, `290.0 DPU-seconds` = `0.0806 DPU-hours` × `$0.29/DPU-hour` FLEX): **`~0.023 USD`**.
    - **AWS Secrets Manager** (`1` secret, `$0.40/secret/tháng` tính theo ngày): **`~0.013 USD/ngày`** (nếu duy trì cả tháng là `$0.40 USD`).
    - **Amazon Athena** (`$5.00/TB`, áp dụng **mức tính phí tối thiểu `10 MB` cho mỗi truy vấn có quét dữ liệu**; các lệnh DDL `CREATE EXTERNAL TABLE` / `MSCK REPAIR TABLE` quét `0 bytes` không tính phí): Với `12` truy vấn `SELECT` đã chạy qua Phiên 2 (`5` truy vấn) và Phiên 3 (`7` truy vấn), mỗi truy vấn đều `< 1 MB` nên bị làm tròn lên mức tối thiểu `10 MB` → tổng mức tính phí `12 × 10 MB = 120 MB` (`~0.000114 TB` × `$5/TB` ≈ **`0.00057 USD`**).
    - **Amazon S3** (`3.95 MB` Standard): **`< 0.0001 USD/tháng`**.
    - **AWS Lambda & CloudWatch Logs**: Nằm trong **Free Tier** (**`0.00 USD`**).
    - **Tổng chi phí ước tính thực tế trong ngày kiểm thử**: **~`0,036 USD`** (rất nhỏ so với hạn mức Learner Lab, tách biệt rõ với mức `0 USD` hiển thị tại thời điểm kiểm tra Cost Explorer).

## 6. Đánh giá mức độ tối ưu & Đề xuất cải thiện (Phạm vi Tuần 2)

- **Điểm đã tối ưu tốt**:
  - Glue dùng `ExecutionClass = FLEX` (`$0.29` thay vì `$0.44/DPU-hour` Standard), `NumberOfWorkers = 2` (`G.1X`), và `coalesce(1)` xuất Snappy Parquet giúp giảm **`42.5%`** dung lượng lưu trữ (`curated/` vs `processed/`) và giảm **`95.37%`–`95.38%`** dung lượng quét Athena.
  - Lambda dùng `256 MB` với timeout hợp lý (`120s` / `60s`) và không nhúng secret vào biến môi trường.
- **Đã hoàn tất trong Phiên 4**:
  1. **Đặt Retention `14` ngày cho 4 CloudWatch Log Groups** thay vì `Never expire`, tránh tích lũy log không cần thiết.
- **Đề xuất cho các giai đoạn tiếp theo**:
  1. **Chỉ định rõ ngoại lệ `github-public/` cho Tuần 2 trong `.gitignore`** nếu cần commit ảnh minh chứng đã che thông tin nhạy cảm vào `evidence/week-02/github-public/`.
  2. **Chính sách Lifecycle cho S3** và **tách IAM Role tối thiểu** khi chuyển từ Learner Lab sang tài khoản AWS chính thức.
