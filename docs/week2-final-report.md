# Báo cáo Tổng kết, Nghiệm thu và Bàn giao Tuần 2 — WeatherCloud Analytics

- **Tên dự án**: WeatherCloud Analytics (`Weather/Air-quality Data Collection and Analysis System`)
- **Sinh viên thực hiện**: Châu Hữu Nghị (MSSV: `24110036`) — **Trưởng nhóm**
- **Giảng viên hướng dẫn**: Huỳnh Xuân Phụng
- **Nhánh phát triển**: `develop` | **AWS Region**: `us-east-1` (AWS Academy Learner Lab, Account: `********2909`)
- **Thời gian báo cáo Tuần 2**: `11/12/2026 – 18/12/2026` (**Tổng thời lượng**: `13 giờ 57 phút`, xem [nhật ký Tuần 2](worklogs/week-02.md))
- **Tài liệu liên quan**: [Phân công công việc](../tasks/todo.md) | [Khai báo AI](ai-usage.md) | [Hướng dẫn triển khai](week2-deployment-guide.md)
- **Trạng thái nghiệm thu**: **Đã hoàn thành nghiệm thu kỹ thuật và bổ sung đầy đủ `6` ảnh minh chứng AWS Console Tuần 2** trong [`evidence/week-02/github-public/`](../evidence/week-02/github-public/).

---

## 1. Mục tiêu và Phạm vi Công việc Tuần 2

- Khôi phục có chọn lọc từ `backup/prepared-code` các thành phần thuộc **Tuần 2**: thu thập 3 nguồn API (`Open-Meteo`, `OpenWeather`, `Visual Crossing`), chuẩn hóa dữ liệu UTC, kiểm tra chất lượng dữ liệu (Data Quality & Quarantine), Historical Backfill 30 ngày và lưu trữ phân vùng trên Amazon S3.
- Đóng gói và triển khai **AWS Secrets Manager**, **AWS Lambda** (`python3.11`), **AWS Glue ETL** (`curated/` Parquet) và **Amazon Athena** (`weathercloud-workgroup`) bằng CloudFormation phạm vi Tuần 2 (`weathercloud-tuan2.yaml`).
- **Không triển khai trước** các thành phần Tuần 3–4 (`EventBridge`, `Step Functions`, `SQS DLQ`, `SNS`, `CloudWatch Alarm`, Dashboard chính thức).

---

## 2. Kết quả Triển khai Dịch vụ AWS Tuần 2

| Dịch vụ | Tài nguyên đã triển khai | Kết quả xác minh thực tế |
|---|---|---|
| **Amazon S3** | `weathercloud-analytics-hcm-20261210` | Lưu `310` objects (`4,142,199 bytes` ~ `3.95 MB`) qua các vùng `raw/`, `processed/`, `quarantine/`, `curated/`, `code/`, `scripts/`, `athena-results/`. Bật 4/4 Block Public Access, `SSE-S3`, Versioning, `BucketOwnerEnforced` và 4 Resource Tags. |
| **Secrets Manager** | `weathercloud/api-keys` | Lưu API Key an toàn ngoài mã nguồn, gắn đủ 4 Resource Tags (`Week=Week-02`). |
| **AWS Lambda** | `weathercloud-thu-thap` (`256 MB`, `120s`), `weathercloud-kiem-tra-chuan-hoa` (`256 MB`, `60s`) | Runtime `python3.11` (`x86_64`), dùng `LabRole`. CloudWatch Logs ghi nhận thực thi thành công (`Max Memory Used`: `97–99 MB`); kiểm thử idempotency chạy lại cùng đầu vào (`StatusCode 200`) không sinh bản ghi trùng. |
| **AWS Glue** | DB `weathercloud_db` (`4` bảng), Job `weathercloud-etl-tong-hop` | `Glue 4.0`, `G.1X`, `2` workers, `FLEX`. Chạy `1` lần (`SUCCEEDED`, `145s`, `290.0 DPU-seconds`, không lỗi log). |
| **Amazon Athena** | Workgroup `weathercloud-workgroup` | Tạo và chạy `MSCK REPAIR TABLE` cho 4 bảng (`thoi_tiet`, `chat_luong_khong_khi`, `thoi_tiet_curated`, `chat_luong_khong_khi_curated`). |
| **CloudWatch Logs** | `4` Log Groups (`/aws/lambda/...`, `/aws-glue/jobs/...`) | Đã thiết lập `retention = 14 ngày`; `0` phát hiện lộ secret. |

---

## 3. Kết quả Thu thập, Chuẩn hóa & Kiểm tra Chất lượng Dữ liệu

- **Historical Backfill 30 ngày (`2026-11-09` → `2026-12-08`)**:
  - Tổng hợp đạt **`2.832 / 2.880` bản ghi hợp lệ (`98,33%`)**: `open_meteo` thời tiết (`720/720`), `visual_crossing` thời tiết (`720/720`), `open_meteo` không khí (`720/720`, `european_aqi`), `openweather` không khí (`672/720`, `openweather_1_5`).
  - **48 giờ thiếu của OpenWeather**: Đối chiếu trực tiếp tệp raw (`696` phần tử trên 31 ngày = 744h) xác nhận API OpenWeather thiếu sẵn 2 khoảng `2026-11-17T01Z`→`18T00Z` và `2026-11-24T01Z`→`25T00Z`; hệ thống **không** bù dữ liệu giả.
  - Cộng thêm `4` bản ghi `hien_tai` ngày `17/12/2026` → Tổng **`2.836` bản ghi** trên S3 `processed/` & `curated/` (khớp 100% giữa S3 và Athena).
