# Báo cáo Nghiệm thu AWS Glue ETL và Amazon Athena (Phiên 3)

- **Ngày kiểm thử**: `17/12/2026` (Bucket: `weathercloud-analytics-hcm-20261210`, Region: `us-east-1`, Workgroup: `weathercloud-workgroup`).

## 1. Cấu hình Glue Database, Glue Job & Ngân sách trước khi chạy

- **Glue Database**: `weathercloud_db` (CatalogId `********2909`).
- **Glue Job**: `weathercloud-etl-tong-hop`
  - **Script**: `s3://weathercloud-analytics-hcm-20261210/scripts/glue/glue_etl_tong_hop.py` (`2,067` bytes, khớp `scripts/glue/glue_etl_tong_hop.py`).
  - **Cấu hình**: `GlueVersion = 4.0`, `WorkerType = G.1X`, `NumberOfWorkers = 2`, `ExecutionClass = FLEX`, `MaxRetries = 0`, `Timeout = 120` phút, `Role = LabRole`.
  - **Cơ chế xử lý**: Đọc JSONL từ `processed/{loai}/`, khử trùng lặp bằng `Window.partitionBy("id_ban_ghi").orderBy(thoi_gian_thu_thap_utc.desc())`, bật `spark.sql.sources.partitionOverwriteMode = dynamic` để chỉ ghi đè các partition có trong lô hiện tại, và ghi `coalesce(1)` ra định dạng Snappy Parquet phân vùng theo `nguon/nam/thang/ngay`.
- **Ngân sách trước khi chạy**: Kiểm tra `aws ce get-cost-and-usage` (`2026-12-01` → `2026-12-18`) ghi nhận `UnblendedCost = 0 USD`.

## 2. Kết quả thực thi AWS Glue ETL (chạy đúng 1 lần)

- **JobRunId**: `jr_46a148d652ad303e8062e294e206cf278a79044b75716c6bd4a9622f09d95912`
- **Trạng thái**: `SUCCEEDED` (`ErrorMessage = null`)
- **Thời gian**: Bắt đầu `14:44:39 +07:00`, hoàn tất `14:47:16 +07:00` (**`145` giây**).
- **Tài nguyên tiêu thụ & Phân biệt chi phí**:
  - **Chi phí ước tính cho lần chạy**: `290.0 DPU-seconds` (~`0.0806 DPU-hours`), ước tính khoảng **`0.023 USD`** theo đơn giá Glue 4.0 FLEX (`$0.29/DPU-hour`); các truy vấn Athena quét tổng `< 2 MB` (~`< 0.00001 USD`).
  - **Chi phí đã ghi nhận trên hóa đơn**: Kiểm tra `aws ce get-cost-and-usage` trước khi chạy ghi nhận `UnblendedCost = 0 USD` (AWS Cost Explorer có độ trễ cập nhật dữ liệu billing so với thời điểm thực thi).
- **CloudWatch Logs**: Log stream `/aws-glue/jobs/error` ghi nhận `OutputCommitCoordinator stopped!` và `Successfully stopped SparkContext`, không phát sinh lỗi.

## 3. Kiểm tra dữ liệu Parquet (`curated/`) & Glue Catalog

- **Trên Amazon S3 (`curated/`)**:
  - Tạo `124` tệp `.snappy.parquet` (+ `2` tệp `_SUCCESS`), tổng dung lượng **`791,332 bytes`** (~`772.79 KB`), giảm **`42.5%`** dung lượng lưu trữ so với `processed/` JSONL (`1,344.75 KB`).
  - Phân vùng đầy đủ theo cấu trúc `curated/{loai}/nguon={nguon}/nam={nam}/thang={thang}/ngay={ngay}/`.
- **Glue Catalog (`weathercloud_db`)**: Đã đăng ký theo định nghĩa tái triển khai trong [`sql/tao_bang_athena.sql`](../sql/tao_bang_athena.sql) (`CREATE EXTERNAL TABLE IF NOT EXISTS ... STORED AS PARQUET`) và chạy `MSCK REPAIR TABLE` cho 2 bảng Parquet (`MapredParquetInputFormat`):
  - `thoi_tiet_curated`: `720` `lich_su` + `1` `hien_tai` (`open_meteo`), `720` `lich_su` + `1` `hien_tai` (`visual_crossing`) → Tổng `1,442` bản ghi.
  - `chat_luong_khong_khi_curated`: `720` `lich_su` + `1` `hien_tai` (`open_meteo`, `european_aqi`), `672` `lich_su` + `1` `hien_tai` (`openweather`, `openweather_1_5`) → Tổng `1,394` bản ghi.
  - Khớp **100%** tổng `2,836` bản ghi so với tầng `processed/` và khớp `2,832` bản ghi lịch sử trên máy local (`4` bản ghi chênh lệch là dữ liệu `hien_tai` thu thập ngày `17/12/2026`).

## 4. Kết quả truy vấn phân tích trên Amazon Athena & Hiệu năng Parquet vs JSON

### 4.1. Tổng hợp Thời tiết (`thoi_tiet` vs `thoi_tiet_curated`)

| Nguồn | Số bản ghi (`n`) | Nhiệt độ TB (`°C`) | Min / Max (`°C`) | Độ ẩm TB (`%`) | Tổng lượng mưa (`mm`) | Gió TB (`km/h`) |
|---|---:|---:|---:|---:|---:|---:|
| `open_meteo` | `721` | `28.84` | `24.3` / `34.9` | `75.30` | `68.2` | `5.80` |
| `visual_crossing` | `721` | `29.51` | `24.0` / `36.0` | `75.89` | `116.2` | `9.50` |

### 4.2. Tổng hợp Chất lượng không khí (`chat_luong_khong_khi` vs `chat_luong_khong_khi_curated`)

| Nguồn | Thang AQI | Số bản ghi (`n`) | AQI TB (Min / Max) | PM2.5 TB (`µg/m³`) | PM10 TB (`µg/m³`) | Mốc AQI cao |
|---|---|---:|---|---:|---:|---|
| `open_meteo` | `european_aqi` (`0–500`) | `721` | `53.21` (`26.0` / `105.0`) | `26.50` | `28.94` | `3` mốc (`>= 100`, `2026-11-25T07Z` → `2026-11-26T08Z`) |
| `openweather` | `openweather_1_5` (`1–5`) | `673` | `1.88` (`1.0` / `4.0`) | `12.83` | `18.42` | `1` mốc (`>= 4`, `2026-11-25T03Z`) |

### 4.3. So sánh hiệu năng quét dữ liệu (`DataScannedInBytes`)

| Truy vấn | Bảng JSON (`processed/`) | Bảng Parquet (`curated/`) | Mức giảm dung lượng quét |
|---|---|---|---|
| Tổng hợp `thoi_tiet` | `697,487 bytes` (`1,302 ms`) | `32,293 bytes` (`1,003 ms`) | **Giảm 95.37%** |
| Tổng hợp `chat_luong_khong_khi` | `679,534 bytes` (`980 ms`) | `31,383 bytes` (`937 ms`) | **Giảm 95.38%** |
| Lọc mốc AQI cao | — | `7,228 bytes` (`1,038 ms`) | Chỉ đọc các cột cần thiết |
