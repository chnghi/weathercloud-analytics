# Hướng dẫn Triển khai và Vận hành Hệ thống Tuần 2

Tài liệu hướng dẫn từng bước cấu hình môi trường, triển khai hạ tầng phạm vi Tuần 2 trên **AWS Academy Learner Lab (`us-east-1`)**, kiểm thử Lambda, Glue ETL, Amazon Athena, theo dõi CloudWatch Logs/chi phí và thu thập minh chứng.

---

## 1. Kiến trúc & Luồng dữ liệu Tuần 2

1. **Thu thập (`weathercloud-thu-thap`)**: Đọc API Key từ `Secrets Manager` (`weathercloud/api-keys`), gọi 3 nguồn (`Open-Meteo`, `OpenWeather`, `Visual Crossing`) cho TP. Hồ Chí Minh (`10.8231, 106.6297`), lưu JSON gốc vào `s3://<bucket>/raw/`.
2. **Chuẩn hóa & Data Quality (`weathercloud-kiem-tra-chuan-hoa`)**: Chuẩn hóa mốc thời gian về **UTC** (`...Z`), giữ nguyên `null`, tách riêng schema thời tiết và chất lượng không khí (không trộn thang AQI), tách bản ghi lỗi sang `quarantine/` và ghi bản ghi hợp lệ theo phân vùng `nguon/nam/thang/ngay` vào `processed/`.
3. **Tổng hợp Parquet (`weathercloud-etl-tong-hop`)**: AWS Glue 4.0 đọc `processed/`, khử trùng lặp theo `id_ban_ghi`, ghi Snappy Parquet vào `curated/` với `partitionOverwriteMode = dynamic`.
4. **Truy vấn phân tích (`weathercloud-workgroup`)**: Amazon Athena truy vấn bảng JSON (`thoi_tiet`, `chat_luong_khong_khi`) hoặc bảng Parquet (`thoi_tiet_curated`, `chat_luong_khong_khi_curated`).

---

## 2. Cấu hình môi trường & Giới hạn Learner Lab

- **Môi trường Python**: Python `3.11.9` với `.venv`, cài đặt `pip install -r requirements.txt`.
- **Biến môi trường cục bộ**: Sao chép `.env.example` thành `.env`, điền `OPENWEATHER_API_KEY`, `VISUAL_CROSSING_API_KEY`, `S3_BUCKET_NAME` (không commit `.env`).
- **AWS CLI**: Cấu hình profile `learnerlab` tại `us-east-1` và xác minh bằng `aws sts get-caller-identity --profile learnerlab --region us-east-1`.
- **Giới hạn AWS Academy Learner Lab cần lưu ý**:
  - Phiên Learner Lab có thời hạn tạm thời; khi hết phiên cần cập nhật lại credentials mới cho profile `learnerlab`.
  - Không được tạo IAM User/Role mới; sử dụng `LabRole` có sẵn (phạm vi quyền dùng chung nên chưa khẳng định Least Privilege).
  - Tuân thủ ngân sách lab: chỉ chạy Glue ETL khi cần và giữ `EventBridge`/`Step Functions` ở Tuần 3.

---

## 3. Đóng gói Lambda & Triển khai CloudFormation Tuần 2

1. **Kiểm tra tĩnh template**:
   ```powershell
   .\.venv\Scripts\cfn-lint.exe infrastructure\cloudformation\weathercloud-tuan2.yaml
   ```
2. **Đóng gói Lambda ZIP tương thích Amazon Linux (`x86_64`, `python3.11`)**:
   ```powershell
   .\.venv\Scripts\python.exe scripts\dong_goi_lambda.py
   aws s3 cp outputs\weathercloud-lambda.zip s3://weathercloud-analytics-hcm-20261210/code/weathercloud-lambda.zip --profile learnerlab --region us-east-1
   ```
3. **Triển khai stack CloudFormation phạm vi Tuần 2**:
   ```powershell
   aws cloudformation deploy `
     --template-file infrastructure/cloudformation/weathercloud-tuan2.yaml `
     --stack-name weathercloud-tuan2 `
     --parameter-overrides LabRoleArn="<ARN_LabRole>" TenBucketS3="weathercloud-analytics-hcm-20261210" S3BucketCode="weathercloud-analytics-hcm-20261210" S3KeyCode="code/weathercloud-lambda.zip" `
     --profile learnerlab --region us-east-1
   ```
4. **Cập nhật API Key vào Secrets Manager** (thực hiện trực tiếp qua AWS Console hoặc CLI với tệp JSON tạm cục bộ, **không** đưa key vào lịch sử Git).

