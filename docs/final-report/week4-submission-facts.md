# Nguồn Dữ liệu Đầy đủ Nộp Báo cáo Markdown Tuần 4 (Facts Sheet — Phiên 9D Final)

> **Hình thức nộp chính thức:** Báo cáo **Markdown** trên hệ thống quản lý đề tài HCMUTE + bộ tài liệu kỹ thuật công khai trên GitHub (`develop`). **Không nộp báo cáo Word/PDF.**
> **Lưu ý URL:** Các liên kết chỉ có hiệu lực trên GitHub **SAU KHI Commit 15 được push** được đánh dấu **`[Sau Commit 15]`**. Tuyệt đối không dùng đường dẫn local `file:///D:/...`.

## 1. Thông tin đề tài
- **Tên dự án:** WeatherCloud Analytics (`Weather/Air-quality Data Collection and Analysis System`)
- **Sinh viên thực hiện:** Châu Hữu Nghị — MSSV: `24110036` — **Trưởng nhóm**
- **GVHD:** TS. Huỳnh Xuân Phụng
- **Thời gian Tuần 4:** `25/12/2026 – 01/01/2027`
- **Repository:** https://github.com/chnghi/weathercloud-analytics (nhánh `develop`)
- **Baseline kỹ thuật đã push:** `3a78478139d409852ae77740beba0b722e2d4170` (Commit 14 Tuần 4, tổng **`51` commits**)
- **GitHub Actions CI gần nhất:** https://github.com/chnghi/weathercloud-analytics/actions/runs/52153315591 (`Success`, `54s`, Linux, artifact `weathercloud-coverage-reports`)
- **Phản biện dự kiến:** `04/01/2027` — **Hội đồng dự kiến:** `12/01/2027`

## 2. Mục tiêu Tuần 4
Hoàn thiện vận hành & giám sát (`Pipeline Health Dashboard`, `S3 Lifecycle 90 ngày`, `SLA` nhiều chu kỳ), xây dựng Dashboard thời tiết/AQI, thực nghiệm `Athena Benchmark` & `Forecasting` đa mô hình, thiết lập `GitHub Actions CI` đa nền tảng, kiểm chứng độ tin cậy AWS live (`8F-B`), hoàn thiện video demo giọng thật và hồ sơ báo cáo Markdown cuối kỳ.

## 3. Đối chiếu yêu cầu GVHD Tuần 3 & 6 công việc đã cam kết

