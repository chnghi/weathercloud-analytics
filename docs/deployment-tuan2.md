# Hướng dẫn Triển khai Hạ tầng AWS — Phạm vi Tuần 2

## 1. Tài nguyên triển khai trong Tuần 2

- **Tham chiếu từ Tuần 1**: S3 Bucket `weathercloud-analytics-hcm-20261210` (`us-east-1`) và `LabRole` có sẵn.
- **Triển khai mới Tuần 2** (`infrastructure/cloudformation/weathercloud-tuan2.yaml`):
  - `AWS::SecretsManager::Secret` (`weathercloud/api-keys`)
  - `AWS::Lambda::Function`: `weathercloud-thu-thap` (Python 3.11, 256 MB, Timeout 120s) và `weathercloud-kiem-tra-chuan-hoa` (Python 3.11, 256 MB, Timeout 60s)
  - `AWS::Glue::Database` (`weathercloud_db`) & `AWS::Glue::Job` (`weathercloud-etl-tong-hop`, `G.1X` × 2 workers, `FLEX`)
  - `AWS::Athena::WorkGroup` (`weathercloud-workgroup`, giới hạn 100 MB/truy vấn)
- **Không triển khai trong Tuần 2**: Step Functions, EventBridge, SQS DLQ, SNS, CloudWatch Dashboard/Alarms (thuộc Tuần 3).

## 2. Chi phí dự kiến Tuần 2 (`us-east-1`)

- **Secrets Manager**: `$0.40/secret/tháng`.
- **Lambda**: `$0.00` (nằm trong Free Tier 1M requests + 400.000 GB-s).
- **Glue ETL (`G.1X` × 2, `FLEX`, ~2 phút/lần chạy)**: `~$0.02/lần chạy`.
- **Athena**: `$5.00/TB` quét (tối thiểu 10 MB/query -> `~$0.00005/query`).

## 3. Trình tự triển khai

1. Đóng gói Lambda ZIP tương thích Linux x86_64 Python 3.11:
   ```powershell
   .venv\Scripts\python.exe -m scripts.dong_goi_lambda
   ```
2. Tải gói ZIP và script Glue lên S3 Bucket `weathercloud-analytics-hcm-20261210`:
   ```powershell
   aws s3 cp outputs/weathercloud-lambda.zip s3://weathercloud-analytics-hcm-20261210/code/weathercloud-lambda.zip --profile learnerlab --region us-east-1
   aws s3 cp scripts/glue/glue_etl_tong_hop.py s3://weathercloud-analytics-hcm-20261210/scripts/glue/glue_etl_tong_hop.py --profile learnerlab --region us-east-1
   ```
3. Triển khai stack `weathercloud-tuan2`:
   ```powershell
   aws cloudformation create-stack `
     --stack-name weathercloud-tuan2 `
     --template-body file://infrastructure/cloudformation/weathercloud-tuan2.yaml `
     --parameters ParameterKey=LabRoleArn,ParameterValue=<LAB_ROLE_ARN> ParameterKey=S3BucketCode,ParameterValue=weathercloud-analytics-hcm-20261210 `
     --profile learnerlab --region us-east-1
   ```
4. Cập nhật API Key thật vào Secrets Manager (không lưu vào Git) và chạy kiểm thử 2 Lambda.
5. Chạy `sql/tao_bang_athena.sql` trên Athena Workgroup `weathercloud-workgroup` (thay `${S3_BUCKET_NAME}` bằng `weathercloud-analytics-hcm-20261210`).
