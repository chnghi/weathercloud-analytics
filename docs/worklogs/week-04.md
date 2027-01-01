# Nhật ký công việc Tuần 4 (25/12/2026 – 01/01/2027)

- **Dự án:** WeatherCloud Analytics (`Weather/Air-quality Data Collection and Analysis System`)
- **Sinh viên thực hiện:** Châu Hữu Nghị (MSSV: `24110036`) — **Trưởng nhóm**
- **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng
- **Nhánh phát triển:** `develop` — Baseline kỹ thuật đã push: `3a78478139d409852ae77740beba0b722e2d4170` (Commit 14 của Tuần 4, tổng `51` commits)
- **Nguyên tắc ghi nhận:**
  - Giữ nguyên style nhất quán với [week-03.md](week-03.md).
  - Phân biệt rõ **khung thời gian làm việc**, **thời gian sinh viên chủ động thực hiện** và **thời gian AI thực thi / khoảng chuyển tiếp chờ tác vụ**.
  - Không cộng trùng các phiên chạy song song (ví dụ theo dõi SLA `14:15–16:15` song song với Phiên 6A `15:28–15:44`).
  - Tổng sau khi trừ nghỉ là **`21 giờ 08 phút` (tạm tính)** — không mặc định toàn bộ đều là giờ thao tác thủ công của sinh viên nếu còn khoảng chuyển tiếp/chờ AI.

## 1. Bảng nhật ký chi tiết ngày 27/12/2026 (`UTC+7`)

| Khung giờ UTC+7 | Thời lượng khung | Phân loại | Công việc thực hiện | Kết quả đối chiếu / Minh chứng |
|---|---:|---|---|---|
| `08:00–12:30` | `4 giờ 30 phút` | SV nghiên cứu | Nghiên cứu tài liệu AWS, rà soát nhận xét GVHD Tuần 3, thiết kế Pipeline Health Dashboard, S3 Lifecycle, SLA và phương án tối ưu toàn hệ thống | Chốt phạm vi và kế hoạch triển khai Tuần 4 |
| `12:30–13:30` | `1 giờ 00 phút` | SV + AI | Rà soát nền tảng Tuần 1–3, kiểm kê AWS, triển khai Pipeline Health Dashboard bằng CloudFormation | Dashboard hoạt động, kiểm chứng execution `12:52`, Commit `5f00418`, ảnh `01`–`05` |
| `13:30–13:37` | `7 phút` | SV + AI | Triển khai S3 Lifecycle 90 ngày cho `raw/` và `processed/`, kiểm tra Versioning và bảo mật S3 | `2` Lifecycle Rules `Enabled`, `74/74` pytest PASS |
| `13:37–14:14` | `37 phút` | Chuyển tiếp / Nghiệm thu | Khoảng chuyển tiếp, nghiệm thu S3 Lifecycle, đối chiếu Git và chuẩn bị kiểm chứng SLA | Commit `38f4d14` (`13:54:50`) — cần đối chiếu phần nghỉ/chờ |
| `14:14–15:28` | `1 giờ 14 phút` | Theo dõi SLA + SV + AI | Bắt đầu kiểm chứng SLA, theo dõi chu kỳ EventBridge `14:15` và `15:15`, hoàn thiện Weather Dashboard | Commit `826fb7e` (`14:39:11`), 2 chu kỳ đầu `SUCCEEDED` |
| `15:28–15:44` | `16 phút` | SV + AI *(song song SLA)* | Phiên 6A: Kiểm thử tổng thể, rà soát bảo mật, IaC, tái lập môi trường sạch và thu thập minh chứng | Hoàn thiện kiểm định tổng thể *(không cộng trùng với khoảng SLA)* |
| `15:44–17:06` | `1 giờ 22 phút` | Theo dõi SLA + SV | Theo dõi chu kỳ SLA thứ ba (`16:15`), đối chiếu 3 chu kỳ, tắt EventBridge lúc `17:06` | SLA `3/3` chu kỳ, EventBridge `DISABLED`, Commit `022d372` (`17:00:02`) |
| `17:06–18:24` | `1 giờ 18 phút` | Chuyển tiếp / Tổng hợp | Tổng hợp SLA (`d068b81` lúc `18:19:19`), chụp ảnh `21`–`26` và chuẩn bị kiểm thử tích hợp cuối kỳ | `docs/week4-sla-report.md`, `docs/metrics/week4-sla-results.json` |
| `18:24–18:43` | `19 phút` | SV + AI | Phiên 6B: Kiểm thử E2E AWS (`e2e-week4-20261227-1825`), Glue ETL, Athena, kiểm tra chất lượng dữ liệu, cập nhật snapshot Dashboard | `2.872` bản ghi hợp lệ, `89/89` pytest PASS |
| `18:43–20:27` | `1 giờ 44 phút` | Chuyển tiếp / Phiên 7 / Nghỉ | Nghiệm thu 6B (`04ec276` lúc `19:48:02`), Phiên 7 tối ưu chi phí & kiến trúc (`8aedd3a` lúc `20:22:10`), chuyển tiếp sang 8A | `docs/week4-cost-optimization-report.md`, `docs/cleanup-guide.md`, ảnh `27`–`40` |
| `20:27–20:34` | `7 phút` | SV + AI | Phiên 8A: Đánh giá rubric, nâng cao coverage và chất lượng kỹ thuật | `97/97` pytest PASS |
| `20:34–21:48` | `1 giờ 14 phút` | Chuyển tiếp / SV kiểm tra | Kiểm tra kết quả và chuyển tiếp sang Phiên 8B | Đối chiếu phần SV chủ động kiểm tra và nghỉ |
| `21:48–21:58` | `10 phút` | SV + AI | Phiên 8B: Hoàn thiện GitHub Actions, hướng dẫn tái triển khai, thiết kế IAM Least Privilege | `101/101` pytest PASS |
| `22:04–22:09` | `5 phút` | SV + AI | Phiên 8C: Maximum Quality Audit, bảo mật, responsive Dashboard, S3 Recovery Runbook | `103/103` pytest PASS |
| `22:12–22:16` | `4 phút` | SV + AI | Tạo và push Commit 08 (`fe44b4e`), kiểm tra GitHub Actions, phân tích lỗi import module | Xác định nguyên nhân CI fail |
| `22:16–22:19` | `3 phút` | SV + AI | Khắc phục cách gọi `python -m pytest`, kiểm tra coverage artifact trên clean clone | Local PASS |
| `22:20–22:29` | `9 phút` | SV + AI | Tạo & push Commit 09 (`4c7a468`), xác minh GitHub Actions | CI PASS, có coverage artifact |
| `22:35–22:39` | `4 phút` | SV + AI | Phiên 8D: Phân tích dữ liệu ngoại tuyến, chất lượng, tương quan, so sánh nguồn API | Kết quả phân tích ban đầu |
| `22:53–23:00` | `7 phút` | SV + AI | Live Athena Benchmark (JSON Hive, JSON Projection, Parquet Projection) | `18/18` lượt benchmark thành công |
| `23:02–23:09` | `7 phút` | SV + AI | Kiểm chứng full row-by-row Data Parity, đối chiếu Q1/Q2 và hồi quy | `1.411/1.411` bản ghi đồng nhất A/B/C |
| `23:13–23:18` | `5 phút` | SV + AI | Nghiệm thu Phiên 8D, bổ sung ảnh Athena, bảo toàn AWS | `112/112` pytest PASS, `46` ảnh |
| `23:20–23:25` | `5 phút` | SV + AI | Tạo và push Commit 10 (`43ce128`), kiểm tra GitHub Actions | CI PASS |
| `Sau 23:25` | *Tiếp sang 28/12* | SV + AI | Phiên 8E: Dữ liệu dự báo, 5 mô hình, Rolling-Origin Backtest, Leakage Audit | Tiếp tục sang ngày `28/12` |

