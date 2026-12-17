# Báo cáo Kiểm tra Chất lượng Dữ liệu S3 & Amazon Athena (Phiên 2)

- **Ngày kiểm tra**: `17/12/2026` (Bucket: `weathercloud-analytics-hcm-20261210`, Region: `us-east-1`)

## 1. Đối chiếu S3 Data Lake với dữ liệu Local

| Vùng lưu trữ | Trên Amazon S3 | Trên máy Local (`data/`) | Giải thích chênh lệch |
|---|---|---|---|
| `raw/` | `12` tệp (`510.24 KB`) | `8` tệp (`508.45 KB`) | S3 có thêm 4 tệp thu thập trực tiếp từ Lambda `weathercloud-thu-thap` ngày `17/12/2026`. |
| `processed/` | `124` tệp (`1,344.75 KB`) | `120` tệp (`1,342.85 KB`) | S3 có thêm 4 tệp chuẩn hóa từ Lambda `weathercloud-kiem-tra-chuan-hoa` ngày `17/12/2026`. |
| `quarantine/` | `5` tệp (`69.39 KB`) | `5` tệp (`69.39 KB`) | Khớp 100%. |

## 2. Xác minh Historical Backfill 30 ngày (`2026-11-09` → `2026-12-08`)

- **Độ bao phủ dữ liệu lịch sử tổng thể**: `2.832 / 2.880 = 98,33%` (dự kiến `4` luồng × `720` giờ = `2.880` bản ghi).
- **Tổng số bản ghi trên S3 `processed/`**: `2.836` bản ghi (`2.832` `lich_su` + `4` `hien_tai`).
- **Chi tiết 2.832 bản ghi lịch sử**:
  - `open_meteo` (`thoi_tiet`): `720 / 720` giờ (**100.00%**).
  - `visual_crossing` (`thoi_tiet`): `720 / 720` giờ (**100.00%**).
  - `open_meteo` (`chat_luong_khong_khi`, `european_aqi`): `720 / 720` giờ (**100.00%**).
  - `openweather` (`chat_luong_khong_khi`, `openweather_1_5`): `672 / 720` giờ (**93.33%**, thiếu 48 giờ).
- **Phân tích nguyên nhân 48 giờ OpenWeather bị thiếu** (đã đối chiếu trực tiếp tệp raw `data/raw/nguon=openweather/nam=2026/thang=12/ngay=09/chat_luong_khong_khi_lich_su_173918.json`):
  - Tệp JSON raw gốc từ API OpenWeather Air Pollution History (`2026-11-09T00:00:00Z` → `2026-12-09T23:00:00Z`, tương ứng 31 ngày = 744 mốc giờ) chỉ chứa `696` phần tử trong mảng `list`, tức bản thân phản hồi từ máy chủ OpenWeather đã thiếu sẵn `48` mốc giờ (không phải do lỗi chuẩn hóa hay bộ lọc Data Quality loại nhầm).
  - Sau khi bộ lọc Data Quality cách ly `24` bản ghi thuộc ngày `2026-12-09` nằm ngoài khung 30 ngày (`2026-11-09` → `2026-12-08`), còn lại đúng `696 - 24 = 672` bản ghi lịch sử hợp lệ; hệ thống **không** tự tạo dữ liệu giả để bù vào 48 giờ thiếu:
    - Khoảng 1 (24 giờ): `2026-11-17T01:00:00Z` → `2026-11-18T00:00:00Z`.
    - Khoảng 2 (24 giờ): `2026-11-24T01:00:00Z` → `2026-11-25T00:00:00Z`.

## 3. Kết quả kiểm tra Data Quality & Phân tích 96 bản ghi Quarantine

- **Trên `2.836` bản ghi `processed/`**:
  - Lỗi schema: `0` | Lỗi ngưỡng vật lý: `0` | ID trùng lặp: `0` | Sai định dạng UTC (`...Z`): `0`.
  - Tiêu chuẩn AQI tách biệt: `european_aqi (0-500)` = `721`, `openweather_1_5 (1-5)` = `673`.
  - Giá trị `null`: Có `1` bản ghi (`visual_crossing` `hien_tai` ngày `17/12/2026`) có `luong_mua_mm = null` và được giữ nguyên `null` (không thay bằng `0`).
- **Trên `96` bản ghi `quarantine/`** (phạm vi `2026-11-08T17:00:00Z` → `2026-12-09T23:00:00Z`), phân theo nhóm lỗi:
  - Nhóm `LOI_NGOAI_KHOANG_THOI_GIAN` (`81` bản ghi): gồm `19` (`open_meteo` `thoi_tiet`), `19` (`open_meteo` `chat_luong_khong_khi`), `19` (`openweather` `chat_luong_khong_khi`) và `24` (`visual_crossing` `thoi_tiet` — các giờ ranh giới `08/11` và `09/12` do API trả theo giờ địa phương UTC+7).
  - Nhóm `LOI_THOI_GIAN` (`15` bản ghi): gồm `5` (`open_meteo` `thoi_tiet`), `5` (`open_meteo` `chat_luong_khong_khi`) và `5` (`openweather` `chat_luong_khong_khi`).

## 4. Kết quả kiểm chứng trên Amazon Athena (`weathercloud-workgroup`)

| STT | Truy vấn kiểm chứng | Kết quả Athena | Dung lượng quét (`DataScanned`) |
|---|---|---|---|
| 1 | Tổng hợp `thoi_tiet` | `open_meteo`: `720 lich_su`, `1 hien_tai`; `visual_crossing`: `720 lich_su`, `1 hien_tai` | `697,487 bytes` (~0.67 MB) |
| 2 | Tổng hợp `chat_luong_khong_khi` | `open_meteo`: `720 lich_su`, `1 hien_tai`; `openweather`: `672 lich_su`, `1 hien_tai` | `679,534 bytes` (~0.65 MB) |
| 3 | Kiểm tra ID trùng (`thoi_tiet`) | `0` bản ghi trùng lặp | `697,487 bytes` (~0.67 MB) |
| 4 | Kiểm tra ID trùng (`chat_luong_khong_khi`) | `0` bản ghi trùng lặp | `679,534 bytes` (~0.65 MB) |
| 5 | Ngày OpenWeather `< 24` giờ | `2026-11-17` (1h), `2026-11-18` (23h), `2026-11-24` (1h), `2026-11-25` (23h) | `328,208 bytes` (~0.31 MB, partition pruning) |

- **Đối chiếu tổng thể S3 – Local – Athena**: Toàn bộ `2.836` bản ghi trên S3 `processed/` (`2.832 lich_su` + `4 hien_tai`) khớp 100% với kết quả truy vấn trên Athena; dữ liệu local có `2.832` bản ghi lịch sử khớp hoàn toàn với S3, phần chênh lệch `4` bản ghi `hien_tai` trên S3 là dữ liệu do Lambda `weathercloud-thu-thap` thu thập trực tiếp ngày `17/12/2026`.
