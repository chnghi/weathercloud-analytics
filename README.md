# WeatherCloud Analytics

> Hệ thống thu thập, kiểm tra chất lượng và phân tích dữ liệu thời tiết – chất lượng không khí tại TP. Hồ Chí Minh trên nền tảng AWS Serverless (Đồ án cuối kỳ môn Điện toán đám mây).

- **Repository**: https://github.com/chnghi/weathercloud-analytics
- **Nhánh phát triển chính thức**: `develop`
- **Môi trường AWS**: AWS Academy Learner Lab (`us-east-1`, sử dụng `LabRole`)
- **Mục lục tài liệu**: [docs/README.md](docs/README.md)

---

## 1. Giới thiệu dự án

**WeatherCloud Analytics** là nền tảng dữ liệu đám mây được thiết kế theo kiến trúc Serverless trên AWS nhằm tự động hóa việc thu thập, chuẩn hóa, kiểm tra chất lượng, lưu trữ phân vùng và trực quan hóa dữ liệu thời tiết cùng chất lượng không khí cho khu vực **TP. Hồ Chí Minh**.

## 2. Bối cảnh và vấn đề thực tiễn

Dữ liệu thời tiết và chất lượng không khí từ các nhà cung cấp API khác nhau thường có:
- Sự khác biệt về **múi giờ** (UTC vs giờ địa phương), **đơn vị đo** và **thang đo AQI** (OpenWeather dùng thang `1–5`, Open-Meteo dùng `European AQI`/`US AQI`).
- Nguy cơ thiếu dữ liệu (`null`), dữ liệu ngoài ngưỡng vật lý hoặc trùng lặp khi thu thập định kỳ.
- Nhu cầu lưu trữ chi phí thấp trên AWS Learner Lab nhưng vẫn đảm bảo truy vấn phân tích nhanh và giám sát lỗi tự động.

## 3. Mục tiêu hệ thống

- Thu thập dữ liệu định kỳ (dự kiến 60 phút/lần) từ 3 nguồn API độc lập và hỗ trợ dữ liệu lịch sử 30 ngày.
- Chuẩn hóa toàn bộ mốc thời gian về **UTC** (hiển thị theo `Asia/Ho_Chi_Minh`), giữ nguyên `null` (không thay bằng `0`) và tách biệt schema thời tiết với chất lượng không khí.
- Kiểm tra chất lượng dữ liệu (Data Quality) và cách ly bản ghi lỗi vào `quarantine/`.
- Lưu trữ an toàn trên Amazon S3 (Block Public Access, SSE-S3, Versioning).
- Phân tích bằng AWS Glue & Amazon Athena, điều phối bằng Step Functions & EventBridge, cảnh báo qua SNS/SQS DLQ và hiển thị trên Dashboard (triển khai dần theo lộ trình Tuần 2–4).

## 4. Phạm vi dự án

