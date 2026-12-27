# Báo cáo Chi phí AWS, Kiểm kê S3 và Đánh giá Tối ưu Chi phí (Tuần 4 — Phiên 7)

## 1. Mục tiêu, Nguồn dữ liệu và Phạm vi Thống kê

- **Mục tiêu:** Tổng hợp chi phí thực tế tích lũy trên AWS Account `975049902909` (`us-east-1`), làm rõ kiểm kê S3 (bao gồm `142` noncurrent versions và `372` delete markers), xây dựng 3 kịch bản dự báo chi phí vận hành 30 ngày và đánh giá các biện pháp tối ưu đã triển khai.
- **Nguồn dữ liệu & Giải trình lệnh Cost Explorer:**
  - Số liệu **`$0,3508 USD`** (`Estimated: true`, `UnblendedCost`, `USD`) cho giai đoạn `01/12/2026 – 27/12/2026` (`Start=2026-12-01, End=2026-12-28` exclusive) được xác nhận đồng nhất từ **AWS Cost Explorer Console** (ảnh `39`, `40`, hiển thị làm tròn `$0,35`) và **các truy vấn CLI `aws ce get-cost-and-usage` thành công**.
  - Lưu ý kỹ thuật: Lệnh kiểm tra `aws ce list-cost-allocation-tags` trả `AccessDeniedException` (exit code 1) do tài khoản AWS Academy Learner Lab là linked account không có quyền truy cập Cost Allocation Tags; các số liệu chi phí trong báo cáo đều lấy từ kết quả truy vấn `get-cost-and-usage` thành công và giao diện Console thực tế.
- **Phân biệt phạm vi & Các mốc chi phí:**
  - Vì Cost Allocation Tags không khả dụng, số liệu Cost Explorer phản ánh **chi phí toàn tài khoản** trong tháng `12/2026`, chưa thể tách tự động riêng cho dự án bằng tag.
  - Mốc Tuần 3 từng ghi nhận **`$0,0972 USD`**; mốc Phiên 7 ghi nhận **`$0,3508 USD`** (chênh lệch **`$0,2536 USD`**). Không mặc định phần chênh lệch này là chi phí riêng chính xác của Tuần 4 do dữ liệu là chi phí tích lũy toàn tài khoản và có độ trễ billing cuối ngày `27/12/2026`.
  - Tổng cộng các dịch vụ thành phần từ API (`$0,1512 + $0,1296 + $0,0400 + $0,0193 + $0,0099 + $0,0007 + $0,000015 + $0,000006`) bằng **`$0,350721 USD`**, chênh `~$0,000079 USD` so với tổng **`$0,3508 USD`** do làm tròn từng dịch vụ; báo cáo giữ nguyên số liệu gốc, không tự điều chỉnh để ép khớp tổng.

---

## 2. Chi phí Thực tế Tích lũy (`01/12/2026 – 27/12/2026`)

