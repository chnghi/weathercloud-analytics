# Báo cáo Tổng kết, Nghiệm thu và Bàn giao Tuần 3 — WeatherCloud Analytics

- **Tên dự án**: WeatherCloud Analytics (`Weather/Air-quality Data Collection and Analysis System`)
- **Sinh viên thực hiện**: Châu Hữu Nghị (MSSV: `24110036`) — **Trưởng nhóm**
- **Giảng viên hướng dẫn**: Huỳnh Xuân Phụng
- **Nhánh phát triển**: `develop` | **AWS Region**: `us-east-1` (AWS Academy Learner Lab, Account: `********2909`)
- **Thời gian báo cáo Tuần 3**: `18/12/2026 – 25/12/2026` (Triển khai thực tế: `19/12/2026`)
- **Tổng thời lượng**: `11 giờ 30 phút` (`2 giờ 00 phút` nghiên cứu tài liệu + `9 giờ 30 phút` thiết kế giải pháp, triển khai và hoàn thiện, xem [nhật ký Tuần 3](worklogs/week-03.md))
- **Tài liệu liên quan**: [Phân công công việc](../tasks/todo.md) | [Khai báo AI](ai-usage.md) | [Hướng dẫn triển khai Tuần 3](week3-deployment-guide.md) | [Báo cáo Tích hợp, Bảo mật & Chi phí Tuần 3](week3-integration-security-cost-report.md)
- **Trạng thái nghiệm thu**: **Đã hoàn thành nghiệm thu kỹ thuật và bổ sung đầy đủ `15` ảnh minh chứng AWS Console Tuần 3** trong [`evidence/week-03/github-public/`](../evidence/week-03/github-public/).

---

## 1. Mục tiêu và Phạm vi Công việc Tuần 3

- Kế thừa toàn bộ nền tảng Tuần 1–2 đã nghiệm thu (commit `8ece800`, S3 `weathercloud-analytics-hcm-20261210`, Secrets Manager `weathercloud/api-keys`, 2 Lambda Tuần 2, Glue & Athena) mà không xóa hay tạo trùng tài nguyên.
- Triển khai **AWS Lambda giám sát (`weathercloud-giam-sat`)**, **AWS Step Functions (`weathercloud-pipeline`)** với cơ chế Retry/Catch, **Amazon SQS DLQ** (`weathercloud-dlq`, `weathercloud-eventbridge-dlq`), **Amazon SNS** (`weathercloud-canh-bao-topic`), **Amazon EventBridge** (`weathercloud-lich-thu-thap-60p`), **8 CloudWatch Custom Metrics** (`WeatherCloud/Pipeline`), **Stale Data Detection** (`> 90` phút) và **5 CloudWatch Alarms** qua [`weathercloud-tuan3.yaml`](../infrastructure/cloudformation/weathercloud-tuan3.yaml).
- **Không triển khai trước** các thành phần thuộc Tuần 4 (`AWS::CloudWatch::Dashboard`, đo SLA tổng thể và S3 Lifecycle `90` ngày).

---

## 2. Kiến trúc và Danh sách Tài nguyên AWS Tuần 3 (`weathercloud-tuan3`)

| Dịch vụ | Tài nguyên đã triển khai | Kết quả xác minh thực tế |
|---|---|---|
| **AWS Lambda** | `weathercloud-giam-sat` (`python3.11`, `256 MB`, `60s`) | Handler `src.monitoring.giam_sat_du_lieu.lambda_handler`, dùng `LabRole`. Kiểm tra ngưỡng AQI theo từng thang đo, phát hiện Stale Data `> 90` phút, gửi SNS/SQS và đẩy 8 Custom Metrics lên CloudWatch. |
| **AWS Step Functions** | `weathercloud-pipeline` (Standard Workflow) | Điều phối tuần tự `ThuThapDuLieuAPI` → `ChuanHoaVaKiemTraChatLuong` → `GiamSatVaCanhBaoAQI`; có Retry (2–3 lần, backoff 2.0) và Catch đẩy lỗi sang `GuiVaoSQSDLQ` + `GuiCanhBaoLoiSNS`. |
| **Amazon SQS** | `weathercloud-dlq`, `weathercloud-eventbridge-dlq` | Lưu thông điệp lỗi bất đồng bộ (`MessageRetentionPeriod = 14 ngày`, đủ 4 Resource Tags). |
| **Amazon SNS** | `weathercloud-canh-bao-topic` | Email Subscription `24110036@student.hcmute.edu.vn` ở trạng thái `Confirmed`. |
| **Amazon EventBridge** | `weathercloud-lich-thu-thap-60p` (`rate(60 minutes)`) | Trỏ tới `weathercloud-pipeline` + `weathercloud-eventbridge-dlq` (`MaximumRetryAttempts = 2`). Giữ trạng thái `DISABLED` ngoài lúc kiểm thử để tiết kiệm chi phí. |
| **CloudWatch Metrics & Alarms** | Namespace `WeatherCloud/Pipeline` + `5` Alarms (`weathercloud-*`) | `8` Custom Metrics (`ThanhCongToanPhan`, `ThanhCongMotPhan`, `SoNguonThanhCong`, `SoNguonLoi`, `SoBanGhiHopLe`, `SoBanGhiQuarantine`, `TyLeDuLieuHopLe`, `SoNguonDuLieuCu`) và `5` Alarms nối tới `weathercloud-canh-bao-topic`. |
| **CloudWatch Logs** | `/aws/lambda/weathercloud-giam-sat` + `4` Log Groups Tuần 2 | Toàn bộ `5` Log Groups đã thiết lập `retention = 14 ngày`. |