| Yêu cầu GVHD / Hạng mục cam kết | Kết quả thực tế & Định lượng | Commit & Tài liệu | Ảnh minh chứng | Trạng thái & Hạn chế |
|---|---|---|---|---|
| **GVHD-1 / CV-1:** Pipeline Health Dashboard | CloudFormation `weathercloud-tuan4`: `WeatherCloud-Pipeline-Dashboard` (`12` widgets), `8` Custom Metrics, `5` Alarms, `5` Log Groups (`14d`) | `5f00418`, `infrastructure/cloudformation/weathercloud-tuan4.yaml` | `01`–`05` | Hoàn thành |
| **GVHD-1 / CV-2:** S3 Lifecycle 90 ngày | `2` Rules `Enabled` (`raw/`, `processed/`): `>128 KiB -> STANDARD_IA` sau 90 ngày; Versioning, Block Public Access `4/4`, SSE-S3 AES-256 | `38f4d14`, `infrastructure/s3/lifecycle-tuan4.json` | `06`–`09` | Hoàn thành; chưa đủ 90 ngày để quan sát chuyển lớp thực tế |
| **GVHD-2 / CV-3:** Kiểm thử tổng thể & đo SLA nhiều chu kỳ | `3/3` chu kỳ EventBridge liên tiếp `SUCCEEDED` (`27/12/2026`: `14:15`, `15:15`, `16:15`), `9/9` nguồn API, `12/12` bản ghi hợp lệ, `0` quarantine, Duration TB `8,303s`, E2E TB `16,814s`; tắt `DISABLED` lúc `17:06` | `022d372`, `d068b81`, `docs/week4-sla-report.md`, `docs/metrics/week4-sla-results.json` | `15`–`26` | Hoàn thành; cỡ mẫu nhỏ `n=3` |
| **CV-4:** Tối ưu chi phí toàn hệ thống | Cost Explorer theo dõi qua 4 mốc (gần nhất **`$0,59 USD`** Estimated, `2026-12-01 — 2026-12-28`, `14` services); Log `14d`, Lifecycle `90d`, Glue On-demand, `CLEANUP NOT EXECUTED` | `8aedd3a`, `docs/week4-cost-optimization-report.md`, `docs/cleanup-guide.md` | `39`–`40`, `63` | Hoàn thành; Cost Tags hạn chế trên Learner Lab |
| **CV-5:** Hồ sơ báo cáo cuối kỳ & Video Demo | Hồ sơ Markdown HCMUTE + tài liệu kỹ thuật GitHub (không nộp Word/PDF); Video **`WeatherCloud_Analytics_Final.mp4`** (`08:42.57`, `1920×1080`, `30 FPS`, giọng thật SV) | `docs/final-report/video-demo.md` `[Sau Commit 15]`, `docs/final-report/week4-submission-facts.md` `[Sau Commit 15]` | Google Drive `HTTP 200` ẩn danh | Hoàn thành tại local, chờ Commit 15 & nộp HCMUTE |
| **GVHD-3 / CV-6:** Duy trì GitHub & ảnh minh chứng | `14` commits Tuần 4 đã push (`0 0`), **`65`** ảnh Tuần 4 (`01`–`63` đã push; `64`–`65` chờ Commit 15), CI Run `52153315591` PASS | `5f00418` → `3a78478` | `01`–`65` (`94` ảnh toàn dự án) | Hoàn thành (`63/65` trên remote trước Commit 15) |

## 4. Dịch vụ AWS và kiến trúc hệ thống hoàn chỉnh
- **Đã triển khai thực tế trong AWS Academy Learner Lab (`us-east-1`, `********2909`):** `3` Lambda Python 3.11 (`weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`, `weathercloud-giam-sat`), Step Functions `weathercloud-pipeline`, EventBridge `weathercloud-lich-thu-thap-60p` (`DISABLED`), S3 `weathercloud-analytics-hcm-20261210`, Glue ETL `weathercloud-etl-tong-hop` (`Glue 4.0`), Glue DBs (`weathercloud_db`, `weathercloud_benchmark`), Athena WorkGroup `weathercloud-workgroup`, CloudWatch (`12` widgets, `8` metrics, `5` alarms, `5` log groups `14d`), `2` SQS DLQ (`weathercloud-dlq`, `weathercloud-eventbridge-dlq`), SNS Email confirmed, Secrets Manager `weathercloud/api-keys` (metadata only), IAM `LabRole`, CloudFormation (`weathercloud-tuan3`, `weathercloud-tuan4`).
- **Kiến trúc Production đề xuất (tách biệt Learner Lab):** Sơ đồ `docs/architecture/weathercloud-production-architecture.png`, **`11` ADRs** (`docs/architecture/decisions/README.md`) & đánh giá **`6` trụ cột AWS Well-Architected** (`docs/architecture/well-architected-review.md`).

## 5. Pipeline Health Dashboard & S3 Lifecycle
- `WeatherCloud-Pipeline-Dashboard`: **`12` widgets** (`weathercloud-tuan4.yaml`).
- `8` Custom Metrics (`WeatherCloud/Pipeline`), `5` CloudWatch Alarms, `5` Log Groups retention `14` ngày.
- `2` S3 Lifecycle Rules `Enabled` (`weathercloud-raw-transition-90d`, `weathercloud-processed-transition-90d`: chuyển `STANDARD_IA` sau `90` ngày cho object `>128 KiB`).
- S3 Versioning `Enabled`, Block Public Access `4/4`, SSE-S3 `AES256`. *(Chưa có object đủ 90 ngày tuổi để quan sát chuyển lớp thực tế.)*

