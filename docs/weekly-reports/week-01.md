\# Báo cáo Tiến độ Tuần 1 — WeatherCloud Analytics



\* \*\*Thời gian:\*\* 04/12/2026 – 11/12/2026

\* \*\*Giai đoạn:\*\* Tuần 1 — Nghiên cứu, Thiết kế Kiến trúc \& Hạ tầng Nền tảng (AWS Foundation)

\* \*\*Repository GitHub:\*\* https://github.com/chnghi/weathercloud-analytics (nhánh `develop`)



\## 1. Công việc đã hoàn thành trong Tuần 1

1\. \*\*Nghiên cứu \& Thiết kế kiến trúc:\*\*

&#x20;  \* Chốt kiến trúc Serverless Data Pipeline trên AWS gồm 6 phân hệ (Ingestion, Data Quality, Storage \& Analytics, Orchestration, Monitoring \& Alerting, Visualization).

&#x20;  \* Lựa chọn 3 nguồn dữ liệu công khai: \*\*Open-Meteo\*\* (thời tiết), \*\*OpenWeather\*\* (chất lượng không khí/AQI) và \*\*Visual Crossing\*\* (thời tiết đối chiếu).

&#x20;  \* Thiết kế Data Schema chuẩn hóa theo múi giờ UTC, tách biệt thang đo AQI và quy hoạch phân vùng S3 (`raw/`, `processed/`, `quarantine/`, `athena-results/`).

2\. \*\*Thiết lập môi trường \& Quản lý mã nguồn:\*\*

&#x20;  \* Khởi tạo cấu trúc dự án chuẩn trên Python 3.11.9, cài đặt AWS CLI v2.

&#x20;  \* Thiết lập quy trình Git nhánh `develop`, commit và push theo từng mốc công việc riêng biệt.

3\. \*\*Triển khai Hạ tầng Nền tảng AWS (Learner Lab - `us-east-1`):\*\*

&#x20;  \* Xác minh định danh AWS STS và quyền sử dụng `LabRole` / `LabInstanceProfile` có sẵn (không tạo IAM User/Role mới).

&#x20;  \* Kiểm tra và tái sử dụng Default VPC (`vpc-0fcef5a32815d3a8f`, CIDR `172.31.0.0/16`) cùng 6 Subnets mặc định để tối ưu chi phí.

&#x20;  \* Khởi tạo S3 Bucket `weathercloud-analytics-hcm-20261210` với đầy đủ cấu hình bảo mật: Block Public Access (4/4), Default Encryption SSE-S3 (AES256), Bucket Versioning (Enabled), Object Ownership (`BucketOwnerEnforced`) và gắn đủ 4 Resource Tags (`Project`, `Owner`, `Environment`, `Week`).

4\. \*\*Chuẩn bị kỹ thuật trước cho Tuần 2–3 (Mức mã nguồn cục bộ):\*\*

&#x20;  \* Đã xây dựng sẵn bộ adapter kết nối 3 API, module kiểm tra chất lượng dữ liệu và kịch bản kiểm thử cục bộ trên nhánh lưu trữ `backup/prepared-code` (chưa triển khai lên AWS thật, sẽ tích hợp và kiểm chứng lần lượt trong Tuần 2–3).



\## 2. Minh chứng \& Khai báo AI

\* Đã thu thập đầy đủ \*\*8 ảnh minh chứng thực tế\*\* trên AWS Console tại `evidence/week-01/` (chi tiết trong `docs/evidence-checklist.md`).

\* Khai báo chi tiết việc sử dụng công cụ AI (ChatGPT và Antigravity) tại `docs/ai-usage.md`.



\## 3. Kế hoạch Tuần 2 (11/12/2026 – 18/12/2026)

\* Đưa mã nguồn thu thập dữ liệu 3 API, Data Quality và Historical Backfill 30 ngày vào nhánh `develop`.

\* Triển khai các hàm AWS Lambda, cấu hình Secrets Manager lưu API Key và kiểm thử luồng ghi dữ liệu thực tế lên S3 Bucket `weathercloud-analytics-hcm-20261210`.

\* Thiết lập AWS Glue Data Catalog và truy vấn phân tích trên Amazon Athena.

