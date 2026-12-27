# Báo cáo Kiểm thử Tích hợp End-to-End Thực tế trên AWS (Tuần 4 — Phiên 6B)

## 1. Mục tiêu, Môi trường và Phạm vi Kiểm thử

- **Mục tiêu:** Kiểm chứng toàn trình End-to-End từ thu thập 3 nguồn API → Step Functions → S3 (`raw/` → `processed/`) → AWS Glue ETL (`curated/` Parquet) → Amazon Athena → Weather & Air Quality Dashboard → CloudWatch, SQS DLQ, SNS.
- **Môi trường:** AWS Academy Learner Lab (Account `975049902909`, Region `us-east-1`, profile `learnerlab`).
- **Phạm vi:** Chạy 1 execution thủ công `e2e-week4-20261227-1825` (tách biệt hoàn toàn khỏi 3 chu kỳ SLA tự động đã nghiệm thu ở Phiên 5), 1 Glue Job Run `weathercloud-etl-tong-hop`, các truy vấn Athena trên `weathercloud-workgroup` (`weathercloud_db`) giới hạn trong phân vùng `nam='2026' AND thang='12' AND ngay='27'` và xuất lại snapshot Dashboard.

---

## 2. Kết quả Step Functions End-to-End

- **Execution Name:** `e2e-week4-20261227-1825` | **Input:** `{"loai_kiem_thu": "e2e_tuan4"}` (execution thủ công, không giả lập `aws.events` và không tính vào 3 chu kỳ SLA tự động Phiên 5).
- **Thời gian (UTC+7):** `18:25:19.469` → `18:25:27.813` ngày `27/12/2026` (**Duration: `8,344` giây**).
- **Trạng thái:** `SUCCEEDED` | **Output:** `{"trang_thai": "thanh_cong_toan_phan", "so_canh_bao": 1, "chi_tiet": ["AQI_CAO_openweather"]}`.
- **Kết quả từng bước:**
  1. `ThuThapDuLieuAPI`: `3/3` nguồn API (`open_meteo`, `openweather`, `visual_crossing`), tạo `4` tệp `raw/.../112521.json`, `0` lỗi (`cac_loi: []`).
  2. `ChuanHoaVaKiemTraChatLuong`: `tong_so: 4`, `hop_le: 4`, `quarantine: 0`, `trung_lap: 0`, `ty_le_loi: 0.0`.
  3. `GiamSatVaCanhBaoAQI`: `thanh_cong_toan_phan`, ghi nhận `AQI_CAO_openweather` (`aqi=5.0`).

---

## 3. Đối chiếu S3 (`raw/` → `processed/`) & Idempotency

4 object `processed/` phát sinh tại `nam=2026/thang=12/ngay=27/` (giờ `11` UTC; riêng Visual Crossing giờ `10` UTC):
- `processed/thoi_tiet/nguon=open_meteo/.../thoi_tiet_20261227_11.jsonl`: `open_meteo_thoi_tiet_20261227T111500Z` (`28.9°C`, `49.0%`, `0.0 mm`, `15.4 km/h`).
- `processed/thoi_tiet/nguon=visual_crossing/.../thoi_tiet_20261227_10.jsonl`: `visual_crossing_thoi_tiet_20261227T103000Z` (`31.0°C`, `45.9%`, `null mm`, `14.8 km/h`).
- `processed/chat_luong_khong_khi/nguon=open_meteo/.../khong_khi_20261227_11.jsonl`: `open_meteo_khong_khi_20261227T110000Z` (`aqi=43.0`, `european_aqi`, `PM2.5=20.0`, `PM10=20.7 ug/m3`).
- `processed/chat_luong_khong_khi/nguon=openweather/.../khong_khi_20261227_11.jsonl`: `openweather_khong_khi_20261227T112205Z` (`aqi=5.0`, `openweather_1_5`, `PM2.5=86.88`, `PM10=94.19 ug/m3`).
- **Phạm vi kiểm chứng Idempotency:** Được kiểm chứng qua unit test (`test_tuan4_e2e_01` trong [test_tuan4_tich_hop_aws.py](../tests/test_tuan4_tich_hop_aws.py)) kết hợp rà soát logic khử trùng `Window.partitionBy("id_ban_ghi")` trong Glue ETL; **chưa thực hiện replay trực tiếp raw input trên AWS** trong Phiên 6B để bảo toàn dữ liệu vận hành.

---

## 4. Kết quả AWS Glue ETL (`weathercloud-etl-tong-hop`)