## 6. Đo lường SLA nhiều chu kỳ (`docs/metrics/week4-sla-results.json`)
- Ngày đo: **`27/12/2026`** — `3` chu kỳ EventBridge liên tiếp tại **`14:15`, `15:15`, `16:15 UTC+7`**.
- `3/3` execution `SUCCEEDED` (`100%`), `9/9` lượt thu thập nguồn thành công, `12/12` bản ghi hợp lệ, `0` quarantine, `0` trùng lặp.
- Duration trung bình: **`8,303 giây`**; E2E Latency trung bình: **`16,814 giây`**; EventBridge tắt **`DISABLED`** lúc `17:06 UTC+7`.
- *Giới hạn:* Cỡ mẫu thực nghiệm `n=3`, không suy diễn thành cam kết uptime Production dài hạn.

## 7. WeatherCloud Dashboard (Local Snapshot)
- **`2.872`** bản ghi hợp lệ (`1.461` thời tiết + `1.411` không khí), **`96`** quarantine.
- Bộ lọc thời gian/nguồn, biểu đồ Chart.js tương tác, bảng chất lượng dữ liệu, hiển thị tách biệt 2 thang AQI (Open-Meteo European AQI và OpenWeather thang `1–5`).
- *Giới hạn:* Chạy trên snapshot cục bộ `dashboard/data/latest.json` (SHA-256 `440dfef1ed30e486543ba56b9e2d5ba020e734e128d103dcb48b1e4e2aef689e`), không phải dữ liệu thời gian thực.