## 2. Bảng nhật ký chi tiết ngày 28/12/2026 (`UTC+7`)

| Khung giờ UTC+7 | Thời lượng khung | Phân loại | Công việc thực hiện | Kết quả đối chiếu / Minh chứng |
|---|---:|---|---|---|
| `00:00–00:09` | `9 phút` | SV + AI | Tiếp nối Phiên 8E, hoàn thiện kết quả dự báo PM2.5, PM10, AQI, cập nhật Dashboard và báo cáo | `720` giờ, `5` mô hình, `540/540` Leakage Audit |
| `00:09–00:11` | `2 phút` | SV + AI | Nghiệm thu forecasting, rà soát manifest, tạo Commit 11 (`7596a32`) | `121/121` pytest PASS local |
| `00:14–00:18` | `4 phút` | SV + AI | Push Commit 11, kiểm tra GitHub Actions, phân tích lỗi phụ thuộc `latest.json` | Xác định nguyên nhân CI fail |
| `00:18–00:23` | `5 phút` | SV + AI | Sửa 2 test forecasting bằng synthetic fixture và kiểm chứng clean clone | Bỏ phụ thuộc snapshot cục bộ |
| `00:24–00:25` | `1 phút` | SV + AI | Nghiệm thu và tạo Commit 12 (`33cc443`) | `121/121` pytest PASS |
| `00:26–00:29` | `3 phút` | SV + AI | Push Commit 12, phân tích lỗi SHA-256 CRLF/LF | Xác định lỗi đa nền tảng |
| `00:30–00:43` | `13 phút` | SV + AI | Chuẩn hóa LF, thêm `.gitattributes`, tái tạo checksum, kiểm thử 2 chế độ Git checkout | `122/122` pytest PASS, `13/13` checksum |
| `00:46–00:47` | `1 phút` | SV + AI | Nghiệm thu và tạo Commit 13 (`696b012`) | Git blob SHA-256 khớp manifest |
| `00:47–00:50` | `3 phút` | SV + AI | Push Commit 13, xác minh GitHub Actions trên Linux | Run `52147462693` PASS |
| `00:56–01:13` | `17 phút` | SV + AI | Phiên 8F-A: Kiểm kê AWS, kiến trúc Production, 11 ADRs, Well-Architected 6 trụ cột, Cleanup Dry-Run | `127/127` pytest PASS |
| `01:17–01:30` | `13 phút` | SV + AI | Phiên 8F-B: Live EventBridge Delivery DLQ, Idempotency, S3 Versioning Recovery, Cost Explorer, cleanup test | `3` bài test thực tế PASS, Cost `$0,350774` |
| `01:33–01:34` | `1 phút` | SV + AI | Nghiệm thu và tạo Commit 14 (`3a78478`) | Hoàn thiện toàn bộ khối kỹ thuật |
| `01:34–01:38` | `4 phút` | SV + AI | Push Commit 14, kiểm tra GitHub Actions | Run `52153315591` PASS (`127/127` pytest) |
| `17:00–20:00` | `3 giờ 00 phút` | SV kiểm duyệt | Kiểm tra báo cáo cuối kỳ, kiểm duyệt video demo, yêu cầu chỉnh sửa nội dung, thao tác chuột, tốc độ nhập liệu và hiển thị | Chốt yêu cầu quay bản cuối V4 |