- **Job Run ID:** `jr_ed1e7eb83c2e9626ed67dbb283a4cc62c9b1eb38b762dfffbc052b9913700972` | **Trạng thái:** `SUCCEEDED`.
- **Cấu hình:** Glue `4.0`, `G.1X`, `2` workers; chế độ `spark.sql.sources.partitionOverwriteMode = dynamic`, chỉ ghi đè các partition có trong dữ liệu `processed/`, bảo toàn toàn bộ phân vùng lịch sử.
- **Thời gian & Tài nguyên:**
  - `StartedOn`: `2026-12-27T18:26:03.089+07:00` → `CompletedOn`: `2026-12-27T18:30:00.701+07:00` (tổng thời gian chờ thực tế ~`237,612s`, gồm khởi tạo).
  - `ExecutionTime` (Glue báo cáo xử lý): **`229` giây** | `DPUSeconds`: **`458,0`**.
- **Đầu ra `curated/` (`nam=2026/thang=12/ngay=27/*.snappy.parquet`):** Đủ 4 phân vùng Parquet (`5.468 B`, `5.437 B`, `5.936 B`, `6.034 B`).

---

## 5. Kết quả Amazon Athena (`weathercloud-workgroup`, `weathercloud_db`)

### 5.1. Cập nhật phân vùng (`MSCK REPAIR TABLE`)

Do phân vùng mới (`ngay=19`, `ngay=27`) được Lambda và Glue ETL tạo trực tiếp trên S3, cần chạy `MSCK REPAIR TABLE` để đồng bộ metadata vào Glue Data Catalog (`DataScannedInBytes = 0`, lệnh DDL không tính phí quét S3):

| Bảng | QueryExecutionId | Trạng thái | Kết quả (`DataScannedInBytes`) |
|---|---|---|---|
| `weathercloud_db.thoi_tiet` | `3c91d5b9-b405-4f8c-a791-718b06d8ca11` | `SUCCEEDED` | Thêm `ngay=19`, `ngay=27` cho 2 nguồn (`0 B`) |
| `weathercloud_db.chat_luong_khong_khi` | `77338afc-eaec-4d81-88d4-b9cefcfc05bc` | `SUCCEEDED` | Thêm `ngay=19`, `ngay=27` cho 2 nguồn (`0 B`) |
| `weathercloud_db.thoi_tiet_curated` | `ab1b9f37-ad7c-4670-9ce4-3c1f47f90182` | `SUCCEEDED` | Thêm `ngay=19`, `ngay=27` cho 2 nguồn (`0 B`) |
| `weathercloud_db.chat_luong_khong_khi_curated` | `1719f396-7fd0-4c0b-a015-d94218f6996f` | `SUCCEEDED` | Thêm `ngay=19`, `ngay=27` cho 2 nguồn (`0 B`) |

### 5.2. Các truy vấn phân tích & Kiểm chứng nhất quán (`nam='2026' AND thang='12' AND ngay='27'`)

| Truy vấn | QueryExecutionId | Dữ liệu quét | Thời gian | Kết quả thực tế |
|---|---|---|---|---|
| **Q1 — Thống kê bản ghi `curated/`** | `e314aeaf-286f-4881-8873-6f386ba23126` | `0 B` | `822 ms` | `thoi_tiet_curated`: `open_meteo=5`, `visual_crossing=5`; `chat_luong_khong_khi_curated`: `open_meteo=5`, `openweather=5` |
| **Q2 — Phân tích thời tiết** | `d0d47d57-1753-4dda-a11f-e073b8981a09` | `627 B` | `680 ms` | `open_meteo`: TB `31.26°C` (`28.9–32.1`), ẩm `44.4%`, gió `14.7 km/h` (`11:15:00Z`); `visual_crossing`: TB `31.6°C` (`30.0–33.0`), ẩm `45.6%`, gió `12.3 km/h` (`10:30:00Z`) |
| **Q3 — Phân tích AQI (tách thang)** | `62b6046c-55d7-43d6-a5b4-80f043882d1a` | `840 B` | `918 ms` | `open_meteo` (`european_aqi 0-500`): TB `65.6`, Max `77.0` (`11:00:00Z`); `openweather` (`openweather_1_5 1-5`): TB `5.0`, Max `5.0` (`11:22:05Z`) |
| **Q4 — Đếm & Mốc mới nhất** | `fa39d06e-3440-4c20-9e6c-847ed2c471e9` | `10.068 B` | `1.386 ms` | `thoi_tiet_processed=10 == thoi_tiet_curated=10` (`11:15:00Z`); `khong_khi_processed=10 == khong_khi_curated=10` (`11:22:05Z`) |
| **Q5 — Đối chiếu `id_ban_ghi` Thời tiết** | `11281a18-41a0-46ec-aec6-0d4675b22051` | `19.999 B` | `1.335 ms` | `proc_distinct=10`, `cur_distinct=10`, `missing_in_curated=0`, `extra_in_curated=0` |
| **Q6 — Đối chiếu `id_ban_ghi` Không khí** | `b06a30f4-ff92-435d-b356-8b5298a2206e` | `20.141 B` | `1.561 ms` | `proc_distinct=10`, `cur_distinct=10`, `missing_in_curated=0`, `extra_in_curated=0` |

