# Mục lục Tài liệu — WeatherCloud Analytics

Trang điều hướng tổng hợp toàn bộ tài liệu của dự án trên nhánh `develop`.

## 1. Architecture (Kiến trúc & Dữ liệu)

- [architecture.md](architecture/architecture.md): Kiến trúc Serverless Data Pipeline, sơ đồ Mermaid, luồng xử lý, Data Quality, xử lý lỗi và SLA dự kiến.
- [data-schema.md](architecture/data-schema.md): Thiết kế schema thời tiết & chất lượng không khí (UTC, giữ `null`, tách thang AQI) và cấu trúc S3 Partition.
- [aws-resources.md](architecture/aws-resources.md): Danh sách tài nguyên AWS, quy tắc đặt tên, Resource Tags, phân tích S3 Lifecycle 90 ngày và Glue worker sizing.

## 2. AWS Foundation (Hạ tầng nền tảng Tuần 1)

- [aws-foundation-assessment.md](aws-foundation-assessment.md): Kết quả kiểm tra STS, `LabRole`, Default VPC/Subnets/Route Table/IGW và khởi tạo S3 Bucket `weathercloud-analytics-hcm-20261210`.
- [repository-audit.md](repository-audit.md): Báo cáo rà soát tính đầy đủ, liên kết, bảo mật và trạng thái Git của repository Tuần 1.

## 3. Weekly Reports (Báo cáo tuần)

- [week-01.md](weekly-reports/week-01.md): Báo cáo tiến độ Tuần 1 (kết quả thực tế, bảng đối chiếu yêu cầu, lịch sử commit và kế hoạch Tuần 2).

## 4. Worklogs & Phân công (Nhật ký & Tiến độ)

- [worklogs/week-01.md](worklogs/week-01.md): Nhật ký phân bổ thời gian làm việc thực tế của sinh viên trong Tuần 1 (`8 giờ 20 phút`).
- [worklogs/week-02.md](worklogs/week-02.md): Nhật ký phân bổ thời gian làm việc thực tế của sinh viên trong Tuần 2 (`13 giờ 57 phút`).
- [worklogs/week-03.md](worklogs/week-03.md): Nhật ký phân bổ thời gian làm việc thực tế của sinh viên trong Tuần 3 (`11 giờ 30 phút`).
- [worklogs/week-04.md](worklogs/week-04.md): Nhật ký phân bổ thời gian làm việc Tuần 4 (`21 giờ 08 phút` tạm tính sau khi trừ nghỉ ước tính; tách rõ giờ SV và thời gian AI/chuyển tiếp).
- [tasks/todo.md](../tasks/todo.md): Bảng phân công công việc và checklist tiến độ Tuần 1–4.

## 5. Evidence (Minh chứng)

- [evidence-checklist.md](evidence-checklist.md): Danh sách 8 ảnh minh chứng AWS Console Tuần 1 kèm đường dẫn trực tiếp tới `evidence/week-01/github-public/`.
- [`evidence/week-02/github-public/`](../evidence/week-02/github-public/): Thư mục `6` ảnh minh chứng AWS Console Tuần 2 (`01-lambda-functions.png` → `06-cloudwatch-logs.png`).
- [`evidence/week-03/github-public/`](../evidence/week-03/github-public/): Thư mục `15` ảnh minh chứng AWS Console Tuần 3 (`01-lambda-monitoring.png` → `15-cloudwatch-alarm-sns-email.png`).
- [`evidence/week-04/github-public/`](../evidence/week-04/github-public/): Thư mục `65` ảnh minh chứng Tuần 4 (`01`–`63` đã push; `64`–`65` chờ commit cuối).

## 6. Testing & Deployment (Kiểm thử & Triển khai)

