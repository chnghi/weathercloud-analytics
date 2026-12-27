# Báo cáo Phân tích Dữ liệu Chuyên sâu & Thiết kế Benchmark Athena (Tuần 4 — Phiên 8D)

## 1. Mục tiêu, Phạm vi & Provenance Dữ liệu
- **Mục tiêu:** Phân tích định lượng toàn bộ dữ liệu thực tế của WeatherCloud Analytics (thời tiết, chất lượng không khí, tương quan, bất thường, so sánh 3 nguồn API) và chuẩn bị thiết kế thực nghiệm Benchmark Athena (JSON Hive vs JSON Partition Projection vs Parquet Partition Projection).
- **Snapshot nghiên cứu cố định:** Trích xuất từ `dashboard/data/latest.json` (xuất chỉ đọc từ S3 `weathercloud-analytics-hcm-20261210` lúc `2026-12-27T11:28:23Z` / `18:28 UTC+7`, `165` S3 objects, phạm vi `2026-11-09T00:00:00Z` → `2026-12-27T11:22:05Z`, `33` ngày có dữ liệu).
  - **Tổng bản ghi hợp lệ:** **`2.872`** (`1.461` thời tiết + `1.411` không khí), **`2.872` Record ID duy nhất** (`0` trùng lặp), **`96` quarantine** (`24` bản ghi/luồng).
  - **SHA-256 & Manifest:** Lưu tại [snapshot_manifest.json](analytics/manifests/snapshot_manifest.json) (`SHA-256 latest.json`: `440dfef1ed30e486543ba56b9e2d5ba020e734e128d103dcb48b1e4e2aef689e`).
  - **Lưu ý Provenance:** Dữ liệu gồm `2.832` bản ghi lịch sử 30 ngày (backfill) và `40` bản ghi realtime từ các lần chạy kiểm thử; **không** diễn giải dữ liệu lịch sử là kết quả pipeline chạy liên tục 30 ngày, và dữ liệu đến từ API công cộng chứ không phải trạm quan trắc đối chứng mặt đất.

---

## 2. Kết quả Benchmark Athena Thực tế trên AWS (`weathercloud_benchmark`)
- **Môi trường & Thiết lập:** Chạy trực tiếp trên AWS Athena (`us-east-1`, WorkGroup `weathercloud-workgroup`, `BytesScannedCutoffPerQuery = 100 MB`, tắt `QueryResultReuse`). Mã thực thi hợp nhất trong [benchmark_athena.py](../scripts/benchmark_athena.py) (`--execute-live`).
- **Kiểm chứng Data Parity Toàn diện (`100%` khớp từng dòng trên cả 3 bảng A/B/C — [athena_parity_verification.json](analytics/results/athena_parity_verification.json)):**
  - *Kiểm tra tổng hợp:* `COUNT(*) = 1.411`, `COUNT(DISTINCT id_ban_ghi) = 1.411`, `SUM(pm2_5) = 28.345,09` trên cả `A` (`a1a17d3f-6097-4d03-83c1-12d084e4b6b0`), `B` (`02b344e6-111f-4d24-8802-baad7ce912fa`), `C` (`e656190c-b20e-492b-8a81-c20778a1643c`).
  - *Đối chiếu từng dòng (`1.411` bản ghi):* `A` (`dc58c9d2-2761-49e2-b484-8a23ea194151`), `B` (`1d6438d9-6934-4e61-a3a5-65603f05442f`), `C` (`c8da84aa-a13b-4e1e-acac-c5f4531f5b88`): `0` missing IDs, `0` extra IDs, `max |Δ PM2.5| = 0,0`, `max |Δ PM10| = 0,0`, khớp `100%` `nguon`, `thoi_gian_utc`, `tieu_chuan_aqi`, `aqi`, `nam/thang/ngay`, và khớp từng dòng kết quả Q1 (`16` dòng) & Q2 (`2` dòng).
- **Làm rõ Workload:** Cả **Q1** ([q1_time_range_air_quality.sql](analytics/sql/q1_time_range_air_quality.sql) — chất lượng không khí phân vùng `2026-12-01`–`08`) và **Q2** ([q2_air_quality_agg.sql](analytics/sql/q2_air_quality_agg.sql) — tổng hợp tháng `11–12/2026`) đều truy vấn trên bảng **chất lượng không khí** (`*_khong_khi`), không phải bảng thời tiết.
- **Tổng hợp 18 lượt đo (`3` phương án × `2` workload × `3` lần luân phiên, `18/18 SUCCEEDED`, `0` lỗi, [athena_benchmark_summary.json](analytics/results/athena_benchmark_summary.json)):**