| Dịch vụ AWS | Chi phí thực tế (USD) | Tỷ trọng | Nguyên nhân phát sinh | Biện pháp tối ưu |
|---|---:|---:|---|---|
| **Amazon CloudWatch** | `$0,1512` | `43,11%` | 5 Alarms (`$0,10`/alarm/tháng), 8 Custom Metrics, Logs, Dashboard | Giữ retention 14 ngày; duy trì giám sát tối thiểu trong giai đoạn bảo vệ |
| **AWS Secrets Manager** | `$0,1296` | `36,94%` | Lưu giữ 1 Secret `weathercloud/api-keys` (`$0,40`/secret/tháng) | Tập trung 1 Secret JSON thay vì tạo nhiều Secret riêng lẻ |
| **AWS Cost Explorer** | `$0,0400` | `11,40%` | 4 lần gọi API `GetCostAndUsage` (`$0,01`/request) ở Tuần 2–3 | Ưu tiên xem trên Console, hạn chế gọi API lặp lại |
| **AWS Glue** | `$0,0193` | `5,51%` | Chạy Glue ETL Tuần 2 (2 DPUs); lần chạy Phiên 6B (`27/12`) chưa cập nhật hết vào billing | Chỉ chạy Glue ETL theo nhu cầu, không chạy mỗi giờ |
| **Amazon S3** | `$0,0099` | `2,83%` | Lưu trữ `422` objects (`4,23 MB`) + requests + `142` noncurrent versions | Bật 2 Lifecycle Rules 90 ngày → `STANDARD_IA` (`>128 KiB`) |
| **Amazon Athena** | `$0,0007` | `0,20%` | Các truy vấn phân tích Tuần 2 | Dùng Parquet + lọc partition (`nam/thang/ngay`) |
| **Amazon SQS** | `$0,000015` | `<0,01%` | 2 DLQ (`weathercloud-dlq`, `weathercloud-eventbridge-dlq`) | Chỉ nhận message khi có lỗi |
| **AWS KMS** | `$0,000006` | `<0,01%` | Gọi KMS mặc định cho mã hóa dịch vụ | Sử dụng AWS-managed key (`AES256`) thay vì CMK trả phí `$1/tháng` |
| **Lambda, Step Functions, CloudFormation, SNS** | `$0,0000` | `0,00%` | Nằm trong ngưỡng thấp / Free Tier ở quy mô kiểm thử | EventBridge đang `DISABLED` ngoài lúc đo SLA |

- **Ước tính chi phí nền giai đoạn nghỉ (`20–26/12/2026`):** Trung bình **`~$0,0290 USD/ngày`** (tính từ tổng chi phí 7 ngày nghỉ chia cho 7 ngày: `$0,029037/ngày` từ Cost Explorer Daily API, chủ yếu do Secrets Manager `$0,40/tháng` và 5 CloudWatch Alarms `$0,50/tháng`). Ngày `27/12` mới ghi nhận `$0,005511` do độ trễ billing, **chưa phản ánh** lần chạy Glue ETL `~$0,056` ở Phiên 6B (`326 DPUSeconds` reported by Glue Job Run / `458 DPUSeconds` billed estimate).

---

## 3. Rà soát S3 Inventory, `142` Noncurrent Versions và `372` Delete Markers

Đối chiếu giữa **Phiên 3** (`354` current, `18` noncurrent, `0` delete markers) và **Phiên 7** (`422` current, `142` noncurrent, `372` delete markers) bằng kiểm tra read-only `list_object_versions` trên bucket `weathercloud-analytics-hcm-20261210`:

| Prefix S3 | Current Objects | Current Bytes | Noncurrent Versions | Noncurrent Bytes | Delete Markers |
|---|---:|---:|---:|---:|---:|
| `raw/` | `52` | `540.712` | `0` | `0` | `0` |
| `processed/` | `160` | `1.394.501` | `16` | `7.758` | `0` |
| `curated/` | `142` | `836.890` | `124` | `791.332` | `372` |
| `quarantine/` | `5` | `71.054` | `0` | `0` | `0` |
| `athena-results/` | `60` | `53.107` | `0` | `0` | `0` |
| `code/` | `1` | `1.335.198` | `2` | `2.666.075` | `0` |
| `scripts/` | `1` | `2.067` | `0` | `0` | `0` |
| `(root)` | `1` | `0` | `0` | `0` | `0` |
| **Tổng cộng** | **`422`** | **`4.233.529`** | **`142`** | **`3.465.165`** | **`372`** |

