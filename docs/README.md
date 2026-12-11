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

## 4. Worklogs (Nhật ký công việc)

- [week-01.md](worklogs/week-01.md): Nhật ký phân bổ thời gian làm việc thực tế của sinh viên trong Tuần 1.

## 5. Evidence (Minh chứng)

- [evidence-checklist.md](evidence-checklist.md): Danh sách 8 ảnh minh chứng AWS Console Tuần 1 kèm đường dẫn trực tiếp tới `evidence/week-01/github-public/`.

## 6. Testing & Deployment (Kiểm thử & Triển khai)

- *Sẽ được bổ sung tương ứng khi triển khai mã nguồn và dịch vụ AWS từ Tuần 2–4.*

## 7. AI Usage (Khai báo sử dụng AI)

- [ai-usage.md](ai-usage.md): Khai báo minh bạch công cụ AI, model, mục đích hỗ trợ và phần sinh viên tự kiểm tra.
