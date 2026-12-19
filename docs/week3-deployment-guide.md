# Hướng dẫn Triển khai và Vận hành Hệ thống Tuần 3

Tài liệu hướng dẫn từng bước triển khai và kiểm thử hạ tầng phạm vi **Tuần 3** trên **AWS Academy Learner Lab (`us-east-1`, profile `learnerlab`, IAM `LabRole`)** cho hệ thống **WeatherCloud Analytics** (Account: `********2909`).

---

## 1. Điều kiện tiên quyết (Kế thừa Tuần 2)

- Đã hoàn thành phạm vi Tuần 2 (commit nền tảng `8ece800`):
  - Stack CloudFormation `weathercloud-tuan2` đã triển khai 2 Lambda (`weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`).
  - Amazon S3 Bucket `weathercloud-analytics-hcm-20261210` (Block Public Access 4/4, `SSE-S3`, Versioning).
  - AWS Secrets Manager `weathercloud/api-keys` đã lưu API Key hợp lệ.
- Python `3.11.9` với `.venv`, cài đặt `requirements.txt`, và profile AWS CLI `learnerlab` đang còn hiệu lực.

---

## 2. Đóng gói Lambda chuẩn Linux & Upload lên S3

1. **Đóng gói gói triển khai `outputs/weathercloud-lambda.zip` (tương thích `x86_64`, Python `3.11`):**
   ```powershell
   .\.venv\Scripts\python.exe scripts\dong_goi_lambda.py
   ```
2. **Upload lên S3 `code/` và cập nhật code Lambda giám sát (nếu đã tạo trước đó):**
   ```powershell
   aws s3 cp outputs\weathercloud-lambda.zip s3://weathercloud-analytics-hcm-20261210/code/weathercloud-lambda.zip --profile learnerlab --region us-east-1
   aws lambda update-function-code --function-name weathercloud-giam-sat --s3-bucket weathercloud-analytics-hcm-20261210 --s3-key code/weathercloud-lambda.zip --profile learnerlab --region us-east-1
   ```

---

## 3. Triển khai / Cập nhật CloudFormation Stack Tuần 3

1. **Kiểm tra tĩnh template:**
   ```powershell
   .\.venv\Scripts\cfn-lint.exe infrastructure\cloudformation\weathercloud-tuan3.yaml
   ```
2. **Triển khai stack `weathercloud-tuan3` (kế thừa `LabRole`, không tạo IAM User/Role mới):**
   ```powershell
   aws cloudformation deploy `
     --template-file infrastructure/cloudformation/weathercloud-tuan3.yaml `
     --stack-name weathercloud-tuan3 `
     --parameter-overrides `
       LabRoleArn="arn:aws:iam::********2909:role/LabRole" `
       LambdaThuThapArn="arn:aws:lambda:us-east-1:********2909:function:weathercloud-thu-thap" `
       LambdaThuThapName="weathercloud-thu-thap" `
       LambdaChuanHoaArn="arn:aws:lambda:us-east-1:********2909:function:weathercloud-kiem-tra-chuan-hoa" `
       S3BucketCode="weathercloud-analytics-hcm-20261210" `
       S3KeyCode="code/weathercloud-lambda.zip" `
       EmailCanhBao="" `
     --profile learnerlab --region us-east-1
   ```
   *(Thay `********2909` bằng AWS Account ID thực tế khi chạy lệnh cục bộ; không đưa Account ID đầy đủ hay credentials vào tài liệu GitHub.)*

---

## 4. Xác nhận Email Subscription cho SNS Topic

1. **Đăng ký Email Subscription cho Topic `weathercloud-canh-bao-topic`:**
   ```powershell
   aws sns subscribe `
     --topic-arn "arn:aws:sns:us-east-1:********2909:weathercloud-canh-bao-topic" `
     --protocol email `
     --notification-endpoint "<email-nhan-canh-bao>" `
     --profile learnerlab --region us-east-1
   ```
2. Mở hộp thư đã đăng ký và nhấn **Confirm subscription** trong email từ AWS Notifications.
3. Kiểm tra lại `SubscriptionsConfirmed = 1` bằng `aws sns get-topic-attributes`.

---

## 5. Kiểm thử Step Functions (Luồng thành công & Luồng lỗi Retry/Catch)

- **Chạy luồng bình thường:**
  ```powershell
  aws stepfunctions start-execution `
    --state-machine-arn "arn:aws:states:us-east-1:********2909:stateMachine:weathercloud-pipeline" `
    --input "{}" `
    --profile learnerlab --region us-east-1
  ```
- **Kiểm tra lịch sử và trạng thái:**
  ```powershell
  aws stepfunctions describe-execution --execution-arn "<ExecutionArn>" --profile learnerlab --region us-east-1
  ```
- **Kiểm thử luồng Retry/Catch → SQS DLQ → SNS:** Khi `ThuThapDuLieuAPI` vượt quá số lần Retry (`MaxAttempts = 3`, backoff `2.0`), nhánh Catch tự động đẩy thông điệp vào SQS `weathercloud-dlq` và gửi email cảnh báo `[WeatherCloud] Loi thuc thi Pipeline` qua `weathercloud-canh-bao-topic`.

---

## 6. Bật / Tắt EventBridge Rule `weathercloud-lich-thu-thap-60p`

- **Bật tạm để kiểm chứng kích hoạt tự động `rate(60 minutes)`:**
  ```powershell
  aws events enable-rule --name weathercloud-lich-thu-thap-60p --profile learnerlab --region us-east-1
  ```
- **Tắt lại ngay sau khi kiểm chứng để tiết kiệm chi phí:**
  ```powershell
  aws events disable-rule --name weathercloud-lich-thu-thap-60p --profile learnerlab --region us-east-1
  aws events describe-rule --name weathercloud-lich-thu-thap-60p --query "{Name:Name,State:State,Schedule:ScheduleExpression}" --profile learnerlab --region us-east-1
  ```

---

## 7. Kiểm tra CloudWatch Custom Metrics, 5 Alarms & Log Retention 14 ngày

- **Kiểm tra Custom Metrics trên Namespace `WeatherCloud/Pipeline`:**
  ```powershell
  aws cloudwatch list-metrics --namespace WeatherCloud/Pipeline --profile learnerlab --region us-east-1
  ```
- **Kiểm tra trạng thái 5 CloudWatch Alarms (`weathercloud-*`):**
  ```powershell
  aws cloudwatch describe-alarms --alarm-name-prefix weathercloud- --query "MetricAlarms[].{Name:AlarmName,State:StateValue,Metric:MetricName,Threshold:Threshold}" --profile learnerlab --region us-east-1
  ```
- **Kiểm tra Log Retention 14 ngày cho các Log Groups:**
  ```powershell
  aws logs describe-log-groups --log-group-name-prefix /aws/lambda/weathercloud --query "logGroups[].{Name:logGroupName,Retention:retentionInDays}" --profile learnerlab --region us-east-1
  ```

---

## 8. Kiểm thử hồi quy Local

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m compileall -q src tests scripts
.\.venv\Scripts\cfn-lint.exe infrastructure\cloudformation\weathercloud-tuan2.yaml infrastructure\cloudformation\weathercloud-tuan3.yaml
.\.venv\Scripts\python.exe -m json.tool infrastructure\step-functions\pipeline-state-machine.json > $null
```