---

## 3. Kết quả Kiểm chứng Thực tế trên AWS

- **Luồng bình thường & Tích hợp End-to-End:**
  - Phiên 2: `SUCCEEDED` trong `8,340s`.
  - Phiên 3 (hồi quy): `SUCCEEDED` trong `8,247s`.
  - Phiên 4 (EventBridge kích hoạt tự động): execution `983c87e0-..._92e1f151-...` `SUCCEEDED` trong `8,177s` (`TriggeredRules = 1`, `Invocations = 1`).
  - Phiên 5 (Custom Metrics): execution `8aede0e6-0efd-43ad-ab52-cc09b067e9e9` `SUCCEEDED` (`8,143s`), ghi nhận đủ `8` datapoint thực tế trên `WeatherCloud/Pipeline`.
  - Phiên 6 (E2E): execution `c8256539-45c9-49a2-bde9-d4a1261f65d5` `SUCCEEDED` trong `8,255s`, thu thập `4/4` bản ghi hợp lệ (`0` quarantine) lên S3 `processed/.../ngay=19/*_20261219_12.jsonl`.
- **Luồng lỗi, Retry/Catch, SQS DLQ, SNS & CloudWatch Alarm:**
  - Execution kiểm thử lỗi `b07020d5-f02f-4eb7-9100-6ddd97fc4b03` (`15,706s`, `Failed`) thực thi 1 lần gọi ban đầu + 3 lần Retry → Catch đẩy vào `weathercloud-dlq` (Message ID `aa51e784-f3ba-4849-91d2-b28a0490e0bf`) → gửi email thật `[WeatherCloud] Loi thuc thi Pipeline`.
  - Alarm `weathercloud-dlq-co-loi` tự động chuyển `INSUFFICIENT_DATA → ALARM` lúc `19:18:50.970+07:00` do thông điệp minh chứng Phiên 3 trong `weathercloud-dlq`, thực thi SNS Action `Succeeded` lúc `19:18:51.020+07:00` (gửi email cảnh báo thật); `4` Alarm còn lại ở trạng thái `OK`. Do giữ lại có chủ đích `1` message minh chứng Phiên 3 trong `weathercloud-dlq`, sau khi reset tạm về `OK` ở cuối Phiên 5, CloudWatch tự đánh giá lại Alarm này sang `ALARM` ở Phiên 6.
- **Ghi nhận phạm vi trung thực:**
  - EventBridge mới kiểm chứng `1` lần kích hoạt tự động với `rate(60 minutes)` (chưa đo khoảng cách giữa 2 chu kỳ) và giữ `DISABLED` ngoài lúc kiểm thử; `FailedInvocations` trả về `No data available` (`[]`).
  - `weathercloud-eventbridge-dlq` đã cấu hình và gắn quyền SQS Policy, chưa kiểm thử luồng chuyển sự kiện lỗi thực tế.
  - `LabRole` là role mặc định của Learner Lab, chưa thể khẳng định đáp ứng hoàn toàn nguyên tắc *Least Privilege*.
  - Chi phí AWS Cost Explorer (`01/12–20/12/2026`): tổng `0,0972 USD`, trong đó `AmazonCloudWatch = 0,0218 USD` (phản ánh mức sử dụng Custom Metrics/Logs/API thực tế) và `AWS Cost Explorer = 0,0200 USD`.

---

## 4. Lịch sử 6 Commit đã Push Tuần 3 (Nhánh `develop`)