- [week4-sla-report.md](week4-sla-report.md): Đo lường SLA 3 chu kỳ EventBridge liên tiếp.
- [week4-aws-integration-report.md](week4-aws-integration-report.md): Kiểm thử tích hợp End-to-End AWS Glue/Athena.
- [week4-advanced-analytics-report.md](week4-advanced-analytics-report.md): Phân tích dữ liệu chuyên sâu & Athena Benchmark (`Q1 -96,79%`, `Q2 -95,29%`).
- [week4-forecasting-report.md](week4-forecasting-report.md): Dự báo chất lượng không khí đa mô hình (`720h`, `540/540` leakage audit).
- [week4-final-technical-validation.md](week4-final-technical-validation.md): Kiểm định kỹ thuật & độ tin cậy AWS Phiên 8F-B.
- [week4-cost-optimization-report.md](week4-cost-optimization-report.md): Tối ưu chi phí AWS & Kịch bản Production.
- [week4-rubric-assessment.md](week4-rubric-assessment.md): Đánh giá tự đối chiếu theo Rubric tham chiếu.
- [final-report/video-demo.md](final-report/video-demo.md): Hồ sơ video demo cuối kỳ (`WeatherCloud_Analytics_Final.mp4`, Google Drive `HTTP 200`).
- [final-report/week4-submission-facts.md](final-report/week4-submission-facts.md): Bảng tổng hợp dữ liệu nộp báo cáo Tuần 4.
- [cleanup-guide.md](cleanup-guide.md): Hướng dẫn dọn dẹp tài nguyên sau bảo vệ (`CLEANUP NOT EXECUTED`).

- [week2-deployment-guide.md](week2-deployment-guide.md): Hướng dẫn cấu hình môi trường, triển khai CloudFormation Tuần 2, kiểm thử Lambda, Glue ETL, Athena, CloudWatch Logs và checklist ảnh Console.
- [week2-lambda-verification.md](week2-lambda-verification.md): Báo cáo kiểm thử Lambda, Secrets Manager, CloudWatch Logs và idempotency (Phiên 1).
- [week2-s3-dq-athena-report.md](week2-s3-dq-athena-report.md): Báo cáo kiểm tra S3 Data Lake, Historical Backfill 30 ngày (`98,33%`), 96 quarantine và Athena (Phiên 2).
- [week2-glue-athena-report.md](week2-glue-athena-report.md): Báo cáo nghiệm thu Glue ETL Parquet (`curated/`) và hiệu năng giảm `95,37%` quét Athena (Phiên 3).
- [week2-security-cost-report.md](week2-security-cost-report.md): Báo cáo rà soát bảo mật IAM `LabRole`, S3, Secrets Manager, Log retention 14 ngày và chi phí AWS (Phiên 4).
- [week2-testing-evidence-summary.md](week2-testing-evidence-summary.md): Tổng hợp bộ test `28/28` pytest (làm rõ chênh lệch `40` vs `28`), `compileall`, `cfn-lint` và minh chứng Tuần 2 (Phiên 5).
- [week2-final-report.md](week2-final-report.md): Báo cáo tổng kết, nghiệm thu và bàn giao toàn bộ kết quả Tuần 2 (Phiên 7).
- [week3-deployment-guide.md](week3-deployment-guide.md): Hướng dẫn đóng gói, triển khai CloudFormation `weathercloud-tuan3`, SNS, EventBridge và CloudWatch Alarms Tuần 3.
- [week3-integration-security-cost-report.md](week3-integration-security-cost-report.md): Báo cáo kiểm thử tích hợp E2E, rà soát bảo mật IAM `LabRole`, Log Retention 14 ngày và chi phí AWS Tuần 3 (Phiên 6).
- [week3-final-report.md](week3-final-report.md): Báo cáo tổng kết, nghiệm thu và bàn giao toàn bộ kết quả Tuần 3 (Phiên 7).

## 7. AI Usage (Khai báo sử dụng AI)

- [ai-usage.md](ai-usage.md): Khai báo minh bạch công cụ AI, model, mục đích hỗ trợ và phần sinh viên tự kiểm tra.