| Workload & Phương án | Median Bytes Quét | Giảm Bytes vs A (%) | Median Engine (ms) | Cải thiện Engine vs A (%) | Median Total (ms) |
|---|---:|---:|---:|---:|---:|
| **Q1 (`2026-12-01`–`08`) — A: JSON Hive** | `187.234 B` | `0,00%` | `771 ms` | `0,00%` | `964 ms` |
| **Q1 — B: JSON Projection** | `187.234 B` | `0,00%` | **`495 ms`** | **`+35,80%`** | **`649 ms`** |
| **Q1 — C: Parquet Projection** | **`6.015 B`** | **`+96,79%`** | `576 ms` | `+25,29%` | `737 ms` |
| **Q2 (`2026-11`–`12` Agg) — A: JSON Hive** | `687.813 B` | `0,00%` | `868 ms` | `0,00%` | `1.021 ms` |
| **Q2 — B: JSON Projection** | `687.813 B` | `0,00%` | **`651 ms`** | **`+25,00%`** | **`797 ms`** |
| **Q2 — C: Parquet Projection** | **`32.422 B`** | **`+95,29%`** | `745 ms` | `+14,17%` | `959 ms` |

- **Phân tích định lượng & Giới hạn:**
  - **Parquet + Column Pruning (C)** giảm **`+96,79%`** (Q1) và **`+95,29%`** (Q2) dung lượng byte phải quét so với JSON Hive (A).
  - **JSON Projection (B)** không làm giảm byte quét (`0,00%`) vì đọc cùng tệp JSONL, nhưng loại bỏ độ trễ tra cứu Glue Data Catalog nên đạt thời gian engine nhanh nhất trong đợt đo này (`+35,80%` Q1, `+25,00%` Q2; cỡ mẫu `n = 3` lượt/nhóm, không suy rộng cho mọi quy mô).
  - **Chi phí thực nghiệm (tất cả thao tác):** `4` DDL + `1` `MSCK REPAIR` (`$0` phí Athena) + `6` SELECT parity + `18` SELECT benchmark = **`24` SELECTs** (cùng `1` lệnh PowerShell lỗi cú pháp trước khi gọi AWS = `$0`). Mọi truy vấn đều dưới mức tối thiểu `10 MB/query` (`$5/TB`): theo đơn giá `10 MiB / 1 TiB` ≈ **`~$0,00114 USD`** (hoặc `24 × 10 MB / 1 TB` = `$0,00120 USD`; `21` SELECT đầu là `$0,00105 USD` — **không** phải hóa đơn AWS chính thức). Do sàn `10 MB/query`, giảm `95–97%` byte quét **chưa** làm giảm hóa đơn thực tế ở quy mô nhỏ hiện tại.
- Dữ liệu từng lượt (`QueryExecutionId`): [athena_benchmark_raw.json](analytics/results/athena_benchmark_raw.json) & [athena_benchmark_runs.csv](analytics/results/athena_benchmark_runs.csv).
- **Mở Dashboard kèm mục Analytics & Benchmark:** Chạy `python -m http.server 8080` tại thư mục gốc repository và truy cập `http://localhost:8080/dashboard/`.

---

## 3. Thống kê Thời tiết & Chất lượng Không khí (Tách biệt Thang AQI)

Nguồn dữ liệu: [analytics_summary.json](analytics/results/analytics_summary.json) & [diurnal_cycle_vn.csv](analytics/results/diurnal_cycle_vn.csv).

| Nguồn & Chỉ tiêu | Count (Missing) | Min | Q1 | Median | Mean | Q3 | P95 | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Open-Meteo — Nhiệt độ (`°C`)** | `730` (`0`) | `24,3` | `26,6` | `28,2` | `28,88` | `31,3` | `33,8` | `34,9` |
| **Visual Crossing — Nhiệt độ (`°C`)** | `731` (`0`) | `24,0` | `27,0` | `28,9` | `29,54` | `32,0` | `34,0` | `36,0` |
| **Open-Meteo — Độ ẩm (`%`)** | `730` (`0`) | `40,0` | `61,0` | `79,0` | `74,95` | `88,0` | `96,0` | `99,0` |
| **Open-Meteo — Tốc độ gió (`km/h`)** | `730` (`0`) | `0,5` | `4,0` | `5,5` | `5,86` | `7,4` | `10,7` | `17,4` |
| **Open-Meteo — PM2.5 (`µg/m³`)** | `730` (`0`) | `7,0` | `15,5` | `23,3` | `26,40` | `31,65` | `55,29` | `105,7` |
| **OpenWeather — PM2.5 (`µg/m³`)** | `681` (`0`) | `1,78` | `5,38` | `10,07` | `13,32` | `17,29` | `33,94` | `86,88` |
| **Open-Meteo — European AQI (`0–500`)** | `730` (`0`) | `26,0` | `45,0` | `50,0` | `53,40` | `61,0` | `78,0` | `105,0` |
| **OpenWeather — AQI (`1–5`)** | `681` (`0`) | `1,0` | `1,0` | `2,0` | `1,91` | `2,0` | `3,0` | `5,0` |