## 3. Ngày 31/12/2026 – 01/01/2027 (`UTC+7`)

| Ngày | Khung giờ UTC+7 | Thời lượng xác nhận | Phân loại | Công việc thực hiện |
|---|---|---:|---|---|
| `31/12/2026` | `22:30–24:00` | `1 giờ 30 phút` | SV trực tiếp | Chuẩn bị kịch bản lời thuyết minh, luyện đọc, thu âm và kiểm tra nội dung |
| `01/01/2027` | `00:00–00:30` | `30 phút` | SV trực tiếp | Hoàn thiện lời thuyết minh, kiểm tra video demo (`WeatherCloud_Analytics_Final.mp4`) |

> Sinh viên xác nhận tổng thời gian buổi này là **`2 giờ 00 phút`**. Không tự thêm giờ upload Google Drive hoặc giờ hoàn thiện hồ sơ Phiên 9C/9D khi chưa có xác nhận cụ thể.

## 4. Tổng hợp thời lượng Tuần 4

| Hạng mục | Thời lượng |
|---|---:|
| Nghiên cứu tài liệu (`27/12`, `08:00–12:30`) | `4 giờ 30 phút` |
| Khung triển khai và nghiệm thu kỹ thuật (`12:30` ngày `27/12` → `01:38` ngày `28/12`, không cộng trùng) | `13 giờ 08 phút` |
| Kiểm tra báo cáo và kiểm duyệt video (`28/12`, `17:00–20:00`) | `3 giờ 00 phút` |
| Chuẩn bị thuyết minh, thu âm và kiểm tra video (`31/12–01/01`) | `2 giờ 00 phút` |
| **Tổng khung thời gian** | **`22 giờ 38 phút`** |
| **Thời gian nghỉ ước tính** *(SV xác nhận `60–90` phút, chọn mức thận trọng)* | **`−1 giờ 30 phút`** |
| **Tổng sau khi trừ nghỉ (tạm tính)** | **`21 giờ 08 phút`** |

### Lưu ý minh bạch
- Ba khung thời gian riêng do sinh viên trực tiếp xác nhận (`27/12 08:00–12:30` = `4h 30m`, `28/12 17:00–20:00` = `3h 00m`, `31/12–01/01` = `2h 00m`) có tổng cộng **`9 giờ 30 phút`** trước khi phân bổ thời gian nghỉ.
- Con số **`21 giờ 08 phút`** là **tổng khung thời gian sau khi trừ nghỉ ước tính (`1h 30m`)**; các khoảng chuyển tiếp và thời gian AI tự thực thi tác vụ (nền/chờ SLA/quay màn hình) được tách bạch rõ trong bảng trên, không mặc định toàn bộ đều là thời gian thao tác thủ công của sinh viên.
- Không tự cộng thêm thời gian quay V4 ngày `29/12`, upload Drive hoặc hoàn thiện Phiên 9C/9D khi chưa có xác nhận cụ thể của sinh viên.