---

## 4. Kiểm thử Lambda, Glue ETL & Truy vấn Athena

- **Kiểm thử Lambda**:
  ```powershell
  aws lambda invoke --function-name weathercloud-thu-thap --payload "{}" outputs\resp_thu_thap.json --profile learnerlab --region us-east-1
  aws lambda invoke --function-name weathercloud-kiem-tra-chuan-hoa --payload "{}" outputs\resp_chuan_hoa.json --profile learnerlab --region us-east-1
  ```
- **Chạy Glue ETL (`1` lần cho mỗi lô dữ liệu mới)**:
  ```powershell
  aws glue start-job-run --job-name weathercloud-etl-tong-hop --profile learnerlab --region us-east-1
  aws glue get-job-run --job-name weathercloud-etl-tong-hop --run-id "<JobRunId>" --query "JobRun.{State:JobRunState,ExecutionTime:ExecutionTime,DPUSeconds:DPUSeconds}" --profile learnerlab --region us-east-1
  ```
- **Khởi tạo bảng Athena & chạy phân tích**: Thực thi [`sql/tao_bang_athena.sql`](../sql/tao_bang_athena.sql) (thay `${S3_BUCKET_NAME}` bằng tên bucket thực tế) và các truy vấn mẫu trong [`sql/truy_van_phan_tich.sql`](../sql/truy_van_phan_tich.sql) trên workgroup `weathercloud-workgroup`.

---

## 5. Kiểm tra CloudWatch Logs, Secrets Manager & Chi phí AWS

- **Secrets Manager (chỉ kiểm tra metadata, không in giá trị secret)**:
  ```powershell
  aws secretsmanager describe-secret --secret-id weathercloud/api-keys --query "{Name:Name,LastChangedDate:LastChangedDate,Tags:Tags}" --profile learnerlab --region us-east-1
  ```
- **CloudWatch Logs & Retention (`14` ngày)**:
  ```powershell
  aws logs describe-log-groups --log-group-name-prefix /aws/lambda/weathercloud --query "logGroups[].{Name:logGroupName,Retention:retentionInDays}" --profile learnerlab --region us-east-1
  aws logs describe-log-groups --log-group-name-prefix /aws-glue/jobs --query "logGroups[].{Name:logGroupName,Retention:retentionInDays}" --profile learnerlab --region us-east-1
  ```
- **Kiểm tra chi phí trên Cost Explorer**:
  ```powershell
  aws ce get-cost-and-usage --time-period Start=2026-12-01,End=2026-12-18 --granularity MONTHLY --metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE --profile learnerlab --region us-east-1
  ```
  *Lưu ý*: Cost Explorer có độ trễ cập nhật dữ liệu billing; Amazon Athena tính phí `$5.00/TB` với **mức tối thiểu `10 MB` cho mỗi truy vấn có quét dữ liệu** (lệnh DDL `CREATE TABLE` / `MSCK REPAIR TABLE` quét `0 bytes` không tính phí).

---

## 6. Checklist Ảnh minh chứng AWS Console (Tuần 2)

Đã thu thập, kiểm tra bảo mật và lưu bản công khai tại `../evidence/week-02/github-public/`:

1. [x] **AWS Lambda** (`01-lambda-functions.png`): Danh sách 2 hàm (`weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`), Runtime `Python 3.11`, Package type `Zip`.
2. [x] **Secrets Manager** (`02-secrets-manager.png`): Secret `weathercloud/api-keys` và 4 Resource Tags *(không mở `Retrieve secret value`)*.
3. [x] **Amazon S3 Data Lake** (`03-s3-datalake.png`): Các thư mục `raw/`, `processed/`, `quarantine/`, `curated/` trong Bucket `weathercloud-analytics-hcm-20261210`.
4. [x] **AWS Glue** (`04-glue-etl-job.png`): Lịch sử chạy Job `weathercloud-etl-tong-hop` trạng thái `Succeeded` (`2 m 25 s`, `2 DPUs`, `G.1X`, `Glue 4.0`, `Flex`).
5. [x] **Amazon Athena** (`05-athena-queries.png`): Kết quả truy vấn phân tích trên `weathercloud-workgroup` (`weathercloud_db.thoi_tiet_curated`) hiển thị `Completed`, `open_meteo` (`721`), `visual_crossing` (`721`), `Data scanned: 31.54 KB`, `Run time: 1.003 sec`.
6. [x] **CloudWatch Logs** (`06-cloudwatch-logs.png`): Danh sách 4 Log Groups của dự án với `Retention = 2 weeks` (`14` ngày).