## 8. Kiểm thử tổng thể, bảo mật và độ tin cậy (8F-B)
- **GitHub Actions CI (Linux):** [Run `52153315591`](https://github.com/chnghi/weathercloud-analytics/actions/runs/52153315591) — **`54s`**, **`127/127` pytest PASS** (`0` failed, `0` skipped), Combined Coverage `src/` **`95,44%`**, `scripts/` **`87,87%`**, artifact `weathercloud-coverage-reports`. *(CI only — không tự động deploy AWS.)*
- **Công cụ kiểm tra:** `compileall`, `cfn-lint`, `node --check`, `pip check`, `pip-audit` (`0` lỗ hổng), JSON validation, secret scan, dual checkout `core.autocrlf=false/true`.
- **3 bài kiểm thử live AWS cô lập (8F-B, đã cleanup `100%` tài nguyên test):**
  1. **EventBridge Delivery DLQ:** Target không tồn tại → DLQ nhận `1` message, `ERROR_CODE=NO_RESOURCE`.
  2. **Live Idempotency Verification:** Replay không tăng số bản ghi nghiệp vụ, giữ nguyên SHA-256 đầu ra; S3 Versioning vẫn sinh thêm version khi ghi đè *(không tuyên bố exactly-once delivery)*.
  3. **S3 Versioning Recovery:** Tạo V1/V2/Delete Marker → phục hồi V1 bằng `CopyObject` mất **`613,46 ms`**, SHA-256 khớp `100%` *(không suy diễn RTO/RPO Production)*.

## 9. Advanced Analytics & Athena Benchmark
- **`18/18`** lượt benchmark thành công (JSON Hive vs JSON Projection vs Parquet Projection).
- **Data Parity:** **`1.411/1.411`** bản ghi đồng nhất (`0` missing/extra IDs).
- **Parquet Partition Projection giảm bytes scanned:** **Q1 `-96,79%`**, **Q2 `-95,29%`** *(không đánh đồng với tỷ lệ giảm hóa đơn thực tế vì truy vấn nhỏ chịu mức tối thiểu)*.
- Phân tích tương quan trên **`730` cặp dữ liệu** (`pm2_5_vs_pm10 r=0,9962` — không suy diễn nhân quả).

## 10. Advanced Forecasting (Offline Experiment)
- Chuỗi **`720` giờ liên tục**, **`5` mô hình** (`Persistence`, `Seasonal Naive 24h`, `Moving Average`, `Simple Exponential Smoothing`, `Ridge Autoregressive`), Rolling-Origin Backtest & Validation-based Model Selection.
- **`540/540` Leakage Audit PASS** (`max_abs_diff = 0.0`), **`13/13` SHA-256 checksum** hợp lệ (`docs/forecasting/results/SHA256SUMS.txt`).
- Kết quả Skill vs Persistence (giữ nguyên trung thực, không chọn lại từ test): **`PM2.5 +25,72%`**, **`PM10 +24,19%`**, **`AQI −19,23%`**.

## 11. Chi phí AWS (Estimated — KHÔNG cộng dồn) & Cleanup
| Giai đoạn | Chi phí Estimated | Phạm vi |
|---|---:|---|
| Tuần 3 | `$0,0972 USD` | Toàn tài khoản Learner Lab |
| Phiên 8F-B | `$0,350774 USD` | `GetCostAndUsage` `2026-12-01`→`2026-12-28` exclusive (`ảnh 63`) |
| Video V1/V2 | `~$0,54 USD` | Console Home estimate |
| Video V4 *(mới nhất)* | **`$0,59 USD`** | Cost Explorer live `01/12/2026–28/12/2026`, `14` services (`V4-11a.png`) |

- Trạng thái: **`CLEANUP NOT EXECUTED — WAITING FOR STUDENT APPROVAL AFTER PROJECT DEFENSE`**. EventBridge đang **`DISABLED`**.

## 12. Lịch sử 14 commits Tuần 4 đã push (`develop`)
| # | Full SHA | Thời gian (`UTC+7`) | Message | URL |
|---:|---|---|---|---|
| 1 | `5f00418939e968acf6c9eeae356822e92a6876d8` | `2026-12-27 13:22:11` | `feat(week4): trien khai Pipeline Health Dashboard` | https://github.com/chnghi/weathercloud-analytics/commit/5f00418939e968acf6c9eeae356822e92a6876d8 |
| 2 | `38f4d14e1cfbe765d646c7fe994d0b98d5edb3b3` | `2026-12-27 13:54:50` | `feat(week4): cau hinh S3 Lifecycle 90 ngay` | https://github.com/chnghi/weathercloud-analytics/commit/38f4d14e1cfbe765d646c7fe994d0b98d5edb3b3 |
| 3 | `826fb7e1e476f6c6950709fcf020c3d587f1b699` | `2026-12-27 14:39:11` | `feat(week4): trien khai Dashboard thoi tiet va chat luong khong khi` | https://github.com/chnghi/weathercloud-analytics/commit/826fb7e1e476f6c6950709fcf020c3d587f1b699 |
| 4 | `022d372ec7fd374681420622661e1a3870bc295c` | `2026-12-27 17:00:02` | `test(week4): kiem thu cuc bo bao mat va kha nang tai trien khai` | https://github.com/chnghi/weathercloud-analytics/commit/022d372ec7fd374681420622661e1a3870bc295c |
| 5 | `d068b81dd401d20c8ae3af65513498fae9bfbca8` | `2026-12-27 18:19:19` | `test(week4): do luong SLA va kiem thu van hanh tu dong` | https://github.com/chnghi/weathercloud-analytics/commit/d068b81dd401d20c8ae3af65513498fae9bfbca8 |
| 6 | `04ec276b5df678d6216c61b0096d0358fad3ee90` | `2026-12-27 19:48:02` | `test(week4): kiem thu tich hop end-to-end AWS Glue Athena` | https://github.com/chnghi/weathercloud-analytics/commit/04ec276b5df678d6216c61b0096d0358fad3ee90 |
| 7 | `8aedd3ab1dfa1b3490ed370170242020d880396f` | `2026-12-27 20:22:10` | `docs(week4): toi uu chi phi AWS va hoan thien kien truc` | https://github.com/chnghi/weathercloud-analytics/commit/8aedd3ab1dfa1b3490ed370170242020d880396f |
| 8 | `fe44b4e0f1d5b24d1a11b0abd7bb3389ba92d756` | `2026-12-27 22:12:14` | `feat(week4): hoan thien CI bao mat va kiem dinh chat luong cuoi ky` | https://github.com/chnghi/weathercloud-analytics/commit/fe44b4e0f1d5b24d1a11b0abd7bb3389ba92d756 |
| 9 | `4c7a4680cd12bc50fd9d64ca34d2e332d1157f4b` | `2026-12-27 22:20:20` | `fix(ci): chuan hoa cach chay pytest tren GitHub Actions` | https://github.com/chnghi/weathercloud-analytics/commit/4c7a4680cd12bc50fd9d64ca34d2e332d1157f4b |
| 10 | `43ce12893994bcb15eae1df8f41ab7ab74f8b290` | `2026-12-27 23:20:53` | `feat(week4): phan tich du lieu chuyen sau va benchmark Athena` | https://github.com/chnghi/weathercloud-analytics/commit/43ce12893994bcb15eae1df8f41ab7ab74f8b290 |
| 11 | `7596a32ec06b40e2b108b8ab1422d74ac89873b8` | `2026-12-28 00:10:59` | `feat(week4): du bao chat luong khong khi va danh gia da mo hinh` | https://github.com/chnghi/weathercloud-analytics/commit/7596a32ec06b40e2b108b8ab1422d74ac89873b8 |
| 12 | `33cc443312345416e9bc5c5b0794bbc7efa13e31` | `2026-12-28 00:24:52` | `fix(ci): loai bo phu thuoc snapshot cuc bo trong kiem thu du bao` | https://github.com/chnghi/weathercloud-analytics/commit/33cc443312345416e9bc5c5b0794bbc7efa13e31 |
| 13 | `696b012c475ce5bf03f0fa1ea5fe9e969e7be98c` | `2026-12-28 00:46:33` | `fix(ci): chuan hoa newline va checksum artifact da nen tang` | https://github.com/chnghi/weathercloud-analytics/commit/696b012c475ce5bf03f0fa1ea5fe9e969e7be98c |
| 14 | `3a78478139d409852ae77740beba0b722e2d4170` | `2026-12-28 01:33:27` | `feat(week4): kiem chung do tin cay AWS va hoan thien kien truc cuoi ky` | https://github.com/chnghi/weathercloud-analytics/commit/3a78478139d409852ae77740beba0b722e2d4170 |

## 13. Nhật ký công việc thực tế (`docs/worklogs/week-04.md` `[Sau Commit 15]`)
- **3 khung SV xác nhận riêng:** `4h 30m` (`27/12 08:00–12:30`) + `3h 00m` (`28/12 17:00–20:00`) + `2h 00m` (`31/12–01/01`) = **`9h 30m`** trước khi phân bổ nghỉ.
- **Tổng khung triển khai & nghiệm thu (`12:30` ngày `27/12` → `01:38` ngày `28/12`, không cộng trùng SLA/6A):** `13h 08m`.
- **Tổng khung hoạt động:** `22h 38m` | Trừ nghỉ ước tính (`60–90m`, thận trọng): `−1h 30m` | **Tạm tính sau nghỉ: `21h 08m`**.

## 14. Khai báo AI (`docs/ai-usage.md` `[Sau Commit 15]`)
Chỉ 2 công cụ đã xác nhận: **ChatGPT (`GPT-6.2 Thinking`)** và **Antigravity (`Gemini Hydrogen Medium`)**. Chi tiết đầy đủ + 3 trường tóm tắt HCMUTE (`PROMPT` / `AI TẠO RA` / `SV ĐÃ SỬA`) lưu tại `docs/ai-usage.md`.

## 15. Video Demo cuối kỳ (`docs/final-report/video-demo.md` `[Sau Commit 15]`)
- **`WeatherCloud_Analytics_Final.mp4`** — `08:42.57`, `1920×1080`, `30 FPS`, giọng thật của sinh viên.
- Google Drive: https://drive.google.com/file/d/1kSkesk4Q94A-U1kCz4SeqkVi_Ah5bT7h/view?usp=drive_link (`HTTP 200` ẩn danh).

## 16. Đánh giá nghiệm thu kết quả Tuần 4
Rubric tham chiếu `100` điểm (`Student_Project_Guide_and_Rubric.docx` không có trong workspace): trước Phiên 9 đạt **`91,5/100`** (`80,0/80` kỹ thuật tham chiếu); sau Phiên 9 đã hoàn thiện đủ báo cáo Markdown/tài liệu kỹ thuật, Video Demo (`08:42.57`), Worklog Tuần 4 và AI Declaration. Không tự khẳng định điểm chính thức của giảng viên.

## 17. Hạn chế và kế hoạch chuẩn bị bảo vệ (`04/01/2027` & `12/01/2027`)
1. `LabRole` chưa tách Least Privilege thực tế.
2. SLA mới có cỡ mẫu `n=3`.
3. S3 Lifecycle chưa đủ `90` ngày tuổi dữ liệu.
4. Dữ liệu lịch sử Open-Meteo mang tính model/reanalysis.
5. Dashboard thời tiết dùng snapshot cục bộ.
6. Forecasting chạy offline.
7. AQI Skill âm (`−19,23%`).
8. Cost Explorer là `Estimated` toàn tài khoản.
9. GitHub Actions chỉ thực hiện CI, chưa tự động deploy AWS.
10. Chưa cleanup hệ thống chính trước bảo vệ (`CLEANUP NOT EXECUTED`).

## 18. Danh sách đầy đủ 65 ảnh minh chứng Tuần 4 (`evidence/week-04/github-public/`)
*Ảnh `01`–`63` đã push trên nhánh `develop`; ảnh `64`–`65` sẽ có trên remote **`[Sau Commit 15]`**.*

| # | Tệp ảnh (`evidence/week-04/github-public/...`) | Nội dung minh chứng | Trạng thái remote |
|---:|---|---|---|
| 01 | `01-pipeline-health-dashboard.png` | Tổng quan CloudWatch `WeatherCloud-Pipeline-Dashboard` | Đã push |
| 02 | `02-dashboard-pipeline-metrics.png` | Các widget chỉ số thực thi pipeline trên Dashboard | Đã push |
| 03 | `03-dashboard-data-quality-dlq-alarms.png` | Widget chất lượng dữ liệu, DLQ và trạng thái Alarms | Đã push |
| 04 | `04-cloudformation-week4-dashboard.png` | Stack CloudFormation `weathercloud-tuan4` | Đã push |
| 05 | `05-dashboard-validation-execution.png` | Execution kiểm chứng Pipeline Health Dashboard | Đã push |
| 06 | `06-s3-lifecycle-rules.png` | Danh sách 2 S3 Lifecycle Rules đang `Enabled` | Đã push |
| 07 | `07-s3-lifecycle-raw-90days.png` | Chi tiết Lifecycle Rule 90 ngày cho `raw/` | Đã push |
| 08 | `08-s3-lifecycle-processed-90days.png` | Chi tiết Lifecycle Rule 90 ngày cho `processed/` | Đã push |
| 09 | `09-s3-bucket-security-versioning.png` | Cấu hình bảo mật và S3 Versioning trên bucket chính | Đã push |
| 10 | `10-weather-aqi-dashboard-overview.png` | Tổng quan WeatherCloud Dashboard (thời tiết & AQI) | Đã push |
| 11 | `11-weather-dashboard-trends.png` | Biểu đồ xu hướng thời tiết trên Dashboard | Đã push |
| 12 | `12-air-quality-dashboard-trends.png` | Biểu đồ xu hướng chất lượng không khí trên Dashboard | Đã push |
| 13 | `13-dashboard-data-filter.png` | Bộ lọc thời gian/nguồn trên Dashboard | Đã push |
| 14 | `14-dashboard-aws-data-source.png` | Hiển thị thông tin nguồn dữ liệu AWS/snapshot cục bộ | Đã push |
| 15 | `15-security-s3-block-public-access.png` | Cấu hình S3 Block Public Access `4/4` | Đã push |
| 16 | `16-security-secrets-manager-metadata.png` | Metadata Secrets Manager `weathercloud/api-keys` | Đã push |
| 17 | `17-security-cloudwatch-log-retention.png` | CloudWatch Log Groups với retention `14` ngày | Đã push |
| 18 | `18-security-iam-execution-role.png` | Thông tin IAM Execution Role (`LabRole`) | Đã push |
| 19 | `19-reproducibility-clean-clone-dashboard.png` | Kiểm chứng Dashboard từ bản clone sạch | Đã push |
| 20 | `20-sla-eventbridge-enabled-schedule.png` | EventBridge schedule được bật khi bắt đầu đo SLA | Đã push |
| 21 | `21-sla-three-consecutive-executions.png` | 3 chu kỳ Step Functions tự động liên tiếp `SUCCEEDED` | Đã push |
| 22 | `22-sla-cycle3-execution-success.png` | Chi tiết chu kỳ SLA thứ 3 thành công | Đã push |
| 23 | `23-sla-eventbridge-execution-input.png` | Input sự kiện `aws.events` từ EventBridge | Đã push |
| 24 | `24-sla-cloudwatch-pipeline-metrics.png` | CloudWatch Metrics ghi nhận 3 chu kỳ SLA | Đã push |
| 25 | `25-sla-eventbridge-disabled.png` | EventBridge chuyển lại `DISABLED` sau đo SLA | Đã push |
| 26 | `26-sla-s3-processed-data.png` | Dữ liệu `processed/` phát sinh sau 3 chu kỳ SLA | Đã push |
| 27 | `27-e2e-step-functions-success.png` | Step Functions E2E `e2e-week4-20261227-1825` thành công | Đã push |
| 28 | `28-e2e-execution-output.png` | Output JSON của execution E2E Phiên 6B | Đã push |
| 29 | `29-e2e-s3-processed-data.png` | Dữ liệu `processed/` sau kiểm thử E2E | Đã push |
| 30 | `30-glue-etl-job-success.png` | Glue ETL Job `weathercloud-etl-tong-hop` thành công | Đã push |
| 31 | `31-glue-curated-parquet.png` | Dữ liệu Parquet `curated/` sau Glue ETL | Đã push |
| 32 | `32-athena-record-counts.png` | Truy vấn Athena đối chiếu số lượng bản ghi | Đã push |
| 33 | `33-athena-weather-analysis.png` | Truy vấn Athena phân tích thời tiết | Đã push |
| 34 | `34-athena-air-quality-analysis.png` | Truy vấn Athena phân tích chất lượng không khí | Đã push |
| 35 | `35-athena-data-consistency.png` | Đối chiếu tính nhất quán `processed/` vs `curated/` | Đã push |
| 36 | `36-e2e-cloudwatch-metrics.png` | CloudWatch Metrics sau kiểm thử E2E | Đã push |
| 37 | `37-e2e-dashboard-updated.png` | Dashboard cập nhật snapshot sau Phiên 6B | Đã push |
| 38 | `38-e2e-resource-final-status.png` | Trạng thái tài nguyên AWS sau Phiên 6B | Đã push |
| 39 | `39-cost-explorer-total-cost.png` | Tổng chi phí AWS Cost Explorer (Phiên 7) | Đã push |
| 40 | `40-cost-explorer-service-breakdown.png` | Phân bổ chi phí theo dịch vụ AWS (Phiên 7) | Đã push |
| 41 | `41-ci-initial-failure.png` | GitHub Actions CI lần đầu thất bại (Commit 08) | Đã push |
| 42 | `42-ci-success.png` | GitHub Actions CI thành công sau khắc phục (Commit 09) | Đã push |
| 43 | `43-ci-actions-history.png` | Lịch sử chạy GitHub Actions sau Commit 09 | Đã push |
| 44 | `44-athena-benchmark-query-history.png` | Lịch sử 18 lượt truy vấn Athena Benchmark | Đã push |
| 45 | `45-athena-benchmark-workgroup.png` | Cấu hình WorkGroup cho Athena Benchmark | Đã push |
| 46 | `46-athena-benchmark-tables.png` | Các bảng JSON/Parquet trong `weathercloud_benchmark` | Đã push |
| 47 | `47-ci-commit10-success.png` | GitHub Actions CI thành công ở Commit 10 | Đã push |
| 48 | `48-dashboard-advanced-analytics.png` | Mục Advanced Analytics & Athena Benchmark trên Dashboard | Đã push |
| 49 | `49-dashboard-forecasting-overview.png` | Tổng quan mục Forecasting trên Dashboard | Đã push |
| 50 | `50-forecast-model-comparison.png` | Biểu đồ so sánh 5 mô hình dự báo | Đã push |
| 51 | `51-forecast-horizon-performance.png` | Biểu đồ hiệu năng theo horizon `1h–24h` | Đã push |
| 52 | `52-forecast-24h-prediction-interval.png` | Dự báo 24h kèm khoảng tin cậy 90% | Đã push |
| 53 | `53-forecast-backtest-actual-vs-predicted.png` | So sánh thực tế vs dự báo trên tập Backtest | Đã push |
| 54 | `54-dashboard-forecasting-mobile.png` | Hiển thị Responsive mục Forecasting trên Mobile | Đã push |
| 55 | `55-ci-commit11-failure.png` | Lỗi CI Commit 11 (phụ thuộc `latest.json`) | Đã push |
| 56 | `56-ci-commit12-failure.png` | Lỗi CI Commit 12 (checksum CRLF/LF) | Đã push |
| 57 | `57-ci-commit13-success.png` | CI Commit 13 thành công trên Linux sau chuẩn hóa LF | Đã push |
| 58 | `58-ci-forecasting-failure-recovery.png` | Chuỗi khắc phục lỗi CI Forecasting (`11→12→13`) | Đã push |
| 59 | `59-eventbridge-delivery-test-rule.png` | EventBridge test rule cô lập Phiên 8F-B | Đã push |
| 60 | `60-eventbridge-delivery-dlq-message.png` | Message thực tế trong Delivery DLQ (`NO_RESOURCE`) | Đã push |
| 61 | `61-idempotency-replay-verification.png` | Kết quả kiểm chứng Idempotency Replay live 8F-B | Đã push |
| 62 | `62-s3-versioning-recovery-versions.png` | Các phiên bản S3 & phục hồi V1 (`613,46 ms`) | Đã push |
| 63 | `63-cost-explorer-final-total.png` | Mốc chi phí Cost Explorer tại Phiên 8F-B (`$0,350774`) | Đã push |
| 64 | `64-ci-commit14-final-technical-success.png` | Chi tiết GitHub Actions Run `52153315591` (Commit 14) | `[Sau Commit 15]` |
| 65 | `65-github-actions-final-history.png` | Lịch sử GitHub Actions cuối kỳ sau Commit 14 | `[Sau Commit 15]` |
