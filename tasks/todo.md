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

## Tuần 3 — Điều phối, Xử lý lỗi, Tự động hóa & Giám sát (18/12 – 25/12/2026)

### Triển khai và kiểm thử kỹ thuật Tuần 3
- [x] Rà soát nền tảng Tuần 2 (`8ece800`) và tách hạ tầng CloudFormation Tuần 3 (`infrastructure/cloudformation/weathercloud-tuan3.yaml`, `cfn-lint` sạch).
- [x] Triển khai Lambda giám sát `weathercloud-giam-sat` và Step Functions Standard Workflow `weathercloud-pipeline` (execution thành công `8,340s`).
- [x] Kiểm thử Retry, Catch, SQS DLQ (`weathercloud-dlq`), SNS Email (`weathercloud-canh-bao-topic`, nhánh lỗi `15,706s` và hồi quy `8,247s`).
- [x] Triển khai Amazon EventBridge `weathercloud-lich-thu-thap-60p` (`rate(60 minutes)`, `DISABLED` ngoài lúc test) & `weathercloud-eventbridge-dlq` (kích hoạt tự động `8,177s`).
- [x] Triển khai 8 CloudWatch Custom Metrics (`WeatherCloud/Pipeline`), Stale Data Detection (`> 90` phút) & 5 CloudWatch Alarms (`weathercloud-dlq-co-loi` kích hoạt `ALARM -> SNS Succeeded`).
- [x] Kiểm thử tích hợp E2E (`8,255s`, `4/4` bản ghi S3), rà soát IAM `LabRole`, 5 Log Groups retention 14 ngày & chi phí Cost Explorer (`0,0972 USD`).
- [x] Kiểm thử tự động toàn dự án (`63/63` pytest PASS, `compileall=0`, `cfn-lint=0`) và thu thập đủ `15` ảnh minh chứng AWS Console (`evidence/week-03/github-public/`).
- [x] Hoàn thiện hướng dẫn triển khai (`docs/week3-deployment-guide.md`), nhật ký (`docs/worklogs/week-03.md`, `11 giờ 30 phút`), khai báo AI (`docs/ai-usage.md`), báo cáo tổng kết (`docs/week3-final-report.md`) và đồng bộ `README.md`.

### Bảng phân công công việc Tuần 3

- **Người phụ trách**: Châu Hữu Nghị — MSSV `24110036` — **Trưởng nhóm**

| STT | Hạng mục công việc | Sản phẩm đầu ra | Trạng thái |
|---:|---|---|---|
| 1 | Rà soát nền tảng Tuần 2 & thiết kế kiến trúc Tuần 3 | Kế thừa `8ece800`, stack `weathercloud-tuan3.yaml` | Hoàn thành |
| 2 | Triển khai Lambda `weathercloud-giam-sat` & Step Functions `weathercloud-pipeline` | Commit `853b2ef`, execution `8,340s`, ảnh `01`–`03` | Hoàn thành |
| 3 | Kiểm thử Retry, Catch, SQS `weathercloud-dlq` & SNS `weathercloud-canh-bao-topic` | Commit `63ca0fd`, nhánh lỗi `15,706s` + email thật + hồi quy `8,247s`, ảnh `04`–`07` | Hoàn thành |
| 4 | Triển khai Amazon EventBridge `rate(60 minutes)` & `weathercloud-eventbridge-dlq` | Commit `6d1ded5`, kích hoạt tự động `8,177s`, Rule `DISABLED`, ảnh `08`–`11` | Hoàn thành |
| 5 | Thiết kế và triển khai CloudWatch Custom Metrics (8 chỉ số), Stale Data Detection & 5 CloudWatch Alarms | Commit `0e030e8`, `weathercloud-dlq-co-loi` kích hoạt `ALARM -> SNS Succeeded`, ảnh `12`–`15` | Hoàn thành |
| 6 | Kiểm thử tích hợp E2E, rà soát IAM `LabRole`, 5 Log Groups retention 14 ngày & chi phí AWS | Commit `60d846f`, E2E `8,255s`, `63/63` pytest, Cost Explorer `0,0972 USD` | Hoàn thành |
| 7 | Hoàn thiện tài liệu, hướng dẫn triển khai, nhật ký (`11 giờ 30 phút`), khai báo AI và báo cáo tổng kết Tuần 3 | Commit `31a2b50`, `week3-deployment-guide.md`, worklog, AI usage, báo cáo tổng kết & README | Hoàn thành |

---

## Tuần 4 — Hoàn thiện, Phân tích, Dự báo, Kiểm định & Hồ sơ Cuối kỳ (25/12/2026 – 01/01/2027)

- [x] Pipeline Health Dashboard (`WeatherCloud-Pipeline-Dashboard`, `12` widgets, Commit `5f00418`).
- [x] S3 Lifecycle 90 ngày (`2` Rules `Enabled`, `>128 KiB -> STANDARD_IA`, Commit `38f4d14`).
- [x] WeatherCloud Dashboard cục bộ (`2.872` hợp lệ / `96` quarantine, Commit `826fb7e`).
- [x] Kiểm thử cục bộ, bảo mật & khả năng tái triển khai (Commit `022d372`).
- [x] Đo lường SLA `3/3` chu kỳ EventBridge liên tiếp (`n=3`, tắt `DISABLED`, Commit `d068b81`).
- [x] Kiểm thử E2E AWS Glue/Athena (`e2e-week4-20261227-1825`, Commit `04ec276`).
- [x] Tối ưu chi phí, kiến trúc & `cleanup-guide.md` (`CLEANUP NOT EXECUTED`, Commit `8aedd3a`).
- [x] GitHub Actions CI & bảo mật tĩnh (Commit `fe44b4e` → `4c7a468` PASS).
- [x] Advanced Analytics & Athena Benchmark (`18/18`, `Q1 -96,79%`, `Q2 -95,29%`, parity `1.411/1.411`, Commit `43ce128`).
- [x] Advanced Forecasting (`720h`, `5` mô hình, `540/540` Leakage Audit, sửa CI LF/CRLF: `7596a32` → `33cc443` → `696b012`).
- [x] Production Architecture (`11` ADRs, `6` trụ cột Well-Architected) & 3 live reliability tests 8F-B (Commit `3a78478`, Run `52153315591` **`127/127` pytest PASS**).
- [x] Quay mới video demo V4 (`08:42.57`), sinh viên trực tiếp thu âm giọng thật & upload `WeatherCloud_Analytics_Final.mp4` lên Google Drive (`HTTP 200` ẩn danh).
- [x] Hoàn thiện hồ sơ Markdown cuối kỳ tại local (`week-04.md`, `ai-usage.md`, `video-demo.md`, `week4-submission-facts.md`, `README.md`).
- [ ] Commit 15 & push hồ sơ cuối kỳ + ảnh `64`–`65` lên GitHub *(chờ sinh viên phê duyệt)*.
- [ ] Nộp báo cáo Markdown trên HCMUTE *(chưa thực hiện)*.
- [ ] Bảo vệ phản biện (`04/01/2027`) & Hội đồng (`12/01/2027`).
- [ ] Cleanup hệ thống AWS chính *(chỉ thực hiện sau bảo vệ khi có phê duyệt riêng)*.
