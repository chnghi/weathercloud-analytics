# Tiến độ dự án

## Tuần 1

### Nghiên cứu
- [x] Phân tích yêu cầu đề tài.
- [x] Lập kế hoạch tổng thể.
- [x] Lựa chọn công nghệ.
- [x] Lựa chọn 3 nhà cung cấp API.
- [x] Thiết kế kiến trúc sơ bộ.
- [x] Thiết kế kiến trúc chi tiết.
- [x] Thiết kế cấu trúc dữ liệu.

### Môi trường lập trình
- [x] Cài đặt Python.
- [x] Cài đặt Git.
- [x] Cài đặt AWS CLI.
- [x] Tạo môi trường ảo.
- [x] Cài đặt thư viện.
- [x] Tạo cấu trúc thư mục.
- [x] Tạo .gitignore.
- [x] Tạo các file nền tảng.
- [x] Cấu hình biến môi trường.
- [x] Kiểm tra cấu trúc dự án.
- [x] Hoàn thiện README.
- [x] Tạo GitHub Repository.

### AWS Foundation
- [x] Kiểm tra Learner Lab.
- [x] Kiểm tra LabRole & LabInstanceProfile.
- [x] Kiểm tra Default VPC & Subnets.
- [x] Khởi tạo S3 (`weathercloud-analytics-hcm-20261210`).
- [x] Cấu hình bảo mật S3 & Resource Tags.

### Báo cáo Tuần 1
- [x] Thu thập ảnh minh chứng (`evidence/week-01/github-public/`).
- [x] Ghi nhật ký công việc (`docs/worklogs/week-01.md`).
- [x] Khai báo sử dụng AI (`docs/ai-usage.md`).
- [x] Hoàn thiện báo cáo tuần 1 (`docs/weekly-reports/week-01.md`).

---

## Tuần 2 — Xây dựng chức năng chính (11/12 – 18/12/2026)

### Giai đoạn 1: Rà soát và chuẩn bị repository
- [x] Kiểm tra Git status, nhánh `develop` và `backup/prepared-code`.
- [x] Cập nhật checklist Tuần 1 và phạm vi Tuần 2 (`docs/week2-scope.md`).
- [x] Khởi tạo worklog Tuần 2 (`docs/worklogs/week-02.md`).

### Giai đoạn 2: Khôi phục pipeline thu thập & chuẩn hóa dữ liệu
- [x] Khôi phục 3 API adapters (`open_meteo`, `openweather`, `visual_crossing`, `base_adapter`).
- [x] Khôi phục module cấu hình, chuẩn hóa UTC, Data Quality, Quarantine và lưu trữ S3/local.
- [x] Khôi phục script thu thập hiện tại và Historical Backfill 30 ngày.

### Giai đoạn 3: Kiểm thử dữ liệu lịch sử & Data Quality
- [x] Đối chiếu bộ dữ liệu 30 ngày (`09/11`–`08/12/2026`, 2.832 bản ghi hợp lệ: 1.440 thời tiết, 1.392 không khí, 96 quarantine).
- [x] Chạy toàn bộ `pytest` thuộc phạm vi Tuần 2 (24/24 test PASS).

### Giai đoạn 4: Chuẩn bị hạ tầng AWS Tuần 2
- [x] Khôi phục Lambda handlers Tuần 2 (`lambda_thu_thap`, `lambda_chuan_hoa`).
- [x] Rà soát và tách cấu hình CloudFormation phạm vi Tuần 2 (`infrastructure/cloudformation/weathercloud-tuan2.yaml`, đã kiểm tra `cfn-lint` sạch).
- [x] Đóng gói Lambda ZIP tương thích Linux x86_64 Python 3.11 (`1.27 MB`, 308 tệp) và chuẩn bị Glue ETL + Athena SQL.

### Giai đoạn 5–6: Kiểm tra Learner Lab & Triển khai Lambda/S3/Glue/Athena
- [x] Xác thực `learnerlab` profile và kiểm tra quyền AWS (`sts`, `LabRole`, `secretsmanager`, `lambda`, `glue`, `athena`).
- [x] Kiểm tra lại S3 Bucket `weathercloud-analytics-hcm-20261210` và khởi tạo Secrets Manager `weathercloud/api-keys`.
- [x] Triển khai và kiểm thử thực tế 2 Lambda (`weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`), tải 2.832 bản ghi lịch sử lên S3 Data Lake, tạo Glue `weathercloud_db`/`weathercloud-etl-tong-hop` và truy vấn thành công trên Athena `weathercloud-workgroup`.