**SQL thực tế đã chạy:**

```sql
-- Q1
SELECT 'thoi_tiet_curated' AS bang, nguon, ngay, COUNT(*) AS so_ban_ghi
FROM weathercloud_db.thoi_tiet_curated
WHERE nam='2026' AND thang='12' AND ngay='27'
GROUP BY nguon, ngay
UNION ALL
SELECT 'chat_luong_khong_khi_curated' AS bang, nguon, ngay, COUNT(*) AS so_ban_ghi
FROM weathercloud_db.chat_luong_khong_khi_curated
WHERE nam='2026' AND thang='12' AND ngay='27'
GROUP BY nguon, ngay
ORDER BY bang, nguon;

-- Q2
SELECT nguon, COUNT(*) AS so_ban_ghi,
       ROUND(AVG(nhiet_do_c), 2) AS nhiet_do_tb,
       MIN(nhiet_do_c) AS nhiet_do_min,
       MAX(nhiet_do_c) AS nhiet_do_max,
       ROUND(AVG(do_am_phan_tram), 1) AS do_am_tb,
       ROUND(AVG(toc_do_gio_kmh), 1) AS gio_tb,
       MAX(thoi_gian_utc) AS moc_moi_nhat_utc
FROM weathercloud_db.thoi_tiet_curated
WHERE nam='2026' AND thang='12' AND ngay='27'
GROUP BY nguon
ORDER BY nguon;

-- Q3
SELECT nguon, tieu_chuan_aqi, thang_aqi, COUNT(*) AS so_ban_ghi,
       ROUND(AVG(aqi), 2) AS aqi_tb, MAX(aqi) AS aqi_max,
       ROUND(AVG(pm2_5), 2) AS pm25_tb, ROUND(AVG(pm10), 2) AS pm10_tb,
       MAX(thoi_gian_utc) AS moc_moi_nhat_utc
FROM weathercloud_db.chat_luong_khong_khi_curated
WHERE nam='2026' AND thang='12' AND ngay='27'
GROUP BY nguon, tieu_chuan_aqi, thang_aqi
ORDER BY nguon;

-- Q5 & Q6 (kiểm chứng Record ID duy nhất giữa processed và curated ngày 27/12/2026)
WITH p AS (SELECT id_ban_ghi FROM weathercloud_db.thoi_tiet WHERE nam='2026' AND thang='12' AND ngay='27'),
     c AS (SELECT id_ban_ghi FROM weathercloud_db.thoi_tiet_curated WHERE nam='2026' AND thang='12' AND ngay='27')
SELECT 'thoi_tiet' AS loai,
       (SELECT COUNT(*) FROM p) AS proc_rows, (SELECT COUNT(DISTINCT id_ban_ghi) FROM p) AS proc_distinct,
       (SELECT COUNT(*) FROM c) AS cur_rows, (SELECT COUNT(DISTINCT id_ban_ghi) FROM c) AS cur_distinct,
       (SELECT COUNT(*) FROM (SELECT id_ban_ghi FROM p EXCEPT SELECT id_ban_ghi FROM c)) AS missing_in_curated,
       (SELECT COUNT(*) FROM (SELECT id_ban_ghi FROM c EXCEPT SELECT id_ban_ghi FROM p)) AS extra_in_curated;
```

*Giới hạn kiểm chứng:* Đối chiếu `Q4`–`Q6` xác minh đầy đủ số lượng, mốc thời gian và `id_ban_ghi` trong phân vùng ngày `27/12/2026` (chưa quét lại toàn bộ 30 ngày lịch sử).

---

## 6. Chi phí Ước tính Thao tác Kiểm thử Phiên 6B

- **Glue ETL:** `458,0 DPUSeconds / 3.600 × $0,44/DPU-hour ≈ $0,056 USD` (đơn giá AWS Glue `us-east-1`).
- **Amazon Athena:** 4 lệnh `MSCK REPAIR` + `Q1` quét `0 B` (không tính phí); 5 truy vấn có quét S3 (`Q2`, `Q3`, `Q4`, `Q5`, `Q6`) tổng quét `51.675 B` — áp dụng mức tối thiểu `10 MB/query` (`5 × 10 MB = 50 MB` tại `$5/TB`) → **`~$0,00025 USD`** (riêng `Q2`–`Q4` ban đầu là `~$0,00015 USD`).
- **Ghi chú:** Đây là **chi phí ước tính theo đơn giá công bố AWS**, phân biệt với số liệu hóa đơn thực tế trên Cost Explorer (sẽ tổng hợp toàn dự án ở Phiên 7).