- **Ngưỡng cảnh báo đồ án (tách riêng thang AQI):** Open-Meteo (`>= 80` European AQI) có **`3,97%`** số bản ghi vượt ngưỡng; OpenWeather (`>= 4` thang 1–5) có **`0,88%`** số bản ghi vượt ngưỡng. Tuyệt đối **không** tính trung bình hay gộp 2 thang đo này.
- **Bất thường IQR (giá trị cao hợp lệ về môi trường, không xóa):** `Open-Meteo` có ngưỡng trên `Q3 + 1.5×IQR = 55,88 µg/m³` (`max = 105,7`); `OpenWeather` có ngưỡng trên `35,16 µg/m³` (`max = 86,88`).

---

## 4. Phân tích Tương quan & So sánh Chất lượng Nguồn API

### 4.1. Tương quan Khí tượng – Bụi mịn (`Open-Meteo`, ghép theo giờ UTC, `n = 730`)
Nguồn: [correlation_results.json](analytics/results/correlation_results.json).
- `PM2.5 vs PM10`: Pearson **`+0,9962`**, Spearman **`+0,9933`** (tương quan thuận rất mạnh).
- `Độ ẩm vs PM2.5`: Pearson **`+0,3765`**, Spearman **`+0,3868`**.
- `Tốc độ gió vs PM2.5`: Pearson **`-0,3409`**, Spearman **`-0,4183`** (gió mạnh hơn đi kèm PM2.5 thấp hơn).
- `Nhiệt độ vs PM2.5`: Pearson **`-0,3067`**, Spearman **`-0,3130`**.
- `Lượng mưa vs PM2.5`: Pearson **`-0,1078`**, Spearman **`-0,1617`**.
- *Giới hạn:* Không suy diễn nhân quả; chuỗi thời gian theo giờ có tính tự tương quan.

### 4.2. So sánh Giữa Các Nguồn API (Cùng đơn vị, [api_comparison_results.json](analytics/results/api_comparison_results.json))
- **Thời tiết (`Open-Meteo` vs `Visual Crossing`, `n = 726`):** Nhiệt độ tương đồng cao (`MAE = 1,0623 °C`, `r = 0,8989`); Độ ẩm tương đồng khá (`MAE = 6,3517%`, `r = 0,8579`); Tốc độ gió (`MAE = 4,3371 km/h`, `r = 0,4560`) và Lượng mưa (`n = 720`, `r = 0,1708`) chênh lệch nhiều hơn.
- **Không khí (`Open-Meteo` vs `OpenWeather`, `n = 681`):** `PM2.5` có `MAE = 15,1491 µg/m³`, `Mean Diff = +12,6809 µg/m³`, `Spearman = 0,4855`; `PM10` có `MAE = 13,6345 µg/m³`, `Spearman = 0,5774`. *(Chỉ phản ánh chênh lệch mô hình giữa hai API, không kết luận nguồn nào chính xác hơn khi thiếu trạm chuẩn.)*

---

## 5. Biểu đồ & Minh chứng Mới
- **5 biểu đồ SVG độ tương phản cao:** [01](analytics/charts/01-records-by-source-and-quality.svg), [02](analytics/charts/02-diurnal-temp-pm25-vn.svg), [03](analytics/charts/03-correlation-summary.svg), [04](analytics/charts/04-api-source-comparison.svg), [05](analytics/charts/05-pm25-distribution-by-source.svg).
- **6 ảnh minh chứng mới bổ sung vào `evidence/week-04/github-public/` (`41`–`46`, tổng Tuần 4 = `46` ảnh):**
  - `41-ci-initial-failure.png` (Run `52128355128` thất bại tại Commit 08)
  - `42-ci-success.png` (Run `52129908637` thành công tại Commit 09)
  - `43-ci-actions-history.png` (Lịch sử workflow `#1` và `#2`)
  - `44-athena-benchmark-query-history.png` (Athena Recent queries hiển thị các `QueryExecutionId` benchmark & parity `Completed`)
  - `45-athena-benchmark-workgroup.png` (Cấu hình WorkGroup `weathercloud-workgroup`, Athena v3)
  - `46-athena-benchmark-tables.png` (Database `weathercloud_benchmark` với 3 bảng A/B/C)