| STT | Commit | Thời gian UTC+7 | Nội dung |
|---:|---|---|---|
| 1 | [`853b2ef`](https://github.com/chnghi/weathercloud-analytics/commit/853b2ef) | 19/12/2026 12:32:45 | Triển khai Lambda giám sát và Step Functions |
| 2 | [`63ca0fd`](https://github.com/chnghi/weathercloud-analytics/commit/63ca0fd) | 19/12/2026 13:45:36 | Kiểm thử Retry, Catch, SQS DLQ và SNS |
| 3 | [`6d1ded5`](https://github.com/chnghi/weathercloud-analytics/commit/6d1ded5) | 19/12/2026 18:26:59 | Triển khai EventBridge tự động thu thập dữ liệu |
| 4 | [`0e030e8`](https://github.com/chnghi/weathercloud-analytics/commit/0e030e8) | 19/12/2026 19:32:02 | Triển khai CloudWatch Custom Metrics và Alarms |
| 5 | [`60d846f`](https://github.com/chnghi/weathercloud-analytics/commit/60d846f) | 19/12/2026 22:01:42 | Kiểm thử tích hợp, bảo mật IAM và chi phí AWS |
| 6 | [`31a2b50`](https://github.com/chnghi/weathercloud-analytics/commit/31a2b50) | 19/12/2026 22:36:24 | Hoàn thiện hồ sơ báo cáo tiến độ tuần 3 |

---

## 5. Danh mục 15 Ảnh Minh chứng AWS Console (`evidence/week-03/github-public/`)

| STT | Tên tệp | Nội dung minh chứng |
|---:|---|---|
| 1 | [`01-lambda-monitoring.png`](../evidence/week-03/github-public/01-lambda-monitoring.png) | Lambda `weathercloud-giam-sat` (Python 3.11, 256 MB, `LabRole`) |
| 2 | [`02-step-functions-workflow.png`](../evidence/week-03/github-public/02-step-functions-workflow.png) | Định nghĩa & Graph view Step Functions `weathercloud-pipeline` |
| 3 | [`03-step-functions-execution-success.png`](../evidence/week-03/github-public/03-step-functions-execution-success.png) | Execution thành công (`8,340s`) |
| 4 | [`04-step-functions-execution-failure.png`](../evidence/week-03/github-public/04-step-functions-execution-failure.png) | Execution nhánh lỗi (`15,706s`, Retry → Catch → SQS DLQ → SNS) |
| 5 | [`05-sqs-dlq-message.png`](../evidence/week-03/github-public/05-sqs-dlq-message.png) | Thông điệp lỗi thực tế trong SQS `weathercloud-dlq` |
| 6 | [`06-sns-subscription-confirmed.png`](../evidence/week-03/github-public/06-sns-subscription-confirmed.png) | Email Subscription `Confirmed` trên `weathercloud-canh-bao-topic` |
| 7 | [`07-sns-email-notification.png`](../evidence/week-03/github-public/07-sns-email-notification.png) | Email cảnh báo thật `[WeatherCloud] Loi thuc thi Pipeline` |
| 8 | [`08-eventbridge-rule.png`](../evidence/week-03/github-public/08-eventbridge-rule.png) | EventBridge Rule `weathercloud-lich-thu-thap-60p` (`rate(60 minutes)`, `Disabled`) |
| 9 | [`09-eventbridge-target.png`](../evidence/week-03/github-public/09-eventbridge-target.png) | Target `weathercloud-pipeline`, Retry policy & `weathercloud-eventbridge-dlq` |
| 10 | [`10-eventbridge-triggered-execution.png`](../evidence/week-03/github-public/10-eventbridge-triggered-execution.png) | Execution kích hoạt tự động từ EventBridge (`8,177s`, `Succeeded`) |
| 11 | [`11-eventbridge-monitoring.png`](../evidence/week-03/github-public/11-eventbridge-monitoring.png) | Tab Monitoring (`MatchedEvents=1`, `Invocations=1`, `TriggeredRules=1`) |
| 12 | [`12-cloudwatch-custom-metrics.png`](../evidence/week-03/github-public/12-cloudwatch-custom-metrics.png) | Biểu đồ Custom Metrics `WeatherCloud/Pipeline` có datapoint thực tế |
| 13 | [`13-cloudwatch-alarms-list.png`](../evidence/week-03/github-public/13-cloudwatch-alarms-list.png) | Danh sách 5 CloudWatch Alarms cùng trạng thái và ngưỡng |
| 14 | [`14-cloudwatch-alarm-detail.png`](../evidence/week-03/github-public/14-cloudwatch-alarm-detail.png) | Chi tiết `weathercloud-dlq-co-loi` (`In alarm` & SNS Action) |
| 15 | [`15-cloudwatch-alarm-sns-email.png`](../evidence/week-03/github-public/15-cloudwatch-alarm-sns-email.png) | Email cảnh báo thật từ CloudWatch Alarm `weathercloud-dlq-co-loi` qua SNS |

---

## 6. Kiểm thử Hồi quy & Kế hoạch Tuần 4 (`25/12/2026 – 01/01/2027`)

- **Kiểm thử tự động toàn dự án:** `pytest -v` đạt **`63/63` tests PASS**; `python -m compileall -q src tests scripts` (`exit = 0`); `cfn-lint` trên `weathercloud-tuan2.yaml` và `weathercloud-tuan3.yaml` (`exit = 0`); kiểm tra JSON `pipeline-state-machine.json` (`exit = 0`).
- **Kế hoạch Tuần 4 (`25/12/2026 – 01/01/2027`):** Xây dựng CloudWatch Dashboard tổng hợp, đo SLA toàn hệ thống, cấu hình S3 Lifecycle 90 ngày, kiểm thử tổng thể, tối ưu chi phí và hoàn thiện hồ sơ bảo vệ đồ án.