**Kết quả phân tích nguyên nhân & bảo toàn dữ liệu:**
1. **Nguồn gốc `372` Delete Markers:** Toàn bộ `372/372` delete markers chỉ nằm trong `curated/` và đều phát sinh tại mốc **`2026-12-27 18:29` (UTC+7)** — trùng khớp chính xác với thời gian chạy Glue ETL Job Run `jr_ed1e7eb83c2e9626ed67dbb283a4cc62c9b1eb38b762dfffbc052b9913700972` (`18:26:03 – 18:30:00` UTC+7) ở Phiên 6B.
2. **Cơ chế kỹ thuật:** Script `scripts/glue/glue_etl_tong_hop.py` bật `spark.sql.sources.partitionOverwriteMode = dynamic` và ghi `mode("overwrite").partitionBy("nguon", "nam", "thang", "ngay").parquet(...)`. Khi ghi đè lại `124` phân vùng đã tạo từ lần chạy Tuần 2 (`17/12/2026`), Spark tạo file Parquet với **UUID mới** nên xóa `124` file `.parquet` cũ + `124` marker `/` + `124` marker `_$folder$` (`124 × 3 = 372` delete markers).
3. **Kiểm tra bảo toàn dữ liệu (`0` mất mát):**
   - Trong `curated/`, tổng cộng có `132` thư mục partition đều có file `.parquet` hiện hành (`124` partition được ghi đè lại + `8` partition mới từ `18–27/12`). **Số thư mục partition có delete marker nhưng thiếu file `.parquet` hiện hành: `0`**.
   - Spot-check các partition lịch sử (`2026-11-09` `open_meteo` thời tiết & không khí) và partition `2026-12-27` (`visual_crossing`, `openweather`) đều còn đầy đủ file `.parquet` hiện hành (`5.437–6.862` B).
   - `raw/` (`52` objects) và `processed/` (`160` objects) có **`0` delete markers**.
4. **Phân tích `142` Noncurrent Versions (`3.465.165` B ≈ `3,30 MiB`):**
   - `code/` (`2` versions, `2,67 MB`): Các bản `weathercloud-lambda.zip` cũ từ `17/12` và `19/12`.
   - `curated/` (`124` versions, `791.332` B): Các file `.parquet` cũ từ Tuần 2 được S3 Versioning giữ lại phía sau delete markers.
   - `processed/` (`16` versions, `7.758` B): Các file JSONL ghi đè idempotent trong ngày `17/12` và `19/12`.
   - **Tác động chi phí:** Ở mức `3,30 MiB` (`$0,023/GB-tháng` S3 Standard), chi phí lưu trữ noncurrent versions hiện tại `< $0,0001/tháng` (không đáng kể). Tuy nhiên, nếu vận hành dài hạn với nhiều lần chạy lại Glue ETL toàn phần, cần cân nhắc chính sách `NoncurrentVersionExpiration` hoặc chạy Glue incremental để tránh tích lũy.
   - *Phạm vi trung thực:* Kết luận bảo toàn dữ liệu dựa trên kiểm tra trực tiếp `0` partition `curated/` bị mất file hiện hành và `0` delete markers ở `raw/`/`processed/`, không suy diễn tuyệt đối chỉ từ việc bật Versioning.

---

## 4. Dự báo Chi phí Vận hành 30 Ngày (3 Kịch bản, Region `us-east-1`)

*Đơn giá tham chiếu chính thức AWS `us-east-1`:*
- **Lambda:** `$0,20 / 1 triệu requests` + `$0,0000166667 / GB-second` (Free Tier luôn có: `1M requests` + `400.000 GB-s/tháng`).
- **Step Functions Standard:** `$0,000025 / state transition` (Free Tier luôn có: `4.000 transitions/tháng`).
- **EventBridge Scheduled Rule (default bus):** Miễn phí (`$0`).
- **S3 Standard:** `$0,023 / GB-tháng` + `$0,005 / 1.000 PUT`.
- **Secrets Manager:** `$0,40 / secret / tháng` + `$0,05 / 10.000 API calls`.
- **CloudWatch:** Alarms `$0,10 / standard alarm / tháng` (Free Tier: `10 alarms`); Custom Metrics `$0,30 / metric / tháng` (Free Tier: `10 metrics`); Logs Ingestion `$0,50 / GB` + Archive `$0,03 / GB-tháng` (Free Tier: `5 GB`); Dashboard `$3,00 / dashboard / tháng` (Free Tier: `3 dashboards`).
- **Glue ETL:** `$0,44 / DPU-hour` (`2` DPUs G.1X = `$0,88/giờ`, không có Free Tier).
- **Athena:** `$5,00 / TB` dữ liệu quét (tối thiểu `10 MB / query`, không có Free Tier).
- **SQS / SNS:** SQS `$0,40 / 1M requests` (Free Tier `1M`); SNS Email `$2,00 / 100.000 notifications` (Free Tier `1.000`).

