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
- [x] Chạy toàn bộ `pytest` thuộc phạm vi Tuần 2 (`28/28` test PASS, `compileall` và `cfn-lint` sạch).

### Giai đoạn 4: Chuẩn bị hạ tầng AWS Tuần 2
- [x] Khôi phục Lambda handlers Tuần 2 (`lambda_thu_thap`, `lambda_chuan_hoa`).
- [x] Rà soát và tách cấu hình CloudFormation phạm vi Tuần 2 (`infrastructure/cloudformation/weathercloud-tuan2.yaml`, đã kiểm tra `cfn-lint` sạch).
- [x] Đóng gói Lambda ZIP tương thích Linux x86_64 Python 3.11 (`1.27 MB`, 308 tệp) và chuẩn bị Glue ETL + Athena SQL.

### Giai đoạn 5–6: Kiểm tra Learner Lab & Triển khai Lambda/S3/Glue/Athena
- [x] Xác thực `learnerlab` profile và kiểm tra quyền AWS (`sts`, `LabRole`, `secretsmanager`, `lambda`, `glue`, `athena`).
- [x] Kiểm tra lại S3 Bucket `weathercloud-analytics-hcm-20261210` và khởi tạo Secrets Manager `weathercloud/api-keys`.
- [x] Triển khai và kiểm thử thực tế 2 Lambda (`weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`), tải 2.832 bản ghi lịch sử lên S3 Data Lake, chạy Glue ETL (`SUCCEEDED`, `124` tệp Parquet giảm `42,5%` dung lượng) và truy vấn thành công trên Athena `weathercloud-workgroup` (giảm `95,37%`–`95,38%` dung lượng quét).
- [x] Rà soát bảo mật IAM, thiết lập CloudWatch Logs retention `14` ngày, hoàn thiện tài liệu, nhật ký (`docs/worklogs/week-02.md`), khai báo AI (`docs/ai-usage.md`) và `6` ảnh minh chứng (`evidence/week-02/github-public/`).

### Bảng phân công công việc Tuần 2

- **Người phụ trách**: Châu Hữu Nghị — MSSV `24110036` — **Trưởng nhóm**

| STT | Hạng mục công việc | Sản phẩm đầu ra | Trạng thái |
|---:|---|---|---|
| 1 | Nghiên cứu tài liệu AWS và rà soát kiến trúc | Phương án triển khai Serverless Data Pipeline | Hoàn thành |
| 2 | Tích hợp 3 nguồn API | Open-Meteo, OpenWeather, Visual Crossing | Hoàn thành |
| 3 | Chuẩn hóa dữ liệu và Data Quality | Pipeline kiểm tra, chuẩn hóa và cách ly dữ liệu lỗi | Hoàn thành |
| 4 | Historical Backfill 30 ngày | 2.832/2.880 bản ghi lịch sử, đạt 98,33% | Hoàn thành |
| 5 | Triển khai Secrets Manager | Secret `weathercloud/api-keys` | Hoàn thành |
| 6 | Triển khai AWS Lambda | 2 Lambda Functions sử dụng Python 3.11 | Hoàn thành |
| 7 | Tích hợp Amazon S3 | Dữ liệu được lưu theo cấu trúc phân vùng | Hoàn thành |
| 8 | Triển khai AWS Glue | 1 Database, 4 bảng và 1 Glue ETL Job | Hoàn thành |
| 9 | Phân tích dữ liệu bằng Athena | Workgroup, truy vấn SQL và kết quả phân tích | Hoàn thành |
| 10 | Rà soát bảo mật và chi phí | Báo cáo IAM, S3, Secrets Manager và chi phí AWS | Hoàn thành |
| 11 | Thiết lập CloudWatch Logs | 4 Log Groups có retention 14 ngày | Hoàn thành |
| 12 | Kiểm thử và nghiệm thu | 28/28 pytest, `compileall` và `cfn-lint` thành công | Hoàn thành |
| 13 | Hoàn thiện tài liệu và quản lý mã nguồn | README, hướng dẫn triển khai, báo cáo kỹ thuật và lịch sử commit | Hoàn thành |
| 14 | Thu thập và công bố minh chứng | 6 ảnh AWS Console trên GitHub | Hoàn thành |

---

## Tuần 3–4 — Điều phối, Giám sát & Dashboard *(Chưa triển khai)*

- [ ] EventBridge, Step Functions, SQS DLQ, SNS, CloudWatch Alarm và kết nối Dashboard dữ liệu AWS.