- **Khu vực thu thập**: TP. Hồ Chí Minh (`10.8231, 106.6297`).
- **Phạm vi hoàn thành (Tuần 1–4):**
  - **Tuần 1**: Thiết kế kiến trúc, kiểm tra nền tảng AWS Learner Lab (`LabRole`, Default VPC), khởi tạo **Amazon S3 Bucket** kèm bảo mật/tags và `8` ảnh minh chứng.
  - **Tuần 2**: Pipeline thu thập 3 API (`Open-Meteo`, `OpenWeather`, `Visual Crossing`), chuẩn hóa UTC, Data Quality & Quarantine, Historical Backfill 30 ngày (`2.832/2.880 = 98,33%`), **Secrets Manager**, **2 AWS Lambda**, **AWS Glue ETL** (`curated/` Snappy Parquet) và **Amazon Athena**.
  - **Tuần 3**: **Step Functions** (`weathercloud-pipeline`), **EventBridge** (`rate(60 minutes)`), Retry/Catch, **SQS DLQ**, **SNS Email**, **8 Custom Metrics**, **5 CloudWatch Alarms** (`63/63` pytest, `15` ảnh).
  - **Tuần 4**: **Pipeline Health Dashboard** (`12` widgets), **S3 Lifecycle 90 ngày** (`2` Rules `Enabled`), **SLA `3/3` chu kỳ liên tiếp** (`n=3`), **WeatherCloud Dashboard** (local snapshot `2.872` hợp lệ / `96` quarantine), **Athena Benchmark** (`18/18`, `Q1 -96,79%`, `Q2 -95,29%`, parity `1.411/1.411`), **Forecasting** (`720h`, `5` mô hình, `540/540` Leakage Audit), **3 live reliability tests** (`8F-B`, `S3 Recovery 613,46 ms`), kiến trúc Production đề xuất (`11` ADRs, `6` trụ cột Well-Architected), **GitHub Actions CI** ([Run `52153315591`](https://github.com/chnghi/weathercloud-analytics/actions/runs/52153315591): `127/127` pytest, `src/` `95,44%`, `scripts/` `87,87%`), **65** ảnh minh chứng (`01`–`63` đã push; `64`–`65` chờ Commit 15) và **Video Demo** [`WeatherCloud_Analytics_Final.mp4`](https://drive.google.com/file/d/1kSkesk4Q94A-U1kCz4SeqkVi_Ah5bT7h/view?usp=drive_link) (`08:42.57`, giọng thật sinh viên).
- **Trạng thái chi phí & dọn dẹp:** Chi phí Estimated mới nhất qua Cost Explorer (`2026-12-01 — 2026-12-28`, `14` services, toàn tài khoản Learner Lab): **`$0,59 USD`**. Hệ thống chính giữ nguyên phục vụ bảo vệ; EventBridge **`DISABLED`**; **`CLEANUP NOT EXECUTED — WAITING FOR STUDENT APPROVAL AFTER PROJECT DEFENSE`**.

## 5. Nguồn dữ liệu

| Nguồn | Dữ liệu thu thập | Ghi chú kỹ thuật |
|---|---|---|
| **Open-Meteo** | Thời tiết (`temperature_2m`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m`) & Không khí (`european_aqi`, `us_aqi`, PM2.5, PM10, CO, NO2, SO2, O3) | Hỗ trợ `timezone=UTC`, miễn phí cho mục đích phi thương mại |
| **OpenWeather** | Air Pollution API (`aqi` thang `1–5`, PM2.5, PM10, CO, NO2, SO2, O3) | Dữ liệu lịch sử theo Unix UTC timestamp |
| **Visual Crossing** | Timeline Weather API (`temp`, `humidity`, `precip`, `windspeed`) | Hạn mức miễn phí 1.000 bản ghi/ngày (`unitGroup=metric`) |

## 6. Kiến trúc tổng thể

Hệ thống áp dụng mô hình **Serverless Data Pipeline** với Data Lake trên Amazon S3 gồm các vùng: `raw/` (JSON gốc), `processed/` (JSONL sạch phân vùng Hive-style `nguon/nam/thang/ngay`), `quarantine/` (bản ghi lỗi kèm mã lý do), `curated/` (Snappy Parquet từ Glue ETL) và `athena-results/`. Chi tiết xem [docs/architecture/architecture.md](docs/architecture/architecture.md), [docs/architecture/data-schema.md](docs/architecture/data-schema.md) và hướng dẫn thực hành tại [docs/week2-deployment-guide.md](docs/week2-deployment-guide.md).

## 7. Sơ đồ Mermaid

```mermaid
flowchart TB
    OM["Open-Meteo API"] --> L1["Lambda: weathercloud-thu-thap"]
    OW["OpenWeather API"] --> L1
    VC["Visual Crossing API"] --> L1
    SM["Secrets Manager (API Keys)"] -.-> L1
    L1 -->|JSON gốc| S3R["S3: raw/"]
    S3R --> L2["Lambda: weathercloud-kiem-tra-chuan-hoa"]
    L2 -->|Hợp lệ JSONL| S3P["S3: processed/"]
    L2 -->|Lỗi DQ| S3Q["S3: quarantine/"]
    S3P --> GLUE["Glue ETL: weathercloud-etl-tong-hop"]
    GLUE -->|Snappy Parquet| S3C["S3: curated/"]
    S3C --> ATH["Amazon Athena (weathercloud-workgroup)"]
    EB["EventBridge & Step Functions (Tuần 3–4 - EventBridge DISABLED)"] -.-> L1
```

## 8. Vai trò các dịch vụ AWS

| Dịch vụ AWS | Vai trò thiết kế | Trạng thái hiện tại |
|---|---|---|
| **Amazon S3** | Lưu trữ Data Lake (`raw/`, `processed/`, `quarantine/`, `curated/`, `athena-results/`) | **Đã triển khai Tuần 1–2** (`weathercloud-analytics-hcm-20261210`) |
| **IAM (`LabRole`) & VPC** | Quyền thực thi mặc định và mạng Default VPC (`us-east-1`) | **Đã xác minh Tuần 1** *(chưa khẳng định Least Privilege)* |
| **AWS Lambda & Secrets Manager** | Thu thập API, chuẩn hóa/DQ (`python3.11`, `256 MB`) & lưu API Key | **Đã triển khai & kiểm thử Tuần 2** |
| **AWS Glue & Amazon Athena** | Data Catalog (`weathercloud_db`), ETL Parquet (`curated/`) & truy vấn SQL | **Đã triển khai & kiểm thử Tuần 2** |
| **CloudWatch Logs** | Lưu log thực thi Lambda & Glue (`5` Log Groups, `retention = 14 ngày`) | **Đã cấu hình Tuần 2–4** |
| **EventBridge, Step Functions, SQS, SNS, CloudWatch** | Điều phối lịch 60 phút, retry/2 DLQ, cảnh báo AQI, 8 Metrics, 5 Alarms, Dashboard 12 widgets | **Đã triển khai Tuần 3–4** *(EventBridge đang `DISABLED`)* |

Chi tiết danh sách tài nguyên xem [docs/architecture/aws-resources.md](docs/architecture/aws-resources.md).

## 9. Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `src/` | Mã nguồn Python (`ingestion/`, `transformation/`, `validation/`, `storage/`, `lambda_handlers/`) |
| `infrastructure/` | Cấu hình hạ tầng AWS (`cloudformation/weathercloud-tuan2.yaml`) |
| `sql/` | DDL tạo bảng JSON/Parquet và truy vấn phân tích Athena |
| `dashboard/` | WeatherCloud Dashboard (local snapshot: `2.872` hợp lệ / `96` quarantine, Analytics & Forecasting) |
| `scripts/` | Script thu thập, đóng gói Lambda ZIP và Glue ETL (`glue/glue_etl_tong_hop.py`) |
| `tests/` | Bộ kiểm thử tự động (**`127/127` pytest PASS**, `src/` `95,44%`, `scripts/` `87,87%`) |
| `docs/` | Tài liệu thiết kế, báo cáo tuần, nhật ký và minh chứng |
| `evidence/` | Ảnh minh chứng thực tế từ AWS Console |
| `tasks/` | Kế hoạch (`plan.md`) và danh sách công việc (`todo.md`) |

## 10. Môi trường và công nghệ

- **Ngôn ngữ**: Python 3.11.9, Node.js v24 (tương thích CI Node.js 22)
- **Công cụ**: Git, AWS CLI v2 (`profile: learnerlab`, `region: us-east-1`), Virtual Environment (`.venv`), GitHub Actions CI ([Run `52153315591`](https://github.com/chnghi/weathercloud-analytics/actions/runs/52153315591) — **SUCCESS**, `54s`, Linux)
- **Thư viện chính**: `requests`, `jsonschema`, `python-dotenv`, `boto3`, `PyYAML`, `pytest` (công cụ kiểm tra thêm trong `requirements-dev.txt`: `pytest-cov`, `cfn-lint`, `pip-audit`)
- **Giao diện**: HTML5, CSS3, JavaScript, Chart.js

## 11. Hướng dẫn cài đặt (Môi trường sạch)

```powershell
git clone -b develop https://github.com/chnghi/weathercloud-analytics.git
cd weathercloud-analytics
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Tùy chọn cài công cụ coverage, lint & security audit:
pip install -r requirements-dev.txt
```

## 12. Hướng dẫn cấu hình môi trường

1. Sao chép `.env.example` thành `.env` và bổ sung `OPENWEATHER_API_KEY`, `VISUAL_CROSSING_API_KEY` (không commit `.env`).
2. Cấu hình AWS CLI với profile `learnerlab` và region `us-east-1` khi sử dụng AWS Academy Learner Lab.

## 13. Hướng dẫn chạy kiểm thử, Coverage, Lint, Audit & Đóng gói Lambda

```powershell
# 1. Kiểm tra phiên bản & tương thích dependencies
.venv\Scripts\python.exe --version
.venv\Scripts\python.exe -m pip check

# 2. Chạy toàn bộ pytest (bao gồm Node VM test cho dashboard/js/app.js)
.venv\Scripts\python.exe -m pytest -v

# 3. Đo Line & Branch Coverage cho src/ và scripts/
.venv\Scripts\python.exe -m pytest -q --cov=src --cov-branch --cov-report=term-missing
.venv\Scripts\python.exe -m pytest -q --cov=scripts --cov-branch --cov-report=term-missing

# 4. Kiểm tra biên dịch Python, CloudFormation Lint & cú pháp JavaScript
.venv\Scripts\python.exe -m compileall -q src tests scripts
.venv\Scripts\cfn-lint.exe infrastructure\cloudformation\weathercloud-tuan2.yaml infrastructure\cloudformation\weathercloud-tuan3.yaml infrastructure\cloudformation\weathercloud-tuan4.yaml
node --check dashboard/js/app.js

# 5. Kiểm tra lỗ hổng dependencies (pip-audit)
.venv\Scripts\python.exe -m pip_audit -r requirements.txt

# 6. Đóng gói Lambda deployment package (Linux x86_64 Python 3.11)
.venv\Scripts\python.exe scripts/dong_goi_lambda.py

# 7. Mở Weather Dashboard kèm mục Analytics & Athena Benchmark
python -m http.server 8080
# Sau đó mở trình duyệt tới: http://localhost:8080/dashboard/
```

Hướng dẫn tái triển khai toàn hệ thống từ đầu xem [docs/deployment-guide.md](docs/deployment-guide.md), hướng dẫn dọn dẹp an toàn sau bảo vệ xem [docs/cleanup-guide.md](docs/cleanup-guide.md), và thiết kế IAM Least Privilege tham khảo cho Production xem [docs/security/least-privilege-design.md](docs/security/least-privilege-design.md).

## 14. Kết quả triển khai AWS Tuần 1 & Tuần 2

### Tuần 1 — AWS Foundation
- **STS & IAM**: Xác thực profile `learnerlab` (`us-east-1`); xác nhận `LabRole` khả dụng.
- **VPC & S3**: Tái sử dụng Default VPC (`vpc-0fcef5a32815d3a8f`); tạo Bucket `weathercloud-analytics-hcm-20261210` với Block Public Access (4/4), `SSE-S3` (`AES256`), `Versioning = Enabled`, `BucketOwnerEnforced` và đủ 4 Resource Tags (`Project`, `Owner`, `Environment`, `Week=Week-01`). Chi tiết: [docs/aws-foundation-assessment.md](docs/aws-foundation-assessment.md).

### Tuần 2 — Pipeline Dữ liệu, Lambda, Glue & Athena
- **Secrets Manager & Lambda**: Tạo `weathercloud/api-keys`; triển khai `weathercloud-thu-thap` (`256 MB`, `120s`) và `weathercloud-kiem-tra-chuan-hoa` (`256 MB`, `60s`), kiểm chứng CloudWatch Logs và idempotency ([week2-lambda-verification.md](docs/week2-lambda-verification.md)).
- **Historical Backfill 30 ngày (`2026-11-09` → `2026-12-08`)**: Thu thập `2.832 / 2.880` bản ghi hợp lệ (**`98,33%`**), `96` bản ghi quarantine; đối chiếu raw xác nhận `48` giờ thiếu thuộc phía máy chủ OpenWeather ([week2-s3-dq-athena-report.md](docs/week2-s3-dq-athena-report.md)).
- **Glue ETL & Athena Parquet**: Chạy `weathercloud-etl-tong-hop` (`SUCCEEDED`, `145s`, `290.0 DPU-seconds`), tạo `124` tệp Snappy Parquet (`791,332 bytes`, giảm `42,5%` dung lượng) và giảm `95,37%`–`95,38%` dung lượng quét Athena ([week2-glue-athena-report.md](docs/week2-glue-athena-report.md)).
- **Bảo mật & Chi phí**: Đặt CloudWatch Log retention `14` ngày; `0` phát hiện lộ secret; chi phí ước tính thực tế `~0,036 USD` so với `0 USD` trên Cost Explorer ([week2-security-cost-report.md](docs/week2-security-cost-report.md)). Tổng hợp kiểm thử (`28/28` pytest): [week2-testing-evidence-summary.md](docs/week2-testing-evidence-summary.md).

## 15. Danh sách minh chứng

- **Tuần 1**: Đầy đủ 8 ảnh minh chứng AWS Console tại `evidence/week-01/github-public/` ([docs/evidence-checklist.md](docs/evidence-checklist.md)).
- **Tuần 2**: Đã hoàn thành minh chứng kỹ thuật qua 5 báo cáo AWS CLI/Logs/Athena trong `docs/week2-*.md` và `6` ảnh AWS Console tại `evidence/week-02/github-public/`: `01-lambda-functions.png`, `02-secrets-manager.png`, `03-s3-datalake.png`, `04-glue-etl-job.png`, `05-athena-queries.png`, `06-cloudwatch-logs.png` (chi tiết tại [docs/week2-deployment-guide.md](docs/week2-deployment-guide.md#6-checklist-ảnh-minh-chứng-aws-console-tuần-2)).
- **Tuần 3**: Đầy đủ `15` ảnh minh chứng AWS Console tại [`evidence/week-03/github-public/`](evidence/week-03/github-public/) (`01-lambda-monitoring.png` → `15-cloudwatch-alarm-sns-email.png`), hướng dẫn triển khai ([docs/week3-deployment-guide.md](docs/week3-deployment-guide.md)), báo cáo tích hợp/bảo mật/chi phí ([docs/week3-integration-security-cost-report.md](docs/week3-integration-security-cost-report.md)) và báo cáo tổng kết ([docs/week3-final-report.md](docs/week3-final-report.md)).
- **Tuần 4**: Tổng cộng **`65`** ảnh minh chứng tại [`evidence/week-04/github-public/`](evidence/week-04/github-public/) (`01`–`63` đã push; `64`–`65` chờ Commit 15), báo cáo SLA ([docs/week4-sla-report.md](docs/week4-sla-report.md)), E2E ([docs/week4-aws-integration-report.md](docs/week4-aws-integration-report.md)), Analytics & Athena Benchmark ([docs/week4-advanced-analytics-report.md](docs/week4-advanced-analytics-report.md)), Forecasting ([docs/week4-forecasting-report.md](docs/week4-forecasting-report.md)), Kiểm định 8F-B ([docs/week4-final-technical-validation.md](docs/week4-final-technical-validation.md)), Tối ưu chi phí ([docs/week4-cost-optimization-report.md](docs/week4-cost-optimization-report.md)), Rubric tham chiếu ([docs/week4-rubric-assessment.md](docs/week4-rubric-assessment.md)), Hồ sơ Video Demo ([docs/final-report/video-demo.md](docs/final-report/video-demo.md)) và Facts Sheet ([docs/final-report/week4-submission-facts.md](docs/final-report/week4-submission-facts.md)).
- **Tổng ảnh minh chứng công khai toàn dự án:** **`94`** ảnh (Tuần 1: `8`, Tuần 2: `6`, Tuần 3: `15`, Tuần 4: `65` — trong đó `63` ảnh Tuần 4 đã có trên `origin/develop`).

### Chi phí AWS (Estimated — KHÔNG cộng dồn các snapshot)

| Giai đoạn | Chi phí Estimated | Phạm vi & Nguồn |
|---|---:|---|
| Tuần 3 | `$0,0972 USD` | Toàn tài khoản Learner Lab |
| Phiên 8F-B | `$0,350774 USD` | `GetCostAndUsage` `2026-12-01` → `2026-12-28` exclusive (`ảnh 63`) |
| Video V1/V2 | `~$0,54 USD` | Ước tính hiển thị trên Console Home |
| Video V4 *(mới nhất)* | **`$0,59 USD`** | Cost Explorer live `01/12/2026–28/12/2026`, `14` services (`V4-11a.png`) |

> Chi phí trên là **Estimated** của toàn tài khoản AWS Academy Learner Lab, không phải hóa đơn chốt riêng của từng thử nghiệm. Trạng thái môi trường: EventBridge **`DISABLED`**; **`CLEANUP NOT EXECUTED — WAITING FOR STUDENT APPROVAL AFTER PROJECT DEFENSE`**.

## 16. Lịch sử phát triển GitHub

| STT | Commit ID | Thời gian commit (UTC+7) | Thời gian push đã xác minh | Nội dung công việc |
|---|---|---|---|---|
| 1 | [`62874f3`](https://github.com/chnghi/weathercloud-analytics/commit/62874f3) | 10/12/2026 10:00:49 | Chưa xác minh | Tài liệu kiến trúc |
| 2 | [`1f75c89`](https://github.com/chnghi/weathercloud-analytics/commit/1f75c89) | 10/12/2026 14:51:00 | Chưa xác minh | Đánh giá AWS Foundation |
| 3 | [`7b4f3a3`](https://github.com/chnghi/weathercloud-analytics/commit/7b4f3a3) | 10/12/2026 15:10:23 | 10/12/2026 15:14:33 | Tạo S3 Bucket |
| 4 | [`4416402`](https://github.com/chnghi/weathercloud-analytics/commit/4416402) | 10/12/2026 15:11:36 | Chưa xác minh | Cấu hình bảo mật và Resource Tags |
| 5 | [`1d76212`](https://github.com/chnghi/weathercloud-analytics/commit/1d76212) | 10/12/2026 16:39:09 | 10/12/2026 16:39:19 | Hoàn thiện báo cáo, nhật ký, khai báo AI và minh chứng |
| 6 | [`f7243ba`](https://github.com/chnghi/weathercloud-analytics/commit/f7243ba) | 11/12/2026 09:35:48 | Chưa xác minh | Bổ sung minh chứng AWS |
| 7 | [`4d10369`](https://github.com/chnghi/weathercloud-analytics/commit/4d10369) | 11/12/2026 13:28:51 | Chưa xác minh | Hoàn thiện README và mục lục |
| 8 | [`e7a8351`](https://github.com/chnghi/weathercloud-analytics/commit/e7a8351) | 11/12/2026 13:28:51 | Chưa xác minh | Hoàn thiện báo cáo và nhật ký |
| 9 | [`e68abeb`](https://github.com/chnghi/weathercloud-analytics/commit/e68abeb) | 11/12/2026 13:28:51 | Chưa xác minh | Hoàn thiện danh mục minh chứng |
| 10 | [`9bf079b`](https://github.com/chnghi/weathercloud-analytics/commit/9bf079b) | 11/12/2026 13:28:52 | 11/12/2026 13:53:53 | Che email cá nhân trên ảnh minh chứng |
| 11 | [`0cc941f`](https://github.com/chnghi/weathercloud-analytics/commit/0cc941f) | 11/12/2026 14:34:08 | Chưa xác minh | Rà soát và hoàn thiện báo cáo nộp bài |

### Tuần 2 (`11/12/2026 – 18/12/2026`, `15` commit)

| STT | Commit ID | Thời gian commit (`UTC+7`) | Nội dung |
|---:|---|---|---|
| 1 | [`769f493`](https://github.com/chnghi/weathercloud-analytics/commit/769f493) | 17/12/2026 09:31:01 | `docs: cap nhat checklist va pham vi tuan 2` |
| 2 | [`85b2bbe`](https://github.com/chnghi/weathercloud-analytics/commit/85b2bbe) | 17/12/2026 09:43:07 | `feat: bo sung pipeline thu thap va chuan hoa du lieu` |
| 3 | [`822050f`](https://github.com/chnghi/weathercloud-analytics/commit/822050f) | 17/12/2026 09:43:50 | `test: kiem thu du lieu lich su va data quality` |
| 4 | [`050bc24`](https://github.com/chnghi/weathercloud-analytics/commit/050bc24) | 17/12/2026 09:47:46 | `feat: chuan bi goi Lambda va ha tang AWS tuan 2` |
| 5 | [`593f014`](https://github.com/chnghi/weathercloud-analytics/commit/593f014) | 17/12/2026 10:04:25 | `docs: ghi nhan cau hinh IAM S3 va Secrets Manager` |
| 6 | [`c21d739`](https://github.com/chnghi/weathercloud-analytics/commit/c21d739) | 17/12/2026 10:08:00 | `docs(week2): hoan thien bao cao trien khai Lambda S3 Glue va Athena` |
| 7 | [`200ec5b`](https://github.com/chnghi/weathercloud-analytics/commit/200ec5b) | 17/12/2026 14:20:36 | `test: kiem thu van hanh Lambda va idempotency tren AWS` |
| 8 | [`d3b716f`](https://github.com/chnghi/weathercloud-analytics/commit/d3b716f) | 17/12/2026 14:36:23 | `test: xac minh chat luong du lieu S3 va historical backfill` |
| 9 | [`07c369d`](https://github.com/chnghi/weathercloud-analytics/commit/07c369d) | 17/12/2026 14:42:29 | `docs(week2): go ban nhap worklog tuan 2 khoi develop` |
| 10 | [`597220f`](https://github.com/chnghi/weathercloud-analytics/commit/597220f) | 17/12/2026 14:54:45 | `test: nghiem thu Glue ETL va truy van Athena` |
| 11 | [`a598808`](https://github.com/chnghi/weathercloud-analytics/commit/a598808) | 17/12/2026 17:32:20 | `docs: ra soat bao mat IAM va chi phi AWS` |
| 12 | [`2356c9d`](https://github.com/chnghi/weathercloud-analytics/commit/2356c9d) | 17/12/2026 17:53:14 | `docs: tong hop kiem thu va minh chung ky thuat tuan 2` |
| 13 | [`5168b63`](https://github.com/chnghi/weathercloud-analytics/commit/5168b63) | 17/12/2026 18:17:29 | `docs: hoan thien huong dan trien khai va su dung tuan 2` |
| 14 | [`be8fabd`](https://github.com/chnghi/weathercloud-analytics/commit/be8fabd) | 17/12/2026 18:36:12 | `docs: tong ket nghiem thu va ban giao tuan 2` |
| 15 | [`d2309ea`](https://github.com/chnghi/weathercloud-analytics/commit/d2309ea) | 17/12/2026 23:33:49 | `docs: bo sung anh minh chung AWS tuan 2` |

- Xem lịch sử commit đầy đủ trên GitHub: [commits/develop](https://github.com/chnghi/weathercloud-analytics/commits/develop)
- Báo cáo tổng kết Tuần 2: [docs/week2-final-report.md](docs/week2-final-report.md) | Nhật ký Tuần 2: [docs/worklogs/week-02.md](docs/worklogs/week-02.md) | Phân công: [tasks/todo.md](tasks/todo.md)

### Tuần 3 (`18/12/2026 – 25/12/2026`, `6` commit đã push, `11 giờ 30 phút`)

| STT | Commit | Thời gian UTC+7 | Nội dung |
|---:|---|---|---|
| 1 | [`853b2ef`](https://github.com/chnghi/weathercloud-analytics/commit/853b2ef) | 19/12/2026 12:32:45 | Triển khai Lambda giám sát và Step Functions |
| 2 | [`63ca0fd`](https://github.com/chnghi/weathercloud-analytics/commit/63ca0fd) | 19/12/2026 13:45:36 | Kiểm thử Retry, Catch, SQS DLQ và SNS |
| 3 | [`6d1ded5`](https://github.com/chnghi/weathercloud-analytics/commit/6d1ded5) | 19/12/2026 18:26:59 | Triển khai EventBridge tự động thu thập dữ liệu |
| 4 | [`0e030e8`](https://github.com/chnghi/weathercloud-analytics/commit/0e030e8) | 19/12/2026 19:32:02 | Triển khai CloudWatch Custom Metrics và Alarms |
| 5 | [`60d846f`](https://github.com/chnghi/weathercloud-analytics/commit/60d846f) | 19/12/2026 22:01:42 | Kiểm thử tích hợp, bảo mật IAM và chi phí AWS |
| 6 | [`31a2b50`](https://github.com/chnghi/weathercloud-analytics/commit/31a2b50) | 19/12/2026 22:36:24 | Hoàn thiện hồ sơ báo cáo tiến độ tuần 3 |

- Báo cáo tổng kết Tuần 3: [docs/week3-final-report.md](docs/week3-final-report.md) | Hướng dẫn triển khai: [docs/week3-deployment-guide.md](docs/week3-deployment-guide.md) | Tích hợp, Bảo mật & Chi phí: [docs/week3-integration-security-cost-report.md](docs/week3-integration-security-cost-report.md) | Nhật ký Tuần 3: [docs/worklogs/week-03.md](docs/worklogs/week-03.md) | Khai báo AI: [docs/ai-usage.md](docs/ai-usage.md) | Minh chứng: [`evidence/week-03/github-public/`](evidence/week-03/github-public/) (`15` ảnh) | Trạng thái kiểm thử: **`63/63` pytest PASS**.

### Tuần 4 (`25/12/2026 – 01/01/2027`, `14` commit đã push, dự kiến `15` sau Commit 15)

| STT | Commit | Thời gian UTC+7 | Nội dung |
|---:|---|---|---|
| 1 | [`5f00418`](https://github.com/chnghi/weathercloud-analytics/commit/5f00418) | 27/12/2026 13:22:11 | Triển khai Pipeline Health Dashboard |
| 2 | [`38f4d14`](https://github.com/chnghi/weathercloud-analytics/commit/38f4d14) | 27/12/2026 13:54:50 | Cấu hình S3 Lifecycle 90 ngày |
| 3 | [`826fb7e`](https://github.com/chnghi/weathercloud-analytics/commit/826fb7e) | 27/12/2026 14:39:11 | Triển khai Dashboard thời tiết và chất lượng không khí |
| 4 | [`022d372`](https://github.com/chnghi/weathercloud-analytics/commit/022d372) | 27/12/2026 17:00:02 | Kiểm thử cục bộ, bảo mật và khả năng tái triển khai |
| 5 | [`d068b81`](https://github.com/chnghi/weathercloud-analytics/commit/d068b81) | 27/12/2026 18:19:19 | Đo lường SLA và kiểm thử vận hành tự động |
| 6 | [`04ec276`](https://github.com/chnghi/weathercloud-analytics/commit/04ec276) | 27/12/2026 19:48:02 | Kiểm thử tích hợp End-to-End AWS Glue/Athena |
| 7 | [`8aedd3a`](https://github.com/chnghi/weathercloud-analytics/commit/8aedd3a) | 27/12/2026 20:22:10 | Tối ưu chi phí AWS và hoàn thiện kiến trúc |
| 8 | [`fe44b4e`](https://github.com/chnghi/weathercloud-analytics/commit/fe44b4e) | 27/12/2026 22:12:14 | Hoàn thiện CI bảo mật và kiểm định chất lượng cuối kỳ |
| 9 | [`4c7a468`](https://github.com/chnghi/weathercloud-analytics/commit/4c7a468) | 27/12/2026 22:20:20 | Chuẩn hóa cách chạy pytest trên GitHub Actions |
| 10 | [`43ce128`](https://github.com/chnghi/weathercloud-analytics/commit/43ce128) | 27/12/2026 23:20:53 | Phân tích dữ liệu chuyên sâu và benchmark Athena |
| 11 | [`7596a32`](https://github.com/chnghi/weathercloud-analytics/commit/7596a32) | 28/12/2026 00:10:59 | Dự báo chất lượng không khí và đánh giá đa mô hình |
| 12 | [`33cc443`](https://github.com/chnghi/weathercloud-analytics/commit/33cc443) | 28/12/2026 00:24:52 | Loại bỏ phụ thuộc snapshot cục bộ trong kiểm thử dự báo |
| 13 | [`696b012`](https://github.com/chnghi/weathercloud-analytics/commit/696b012) | 28/12/2026 00:46:33 | Chuẩn hóa newline và checksum artifact đa nền tảng |
| 14 | [`3a78478`](https://github.com/chnghi/weathercloud-analytics/commit/3a78478) | 28/12/2026 01:33:27 | Kiểm chứng độ tin cậy AWS và hoàn thiện kiến trúc cuối kỳ |

- Nhật ký Tuần 4: [docs/worklogs/week-04.md](docs/worklogs/week-04.md) | Video Demo: [docs/final-report/video-demo.md](docs/final-report/video-demo.md) | Facts Sheet: [docs/final-report/week4-submission-facts.md](docs/final-report/week4-submission-facts.md) | Minh chứng: [`evidence/week-04/github-public/`](evidence/week-04/github-public/) (`65` ảnh: `01`–`63` đã push; `64`–`65` chờ Commit 15) | Trạng thái CI: **`127/127` pytest PASS** ([Run `52153315591`](https://github.com/chnghi/weathercloud-analytics/actions/runs/52153315591)).
- **Ghi chú**:
  - Thời gian trình bày theo giờ Việt Nam (`UTC+7`).
  - Thời gian commit và thời gian push là hai thông tin khác nhau; thời gian commit không đại diện cho thời lượng làm việc thực tế của sinh viên.
  - Tổng số commit hiện có trên `origin/develop`: **`51`** commits (dự kiến `52` sau khi Commit 15 được push).

## 17. Kế hoạch bốn tuần

| Giai đoạn | Hạng mục chính | Trạng thái |
|---|---|---|
| **Tuần 1** | Nghiên cứu dịch vụ AWS; Thiết kế kiến trúc; Kiểm tra `LabRole` và VPC; Tạo S3 Bucket; Cấu hình bảo mật; Resource Tags; Minh chứng và báo cáo | **Hoàn thành** |
| **Tuần 2** | Data Ingestion; Data Quality; Historical Backfill; Lambda; Secrets Manager; Glue và Athena | **Hoàn thành** |
| **Tuần 3** | EventBridge; Step Functions; Retry và DLQ; CloudWatch Custom Metrics & Alarms; SNS; Kiểm thử E2E (`63/63` pytest) | **Hoàn thành** |
| **Tuần 4** | Pipeline Health Dashboard; S3 Lifecycle 90 ngày; Weather Dashboard (Snapshot); Đo SLA 3 chu kỳ (`n=3`); Athena Benchmark `18/18`; Forecasting `720h`; 8F-B Reliability; CI `127/127`; Cost `$0,59`; Video Demo `08:42.57` | **Hoàn thành kỹ thuật & hồ sơ cuối kỳ** *(chờ Commit 15 & nộp HCMUTE)* |

## 18. Thành viên và vai trò

- **Châu Hữu Nghị** (MSSV: `24110036`) — **Trưởng nhóm** — Thiết kế kiến trúc, cấu hình môi trường, triển khai hạ tầng AWS, quản lý mã nguồn và hồ sơ nộp đồ án.

## 19. Khai báo sử dụng AI

Dự án có sử dụng **ChatGPT (`GPT-6.2 Thinking`)** và **Antigravity (`Gemini Hydrogen Medium`)** trong Tuần 4 để hỗ trợ phân tích, kiểm thử, tài liệu và quay màn hình video thô (sinh viên trực tiếp thu âm lời thuyết minh bằng giọng thật). Chi tiết xem [docs/ai-usage.md](docs/ai-usage.md).

## 20. Các lưu ý bảo mật & Giới hạn AWS Academy Learner Lab

- Tuyệt đối không công khai `.env`, API Key, Access Key, Secret Key hoặc Session Token lên GitHub.
- Không thiết lập Bucket Policy công khai trên S3; giữ nguyên Block Public Access (4/4).
- Ảnh chứa AWS Account ID đầy đủ chỉ dùng cho hồ sơ nộp giảng viên; mọi tài liệu công khai trên GitHub đều che Account ID (`********2909`).
- **Giới hạn AWS Academy Learner Lab**: Phiên lab có thời hạn tạm thời (cần làm mới credentials khi hết phiên), không cho phép tạo IAM User/Role mới và sử dụng `LabRole` dùng chung nên chưa thể khẳng định đáp ứng hoàn toàn nguyên tắc quyền tối thiểu (Least Privilege).