| Kịch bản | Giả định vận hành (30 ngày) | Chi phí Trước Free Tier (Ước tính/tháng) | Chi phí Sau Free Tier (Ước tính/tháng) | Ghi chú |
|---|---|---:|---:|---|
| **A. Tạm dừng pipeline (Hiện tại)** | `EventBridge DISABLED`, `0` execution tự động, giữ nguyên toàn bộ tài nguyên cố định (`1` Secret `$0,40`, `5` Alarms `$0,50`, `8` Custom Metrics `$2,40`, `1` Dashboard `$3,00`, S3/Logs `~$0,01`). | **`~$6,31/tháng`** *(Cố định `$6,31` + Biến đổi `$0`)* | **`~$0,40/tháng`** *(Chỉ Secrets Manager không có Free Tier thường xuyên; Alarms/Metrics/Dashboard nằm trong hạn mức Free Tier nếu tài khoản còn hạn mức)* | **Hiệu chỉnh Phiên 8:** Phiên 7 từng ước tính `$0,95–$1,05` do chưa cộng `8` Custom Metrics (`$2,40`) và `1` Dashboard (`$3,00`) vào chi phí cố định trước Free Tier; đã chuẩn hóa nhất quán với Kịch bản B. Mốc nền thực tế `20–26/12` (`~$0,0290/ngày` ≈ `$0,87/tháng`) phản ánh giai đoạn trước khi tạo Dashboard (`27/12`). |
| **B. Vận hành theo thiết kế** | Giữ nguyên cùng tập tài nguyên cố định (`$6,31` trước / `$0,40` sau Free Tier) + **`720` chu kỳ/tháng** (`24/ngày`): `2.160` Lambda calls (`256 MB`, ~`3s`/Lambda = `1.620 GB-s` → `$0,0274`), ~`5.760` SFN transitions (`$0,144`), `3.600` S3 PUTs + `50 MB` (`$0,019`), `720` Secrets calls (`$0,0036`), Glue `1` lần/tuần (`4 × $0,056 = $0,224`), Athena `30` queries (`$0,0015`). | **`~$6,73/tháng`** *(Cố định `$6,31` + Biến đổi `$0,42`)* | **`~$0,67/tháng`** *(Cố định `$0,40` + SFN vượt 4.000 transitions `$0,044` + Glue `$0,224` + Athena `$0,0015`)* | Không dùng thời lượng cả Step Functions (`~8,3s`) làm thời lượng từng Lambda; thời lượng mỗi Lambda ước tính ~`3s`. Free Tier không coi là vĩnh viễn trên mọi tài khoản Learner Lab. |
| **C. Mở rộng hệ thống** | Tăng từ `1` lên `10` thành phố, `5` nguồn API hoặc tần suất `15` phút/lần (`2.880` chu kỳ/tháng, `~28.800–144.000` bản ghi/tháng). | Chi phí biến đổi tăng tuyến tính theo chu kỳ và dimension (SFN `~$0,58+`, Custom Metrics theo dimension nếu tách từng thành phố, Glue cần incremental). | Cần bật **Glue Job Bookmark / Incremental**, gom file nhỏ trước khi `STANDARD_IA`, dùng DynamoDB/S3 batching thay vì `1` file/giờ/nguồn. | Chỉ đánh giá định hướng kiến trúc, không đặt số liệu đo thực tế giả định. |

---

## 5. Đánh giá các Biện pháp Tối ưu & Minh chứng Cost Explorer

