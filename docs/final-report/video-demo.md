# Hồ sơ Video Demo Cuối kỳ — WeatherCloud Analytics

- **Tên tệp nộp:** `WeatherCloud_Analytics_Final.mp4`
- **Liên kết Google Drive:** https://drive.google.com/file/d/1kSkesk4Q94A-U1kCz4SeqkVi_Ah5bT7h/view?usp=drive_link
- **Kiểm tra truy cập ẩn danh (01/01/2027, không đăng nhập):** `HTTP 200`, tiêu đề trả về đúng **`WeatherCloud_Analytics_Final.mp4 - Google Drive`** (`NAME_MATCH: YES`).
- **Thời lượng bản ghép trước khi upload:** **`08 phút 42,57 giây`** (`522.566667s`)
- **Thông số kỹ thuật bản hình thô V4 (`ffprobe`):** `1920 × 1080`, `30/1 FPS`, `h264`, `yuv420p`, `0` audio streams, **`28.53 MB`** (`29,913,744 bytes`), Chrome `SW_MAXIMIZE` + OBS `cropBottom=160` (không viền đen, không khe hở mép trái, không taskbar Windows).
- **Lưu ý chênh lệch dung lượng bản có âm thanh:** Bản xuất ban đầu khoảng `40,65 MB` trong khi metadata trên Google Drive ghi nhận khoảng `65 MB` (có thể do tái mã hóa/bitrate âm thanh khác). Chưa thực hiện so sánh checksum SHA-256 giữa bản local và bản Drive; không khẳng định hai bản trùng checksum byte-for-byte.
- **Minh bạch vai trò thực hiện:**
  - **Footage màn hình thô V4:** 100% quay mới ngày `29/12/2026` bằng OBS Studio (`WeatherCloud-Demo`) với sự hỗ trợ điều khiển tự động của AI (Win32 `KEYEVENTF_UNICODE` + PyAutoGUI `1×` real speed, không tua nhanh). Không tái sử dụng V1/V2/V2.1/V3.
  - **Lời thuyết minh:** Do **sinh viên trực tiếp thu âm bằng giọng thật** và tự ghép/upload lên Google Drive.

## Mốc kỹ thuật trình diễn trong V4

- **AWS Live Manual Execution:** `demo-v4-20261229` (`Succeeded`, `00:28:54.467`–`00:29:02.805 UTC+07:00`, Duration **`00:00:08.338`**, `6` state transitions).
- **S3 Object khớp timestamp:** `raw/nguon=open_meteo/nam=2026/thang=12/ngay=28/thoi_tiet_172856.json` (`Dec 29, 2026, 00:28:58 UTC+07:00`, `501.0 B`).
- **EventBridge:** `weathercloud-lich-thu-thap-60p` (`Disabled`, `Fixed rate of 60 minute`).
- **Lambda / Glue / CloudWatch / SQS / Secrets Manager (metadata only):** `3` hàm Lambda lọc theo `weathercloud`, Glue Job `weathercloud-etl-tong-hop` (`Glue 4.0`), `WeatherCloud-Pipeline-Dashboard` live, `2` SQS DLQ, metadata `weathercloud/api-keys` (không mở giá trị secret).
- **GitHub & CI Run:** Nhánh `develop`, commit **`3a78478`**, chi tiết **Run `52153315591`** (`Success`, `54s`, `Artifacts: 1`).
- **Cost Explorer live:** `2026-12-01 — 2026-12-28` (`Displaying month to date`): **`$0.59`** (ước tính toàn tài khoản Learner Lab).

## Timeline thực tế V4

| # | Phân cảnh | Bắt đầu | Kết thúc | Thời lượng | Loại |
|---|---|---:|---:|---:|---|
| 01 | Kiến trúc tổng thể | `00:00.00` | `00:26.00` | `26.00s` | Diagram |
| 02a–c | Step Functions live `demo-v4-20261229` + I/O + Graph | `00:26.00` | `01:56.33` | `90.33s` | Live AWS |
| 03 | S3 Data Lake (`thoi_tiet_172856.json`) | `01:56.33` | `02:27.57` | `31.23s` | Live AWS |
| 04a–b | EventBridge `Disabled` + SLA 3 chu kỳ | `02:27.57` | `02:53.57` | `26.00s` | Live + Historical |
| 05a–d | Lambda (lọc 3 hàm), Glue 4.0, Athena (`32`, `35`) | `02:53.57` | `03:44.07` | `50.50s` | Live + Historical |
| 06a–g | CloudWatch, SQS DLQ, Secrets metadata, S3 Security, 8F-B (`60`–`62`) | `03:44.07` | `05:10.07` | `86.00s` | Live + Historical |
| 07 | WeatherCloud Dashboard (tiếng Việt, tương tác) | `05:10.07` | `06:10.07` | `60.00s` | Live Localhost |
| 08 | Analytics & Athena Benchmark | `06:10.07` | `06:51.07` | `41.00s` | Offline + Historical |
| 09 | Air Quality Forecasting & 4 SVG charts | `06:51.07` | `07:39.07` | `48.00s` | Offline Experiment |
| 10a–b | GitHub `develop` (`3a78478`) & Actions Run `52153315591` | `07:39.07` | `08:14.57` | `35.50s` | Live GitHub |
| 11a–b | Cost Explorer (`$0.59`) & `docs/cleanup-guide.md` | `08:14.57` | `08:42.57` | `28.00s` | Live AWS + GitHub |

## Giới hạn cần nêu trung thực

- Các ảnh minh chứng `21`, `32`, `35`, `60`, `61`, `62` là minh chứng kiểm thử lịch sử Tuần 4 (không chạy lại live trong lúc quay video).
- Thanh thông báo Public Preview của AWS Ops Agent xuất hiện phía trên tiêu đề Cost Explorer nhưng không che khuất ngày, tổng tiền `$0.59` hay biểu đồ.
- Chưa phát sinh hóa đơn chính thức; `$0.59` là chi phí ước tính toàn tài khoản Learner Lab.
