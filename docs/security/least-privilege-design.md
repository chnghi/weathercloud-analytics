# Thiết kế Bảo mật IAM Least Privilege (Production Reference)

> [!IMPORTANT]
> **PRODUCTION REFERENCE ONLY — NOT DEPLOYED IN AWS ACADEMY LEARNER LAB**
>
> Môi trường đồ án trên AWS Academy Learner Lab sử dụng `LabRole` dựng sẵn và chịu ràng buộc SCP (không cho phép tạo IAM User/Role mới). Tài liệu này thiết kế kiến trúc phân tách quyền tối thiểu (Least Privilege) để áp dụng khi triển khai lên môi trường Production thực tế; **không** dùng tài liệu này để khẳng định môi trường Learner Lab hiện tại đã triển khai Least Privilege đầy đủ.

---

## 1. Ma trận Quyền AWS API theo Thành phần (Đối chiếu Mã nguồn)

| Thành phần | AWS API / SDK Calls thực tế | Phạm vi tài nguyên | Lý do cần quyền |
|---|---|---|---|
| **Lambda Thu thập (`lambda_thu_thap.py`)** | `secretsmanager:GetSecretValue`, `s3:PutObject`, `logs:CreateLogStream`, `logs:PutLogEvents` | Secret `weathercloud/api-keys`; `s3://<BUCKET>/raw/*`; Log Group `/aws/lambda/weathercloud-thu-thap` | Đọc API key từ Secrets Manager và ghi JSON thô lên `raw/`. |
| **Lambda Chuẩn hóa (`lambda_chuan_hoa.py`)** | `s3:GetObject`, `s3:PutObject`, `logs:CreateLogStream`, `logs:PutLogEvents` | Đọc `raw/*`; ghi `processed/*` và `quarantine/*`; Log Group tương ứng | Đọc dữ liệu thô, chuẩn hóa, ghi bản ghi sạch hoặc quarantine. |
| **Lambda Giám sát (`giam_sat_du_lieu.py`)** | `cloudwatch:PutMetricData`, `sns:Publish`, `logs:CreateLogStream`, `logs:PutLogEvents` | Condition `cloudwatch:namespace = WeatherCloud/Pipeline`; Topic `weathercloud-canh-bao-topic` | Gửi 8 Custom Metrics và phát cảnh báo AQI/Stale data qua SNS. |
| **Step Functions (`weathercloud-pipeline`)** | `lambda:InvokeFunction`, `sqs:SendMessage`, `sns:Publish`, `logs:*` | 3 Lambda ARN cụ thể; `weathercloud-dlq`; `weathercloud-canh-bao-topic` | Điều phối 3 bước, chuyển payload lỗi vào DLQ và thông báo SNS. |
| **EventBridge (`weathercloud-lich-thu-thap-60p`)** | `states:StartExecution`, `sqs:SendMessage` | State Machine `weathercloud-pipeline`; `weathercloud-eventbridge-dlq` | Kích hoạt pipeline theo lịch và gửi lỗi giao nhận vào DLQ riêng. |
| **Glue ETL (`glue_etl_tong_hop.py`)** | `s3:GetObject`, `s3:PutObject`, `s3:DeleteObject`, `s3:ListBucket`, `glue:*` | Đọc `processed/*`, `scripts/*`; ghi/xóa partition `curated/*` | Đọc JSONL và ghi đè dynamic partition Snappy Parquet. |
| **Script Xuất Dashboard (`xuat_dashboard_tu_aws.py`)** | `s3:ListBucket`, `s3:GetObject` (Read-only) | `processed/*`, `quarantine/*` | Xuất `dashboard/data/latest.json` chỉ đọc, không có quyền ghi/xóa. |
| **Deployment Role (CI/CD hoặc Admin)** | `cloudformation:*`, `lambda:*`, `iam:PassRole` (giới hạn tới các Role trên), `s3:*` | Chỉ các stack `weathercloud-*` và bucket dự án | Triển khai hạ tầng và cập nhật mã nguồn. |

---

## 2. Phân biệt Trust Policy và Permission Policy

- **Trust Policy (`AssumeRolePolicyDocument`):** Quy định **ai** được phép đảm nhận Role (ví dụ `lambda.amazonaws.com` cho 3 Lambda Roles; `states.amazonaws.com` cho Step Functions; `events.amazonaws.com` cho EventBridge; `glue.amazonaws.com` cho Glue ETL).
- **Permission Policy:** Quy định Role đó được gọi **API nào** trên **ARN tài nguyên nào**.
- **Lưu ý API không hỗ trợ resource-level:** `cloudwatch:PutMetricData` yêu cầu `Resource: "*"` theo đặc tả AWS, do đó cần khóa phạm vi bằng `Condition: {"StringEquals": {"cloudwatch:namespace": "WeatherCloud/Pipeline"}}`.

---

## 3. Policy Mẫu Tham khảo (Production Only)

### 3.1. `LambdaCollectionRole` — Trust Policy & Permission Policy

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "lambda.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadApiKeysSecret",
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "arn:aws:secretsmanager:us-east-1:<AWS_ACCOUNT_ID>:secret:weathercloud/api-keys-*"
    },
    {
      "Sid": "WriteRawDataOnly",
      "Effect": "Allow",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::<S3_BUCKET>/raw/*"
    },
    {
      "Sid": "WriteOwnLogs",
      "Effect": "Allow",
      "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:us-east-1:<AWS_ACCOUNT_ID>:log-group:/aws/lambda/weathercloud-thu-thap:*"
    }
  ]
}
```

### 3.2. `LambdaMonitoringRole` — CloudWatch Namespace Condition & SNS Topic

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "PutCustomMetricsRestrictedNamespace",
      "Effect": "Allow",
      "Action": "cloudwatch:PutMetricData",
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "cloudwatch:namespace": "WeatherCloud/Pipeline"
        }
      }
    },
    {
      "Sid": "PublishAlertTopicOnly",
      "Effect": "Allow",
      "Action": "sns:Publish",
      "Resource": "arn:aws:sns:us-east-1:<AWS_ACCOUNT_ID>:weathercloud-canh-bao-topic"
    }
  ]
}
```

### 3.3. `DashboardReadOnlyRole` — Chỉ đọc Snapshot S3

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ListProcessedAndQuarantinePrefixes",
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::<S3_BUCKET>",
      "Condition": {
        "StringLike": {
          "s3:prefix": ["processed/*", "quarantine/*"]
        }
      }
    },
    {
      "Sid": "ReadProcessedAndQuarantineObjects",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": [
        "arn:aws:s3:::<S3_BUCKET>/processed/*",
        "arn:aws:s3:::<S3_BUCKET>/quarantine/*"
      ]
    }
  ]
}
```