| Biện pháp | Trạng thái | Phân tích hiệu quả & Giới hạn |
|---|---|---|
| **Tắt EventBridge `weathercloud-lich-thu-thap-60p`** | Đã triển khai & xác minh (`DISABLED`) | Ngăn phát sinh thêm `24` execution/ngày và `72` API calls/ngày ngoài lúc đo SLA; chi phí nền cố định (`~$0,029/ngày`) vẫn phát sinh khi giữ Secrets/Alarms. |
| **S3 Lifecycle 90 ngày (`raw/`, `processed/` → `STANDARD_IA`)** | Đã cấu hình, **chưa đủ 90 ngày để đo thực tế** | Hiện có **`2/52` objects** ở `raw/` (`365.543` B) và **`0/160` objects** ở `processed/` vượt `128 KiB`. Lưu ý `STANDARD_IA` tính phí tối thiểu 128 KB và 30 ngày lưu trữ nên không tự động tiết kiệm cho file nhỏ. |
| **CloudWatch Log Retention 14 ngày** | Đã triển khai & xác minh (`5/5` Log Groups) | Tránh tích lũy log vô thời hạn (`Never expire`). |
| **Glue ETL theo nhu cầu + Parquet + Partition** | Đã triển khai & xác minh | Tránh chạy `24` lần/ngày (`~$1,34/ngày`); Athena Q2–Q3 chỉ quét `627–840 B` trên phân vùng `ngay=27`. |
| **Serverless + Local Snapshot Dashboard** | Đã triển khai & xác minh | Không thuê EC2/RDS hay hosting công khai 24/7. |

**Minh chứng Cost Explorer (Tổng Tuần 4 = `40` ảnh `01`–`40`, giữ nguyên `01`–`38`):**
- [39-cost-explorer-total-cost.png](../evidence/week-04/github-public/39-cost-explorer-total-cost.png) — Tổng chi phí tháng `12/2026` (`$0,35` từ `2026-12-01` đến `2026-12-27`).
- [40-cost-explorer-service-breakdown.png](../evidence/week-04/github-public/40-cost-explorer-service-breakdown.png) — Phân bổ chi phí theo từng dịch vụ AWS (`CloudWatch $0,15`, `Secrets Manager $0,13`, `Cost Explorer $0,04`, `Glue $0,02`, `S3 $0,01`).
- *Lý do không bổ sung ảnh Daily Cost và Cost Allocation Tags:* Giao diện Cost Explorer Daily Granularity dropdown không phản hồi thao tác tự động ổn định và Cost Allocation Tags bị `AccessDeniedException` trên môi trường Learner Lab; không chụp ảnh trùng lặp để tăng số lượng.


---

## 6. Bổ sung Phiên 8F: Kịch bản Production có Forecasting & Ngân sách Kiểm thử 8F-B

- **Kịch bản D — Production có Dự báo Định kỳ (1 thành phố, chạy hằng ngày):** Kế thừa Kịch bản B (`~$6,73/tháng` trước / `~$0,67/tháng` sau Free Tier) + bổ sung `1` Lambda/EventBridge chạy dự báo hằng ngày (`30` lượt/tháng, `512 MB × 10s = 150 GB-s`, `~$0,0025/tháng`, nằm trong Free Tier Lambda) + `CloudFront/API Gateway` mức nhẹ (`~$0,10–$0,50/tháng` tùy lưu lượng) + `KMS CMK` (`$1,00/tháng` nếu thay thế `AES256`) + `AWS Budgets` (`2` budgets đầu miễn phí). *Lưu ý: Free Tier không được coi là cam kết vĩnh viễn cho mọi tài khoản.*
- **Tách biệt chi phí 8F-B (Không cộng chồng vào hóa đơn Cost Explorer `$0,3508`):**
  - Chi phí đã ghi nhận từ Cost Explorer (`01–27/12/2026`): **`$0,3508 USD`** (`Estimated`).
  - Chi phí ước tính Athena Benchmark (18 SELECTs Phiên 8D): `< $0,01 USD` (lần chạy `27/12` có độ trễ billing).
  - Chi phí ước tính các bài live test Phiên 8F-B (`EventBridge Delivery DLQ`, `Live Idempotency`, `S3 Versioning Recovery`, `1` lần `Cost Explorer` cuối kỳ): **`<= $0,02 USD`** (ngân sách lập kế hoạch tối đa `<= $0,10 USD`).
