# Báo cáo Chất lượng Dữ liệu (Data Quality Report)

## 1. Kết quả trước và sau khi cải tiến (Giai đoạn J)

| Tiêu chí | Trước cải tiến (lần chạy đầu) | Sau cải tiến (Giai đoạn J) |
|---|---|---|
| **Khoảng thời gian** | `2026-11-09` đến `2026-12-09` (31 ngày, gồm ngày hôm nay chưa kết thúc) | `2026-11-09` đến `2026-12-08` (đúng **30 ngày UTC đã kết thúc**) |
| **Số mốc giờ dự kiến / luồng** | 744 giờ | **720 giờ** |
| **Open-Meteo Thời tiết** | 738 hợp lệ / 6 quarantine | **720 hợp lệ** / 24 quarantine (**100.00%**) |
| **Open-Meteo Không khí** | 738 hợp lệ / 6 quarantine | **720 hợp lệ** / 24 quarantine (**100.00%**) |
| **OpenWeather Không khí** | 690 hợp lệ / 6 quarantine | **672 hợp lệ** / 24 quarantine (**93.33%**) |
| **Visual Crossing Thời tiết** | 744 hợp lệ / 0 quarantine | **720 hợp lệ** / 24 quarantine (**100.00%**) |
| **Tổng bản ghi hợp lệ** | 2.910 | **2.832** |

## 2. Phân tích nguyên nhân dữ liệu thiếu (OpenWeather thiếu 48 giờ)

Trong khoảng thời gian 30 ngày chuẩn (`2026-11-09T00:00:00Z` đến `2026-12-08T23:00:00Z`, kỳ vọng 720 giờ), OpenWeather Air Pollution History API trả về **672 bản ghi** (thiếu **48 bản ghi**). Qua kiểm tra từng mốc giờ thực tế trong dữ liệu thô, hệ thống xác định có 2 khoảng trống liên tiếp 24 giờ từ phía máy chủ lưu trữ lịch sử của OpenWeather:
- Khoảng 1: `2026-11-17T01:00:00Z` đến `2026-11-18T00:00:00Z` (24 giờ).
- Khoảng 2: `2026-11-24T01:00:00Z` đến `2026-11-25T00:00:00Z` (24 giờ).

Theo nguyên tắc toàn vẹn dữ liệu, hệ thống **không tạo dữ liệu giả** để bù vào 48 giờ này và đã cấu hình Dashboard (`spanGaps: false`) để hiển thị rõ khoảng trống dữ liệu.

## 3. Phân tích nguyên nhân các bản ghi Quarantine

- **Ở lần chạy đầu (18 bản ghi quarantine)**: Do ngày `2026-12-09` chưa kết thúc tại thời điểm chạy (`17:39Z`), 6 giờ cuối ngày (`18:00Z` đến `23:00Z`) trên 3 luồng (`open_meteo_thoi_tiet`, `open_meteo_khong_khi`, `openweather_khong_khi`) bị bộ kiểm tra thời gian đánh dấu `LOI_THOI_GIAN` (vượt quá thời gian hiện tại).
- **Sau khi sửa Backfill đúng 30 ngày (`2026-11-09` đến `2026-12-08`)**: Khi tái xử lý từ dữ liệu raw đã tải về, 24 bản ghi thuộc ngày `2026-12-09` ở mỗi luồng được bộ kiểm tra phạm vi ngày (`ngay_bat_dau_utc`, `ngay_ket_thuc_utc`) phân loại chính xác vào `quarantine/` với mã lỗi `LOI_NGOAI_KHOANG_THOI_GIAN`.

## 4. Kết quả kiểm thử chất lượng dữ liệu & Xử lý lỗi

- Toàn bộ **32/32** test trong `pytest -v` đều đạt (`PASS` trong `1.03s`), bao gồm các test cho: thiếu trường bắt buộc, sai kiểu dữ liệu, giá trị `null` không thay bằng `0`, sai phạm vi, timestamp không hợp lệ, bản ghi trùng lặp, ngoài khoảng ngày yêu cầu, lô rỗng, lô hỗn hợp, ranh giới UTC/UTC+7 và các mã lỗi HTTP `401/403/429/500/503`.

## 5. Hạn chế còn tồn tại

- Nguồn OpenWeather Air Pollution History có độ đầy đủ **93.33%** (thiếu 48 giờ do dữ liệu gốc của nhà cung cấp).
- Dữ liệu hiện tại được kiểm thử và lưu trữ cục bộ; quy trình trên AWS Glue/Athena/Step Functions chưa chạy trên AWS Learner Lab thật.