- **Data Quality & Quarantine**:
  - `0` lỗi schema, `0` lỗi ngưỡng vật lý, `0` ID trùng lặp, `0` sai định dạng UTC (`...Z`), giữ nguyên `null` cho `luong_mua_mm` của `visual_crossing` khi API không có giá trị, và tách biệt 2 thang AQI (`european_aqi` vs `openweather_1_5`).
  - **`96` bản ghi quarantine** (`81` `LOI_NGOAI_KHOANG_THOI_GIAN`, `15` `LOI_THOI_GIAN`) thuộc các mốc ranh giới `08/11` và `09/12`.

---

## 4. Hiệu quả Lưu trữ & Quét Dữ liệu khi dùng Parquet (`curated/`)

| Chỉ số so sánh | JSONL (`processed/`) | Snappy Parquet (`curated/`) | Mức cải thiện |
|---|---|---|---|
| Dung lượng lưu trữ (`124` tệp) | `1,344.75 KB` | `791,332 bytes` (~`772.79 KB`) | **Giảm 42,5%** |
| Athena `DataScanned` (`thoi_tiet`) | `697,487 bytes` | `32,293 bytes` | **Giảm 95,37%** |
| Athena `DataScanned` (`chat_luong_khong_khi`) | `679,534 bytes` | `31,383 bytes` | **Giảm 95,38%** |

---

## 5. Kết quả Kiểm thử Tự động & Kiểm tra Tĩnh

- **`pytest -v`**: **`28/28` tests PASS** (`0` failed, `0` skipped) thuộc phạm vi Tuần 2 (chênh lệch so với `40/44` test trên `backup/prepared-code` là do `5` tệp test thuộc Tuần 3–4 chưa đưa vào `develop`).
- **`python -m compileall -q src tests scripts`**: `exit=0`.
- **`cfn-lint` trên [`weathercloud-tuan2.yaml`](../infrastructure/cloudformation/weathercloud-tuan2.yaml)**: `exit=0`.

---

## 6. Kết quả Rà soát Bảo mật & Chi phí AWS

- **Bảo mật**: Quét toàn bộ tệp đang theo dõi trong Git và CloudWatch Logs cho **`0` phát hiện lộ API Key hay AWS credentials**. S3 giữ nguyên Block Public Access (4/4) và mã hóa `SSE-S3`. Lưu ý `LabRole` là role dùng chung của AWS Academy Learner Lab nên **chưa thể khẳng định đáp ứng hoàn toàn nguyên tắc quyền tối thiểu (Least Privilege)**.
- **Chi phí AWS (`us-east-1`)**:
  - **Trên hóa đơn (`aws ce get-cost-and-usage`)**: `UnblendedCost = 0 USD` (`2026-12-01` → `2026-12-18`, do độ trễ cập nhật billing).
  - **Ước tính thực tế trong ngày kiểm thử**: **~`0,036 USD`** (Glue ETL `~0.023 USD`, Secrets Manager `~0.013 USD/ngày`, Athena `12` truy vấn × mức tối thiểu `10 MB` = `120 MB` ≈ `0.00057 USD`, S3 `< 0.0001 USD`, Lambda/CloudWatch trong Free Tier `0.00 USD`).

---

## 7. Phân loại Commit Tuần 1 và Danh sách Commit Thực tế Thuộc Tuần 2 (Nhánh `develop`)

- **Các commit thuộc Tuần 1** (`10–11/12/2026`, chốt đến `167c082`, chi tiết tại `README.md`): Thiết lập AWS Foundation, S3 Bucket, bảo mật, minh chứng và báo cáo Tuần 1.
- **Các commit thuộc Tuần 2** (`17/12/2026`, đầy đủ `15` commit từ `769f493` đến `d2309ea` trước đợt hoàn thiện hồ sơ nộp bài):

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

---

## 8. Hạn chế còn tồn tại & Công việc cho Tuần 3

- **Minh chứng AWS Console đã bổ sung (`evidence/week-02/github-public/`)**: Đầy đủ `6` ảnh (`01-lambda-functions.png`, `02-secrets-manager.png`, `03-s3-datalake.png`, `04-glue-etl-job.png`, `05-athena-queries.png`, `06-cloudwatch-logs.png`), đã kiểm tra không chứa API Key, AWS credentials hay session token.
- **Giới hạn đã xác minh**: Thử nghiệm idempotency Lambda mới xác minh trường hợp chạy lại cùng đầu vào `raw/`; môi trường Learner Lab dùng `LabRole` chung và phiên lab tạm thời.
- **Kế hoạch Tuần 3**: Triển khai điều phối tự động (`EventBridge` 60 phút/lần, `Step Functions` Retry/Catch), xử lý lỗi bất đồng bộ (`SQS DLQ`, `SNS` cảnh báo AQI/lỗi nguồn), giám sát `CloudWatch` custom metrics/Alarms và chuẩn bị dữ liệu cho Dashboard.