---

## 7. Dashboard, Giám sát & Bảo toàn Tài nguyên

- **Weather & Air Quality Dashboard:** Xuất lại snapshot từ S3 (`scripts/xuat_dashboard_tu_aws.py`) — đọc **165 objects**, **1.461** bản ghi thời tiết + **1.411** bản ghi không khí = **2.872 bản ghi** (`generated_at: 2026-12-27T11:28:23Z`, quan sát gần nhất `18:22 27-12 Dữ liệu mới`). Spot-check 2 bản ghi mới nhất khớp với S3 (`open_meteo_thoi_tiet_20261227T111500Z`, `openweather_khong_khi_20261227T112205Z`); không trộn thang AQI. Dashboard đọc snapshot cục bộ `dashboard/data/latest.json` (được `.gitignore` bỏ qua, không phải streaming realtime), HTTP server thử nghiệm đã tắt.
- **CloudWatch / SQS / SNS / EventBridge:** `WeatherCloud-Pipeline-Dashboard` hiển thị điểm `11:25 UTC`; `weathercloud-dlq` giữ nguyên `1` message kiểm thử lỗi Tuần 3 (đây là nguyên nhân `weathercloud-dlq-co-loi` ở trạng thái `ALARM`), `weathercloud-eventbridge-dlq = 0`, 4 alarm còn lại `OK`; **EventBridge `weathercloud-lich-thu-thap-60p` giữ nguyên `DISABLED`**.
- **Bảo toàn tài nguyên:** Toàn bộ S3 (Versioning, Encryption, Block Public Access, 2 Lifecycle Rules), 3 Lambda, Step Functions, Secrets Manager (chỉ đọc metadata), 5 Log Groups (14 ngày), Glue, Athena và 2 Stack CloudFormation (`weathercloud-tuan3`, `weathercloud-tuan4`) đều được bảo toàn.

---

## 8. Kiểm thử tự động & Minh chứng (`27`–`38`)

- **Pytest:** **89/89 PASSED** (86 test cũ + 3 test mới trong [test_tuan4_tich_hop_aws.py](../tests/test_tuan4_tich_hop_aws.py)); `compileall`, `cfn-lint` (Tuần 2–4), `node --check`, `git diff --check`, `pip check`: exit `0`.
- **12 ảnh minh chứng mới (`evidence/week-04/github-public/`):**
  - [27-e2e-step-functions-success.png](../evidence/week-04/github-public/27-e2e-step-functions-success.png) (`305.479 B`, `18:26:27`)
  - [28-e2e-execution-output.png](../evidence/week-04/github-public/28-e2e-execution-output.png) (`288.061 B`, `18:26:47`)
  - [29-e2e-s3-processed-data.png](../evidence/week-04/github-public/29-e2e-s3-processed-data.png) (`398.344 B`, `18:27:10`)
  - [30-glue-etl-job-success.png](../evidence/week-04/github-public/30-glue-etl-job-success.png) (`455.604 B`, `18:34:36`)
  - [31-glue-curated-parquet.png](../evidence/week-04/github-public/31-glue-curated-parquet.png) (`332.469 B`, `18:35:08`)
  - [32-athena-record-counts.png](../evidence/week-04/github-public/32-athena-record-counts.png) (`423.365 B`, `18:36:33`)
  - [33-athena-weather-analysis.png](../evidence/week-04/github-public/33-athena-weather-analysis.png) (`416.657 B`, `18:37:58`)
  - [34-athena-air-quality-analysis.png](../evidence/week-04/github-public/34-athena-air-quality-analysis.png) (`413.668 B`, `18:38:24`)
  - [35-athena-data-consistency.png](../evidence/week-04/github-public/35-athena-data-consistency.png) (`490.418 B`, `18:38:49`)
  - [36-e2e-cloudwatch-metrics.png](../evidence/week-04/github-public/36-e2e-cloudwatch-metrics.png) (`321.417 B`, `18:39:31`)
  - [37-e2e-dashboard-updated.png](../evidence/week-04/github-public/37-e2e-dashboard-updated.png) (`523.237 B`, `18:33:53`)
  - [38-e2e-resource-final-status.png](../evidence/week-04/github-public/38-e2e-resource-final-status.png) (`391.262 B`, `18:40:03`)
