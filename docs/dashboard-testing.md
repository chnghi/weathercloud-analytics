# Báo cáo Kiểm thử Weather & Air Quality Dashboard (Tuần 4 — Phiên 4)

## 1. Kiểm thử tự động (Unit Tests)

Tệp kiểm thử: `tests/test_tuan4_weather_dashboard.py` (4 test cases: `test_w4_wd_01` đến `test_w4_wd_04`):

- `test_w4_wd_01`: Kiểm tra `scripts/xuat_dashboard_tu_aws.py` phân trang S3, đọc dữ liệu `processed/`, chuẩn hóa UTC, lọc trường, giữ `null`, bỏ qua JSON lỗi/thiếu trường, khử trùng và xuất `metadata`.
- `test_w4_wd_02`: Kiểm tra xử lý tập dữ liệu rỗng và lỗi `AccessDenied` (`ClientError`) từ Amazon S3.
- `test_w4_wd_03`: Kiểm tra HTML/JS không lộ credentials và phân biệt thang đo AQI (`yAxisID`, `European AQI`, `OpenWeather`).
- `test_w4_wd_04`: Kiểm tra chuẩn hóa múi giờ `+07:00` → UTC `Z`, sắp xếp tăng dần theo timestamp, `cac_nguon_api` và đếm bản ghi `quarantine/`.

Kết quả chạy toàn bộ bộ kiểm thử dự án (`pytest -v`): **78/78 passed** (74 test cũ + 4 test mới).

### Bảng đối chiếu 16 nhóm kiểm thử Phiên 4

| STT | Nhóm kiểm thử | Mức độ kiểm chứng | Chi tiết |
|---|---|---|---|
| 1 | Schema dữ liệu | Tự động (pytest) | `test_w4_wd_01`: kiểm tra cấu trúc `thoi_tiet`, `chat_luong_khong_khi`, `metadata` |
| 2 | Thiếu trường | Tự động (pytest) | `test_w4_wd_01`: bản ghi thiếu `id_ban_ghi`/`thoi_gian_utc` bị bỏ qua (`so_ban_ghi_bo_qua`) |
| 3 | Giá trị `null` | Tự động + Trình duyệt | `test_w4_wd_01` giữ `luong_mua_mm: null`; `app.js` hiển thị `"Chưa có dữ liệu"` |
| 4 | JSON lỗi | Tự động (pytest) | `test_w4_wd_01`: dòng `{json_loi}` bị bỏ qua an toàn, không crash |
| 5 | Dữ liệu rỗng | Tự động + Trình duyệt | `test_w4_wd_02` (S3 rỗng); `app.js` hiển thị thông báo khi mảng rỗng hoặc `404` |
| 6 | Sắp xếp timestamp | Tự động (pytest) | `test_w4_wd_04`: kiểm tra sắp xếp tăng dần `t1` → `t2` |
| 7 | Timezone | Tự động + Trình duyệt | `test_w4_wd_04` (`+07:00` → `Z`); `test_w4_wd_03` & Chrome kiểm tra `Asia/Ho_Chi_Minh` (`14:15 27-12`) |
| 8 | Trùng lặp | Tự động (pytest) | `test_w4_wd_01`: khử trùng `om_tt_1` qua 2 trang S3 |
| 9 | Nguồn dữ liệu | Tự động + Trình duyệt | `test_w4_wd_04` (`cac_nguon_api`); Chrome lọc `Open-Meteo` |
| 10 | Đơn vị đo | Tự động + Trình duyệt | `test_w4_wd_01` (`ug/m3`); Chrome hiển thị `°C`, `%`, `km/h`, `µg/m³` |
| 11 | Phân biệt thang AQI | Tự động + Trình duyệt | `test_w4_wd_01`, `test_w4_wd_03` (`yAxisID`); Chrome xác minh 2 trục độc lập |
| 12 | Lọc theo thời gian | Trình duyệt (Chrome) | Chọn `24 giờ cuối` + `Open-Meteo` cập nhật KPI & bảng (chưa có unit test JS riêng) |
| 13 | Metadata | Tự động (pytest) | `test_w4_wd_01`: `so_object_da_doc`, `so_ban_ghi_bo_qua`, mốc sớm nhất/gần nhất |
| 14 | AWS API Error | Tự động (pytest) | `test_w4_wd_02`: stub `AccessDenied` (`ClientError`) được ném/bắt an toàn ở `main()` |
| 15 | Phân trang S3 | Tự động (pytest) | `test_w4_wd_01`: `IsTruncated: True` + `NextContinuationToken` |
| 16 | Không xuất credentials | Tự động (pytest) | `test_w4_wd_01` (`raw_secret_field` bị lọc) + `test_w4_wd_03` (HTML/JS sạch) |

---

## 2. Kiểm thử xuất dữ liệu thực tế từ AWS S3

Lệnh thực hiện:

```bash
python scripts/xuat_dashboard_tu_aws.py --profile learnerlab --region us-east-1 --bucket weathercloud-analytics-hcm-20261210 --output dashboard/data/latest.json
```

Kết quả thực tế:
- Exit code: `0`.
- `so_object_da_doc`: `153` (`75` object dưới `processed/thoi_tiet/`, `73` object dưới `processed/chat_luong_khong_khi/`, `5` object dưới `quarantine/`).
- `so_ban_ghi_thoi_tiet`: `1455` (`visual_crossing`: 728, `open_meteo`: 727).
- `so_ban_ghi_khong_khi`: `1405` (`open_meteo`: 727, `openweather`: 678) — Tổng cộng **2.860 bản ghi**.
- `so_ban_ghi_bo_qua`: `0`.
- `khoang_thoi_gian_utc`: `2026-11-09T00:00:00Z` -> `2026-12-27T07:15:23Z`.
- `cac_nguon_api`: `["open_meteo", "openweather", "visual_crossing"]`.
- `thong_ke_quarantine`: `open_meteo_thoi_tiet`: 24, `open_meteo_chat_luong_khong_khi`: 24, `openweather_chat_luong_khong_khi`: 24, `visual_crossing_thoi_tiet`: 24 (tổng 96 bản ghi).
- `generated_at`: `2026-12-27T07:18:09Z`.

### Kiểm tra 3 thang đo AQI trong dữ liệu thực tế

- `european_aqi` (`0-500`, Open-Meteo): **727** bản ghi hợp lệ.
- `openweather_1_5` (`1-5`, OpenWeather): **678** bản ghi hợp lệ.
- `us_aqi`: **0** bản ghi (không xuất hiện trong snapshot S3 thực tế hiện tại).
- Biểu đồ AQI dùng 2 trục tung riêng biệt (`y`: `European AQI (0–500)`, `y1`: `OpenWeather AQI (1–5)`), không trộn hoặc tính trung bình chéo.

### Đối chiếu chéo (Spot-check) S3 vs `dashboard/data/latest.json`

1. **Thời tiết (Open-Meteo):** `processed/thoi_tiet/nguon=open_meteo/nam=2026/thang=12/ngay=27/thoi_tiet_20261227_07.jsonl` → `id_ban_ghi: open_meteo_thoi_tiet_20261227T071500Z`, `nhiet_do_c: 32.0`, `do_am_phan_tram: 44.0`, `luong_mua_mm: 0.0`, `toc_do_gio_kmh: 14.4` — khớp 100%.
2. **Không khí (Open-Meteo):** `processed/chat_luong_khong_khi/nguon=open_meteo/nam=2026/thang=12/ngay=27/khong_khi_20261227_07.jsonl` → `id_ban_ghi: open_meteo_khong_khi_20261227T070000Z`, `aqi: 77.0` (`european_aqi`), `pm2_5: 15.6`, `pm10: 16.5`, `don_vi_do: ug/m3` — khớp 100%.
3. **Không khí (OpenWeather):** `processed/chat_luong_khong_khi/nguon=openweather/nam=2026/thang=12/ngay=27/khong_khi_20261227_07.jsonl` → `id_ban_ghi: openweather_khong_khi_20261227T071523Z`, `aqi: 5.0` (`openweather_1_5`), `pm2_5: 81.96`, `pm10: 86.14`, `don_vi_do: ug/m3` — khớp 100%.

---

## 3. Kiểm thử giao diện trên trình duyệt (Chrome DevTools MCP)

Kiểm thử trên URL `http://127.0.0.1:8000/dashboard/`:

1. **Tải tài nguyên & Mạng:** `index.html`, `css/style.css`, `js/app.js`, `data/latest.json` và thư viện Chart.js (`4.4.3`) đều trả về HTTP `200` (chỉ có `/favicon.ico` trả về `404` không ảnh hưởng chức năng).
2. **Hiển thị KPI & Bảng tổng hợp:** Hiển thị `32.0°C`, `44%`, `14.4 km/h`, `AQI 5 (openweather_1_5)`, `PM2.5/PM10: 82.0 / 86.1 µg/m³`, mốc `14:15 27-12` (`Dữ liệu mới`).
3. **Biểu đồ xu hướng & AQI:** 4 biểu đồ Chart.js hiển thị đầy đủ; biểu đồ AQI tách riêng trục trái `European AQI (0–500)` và trục phải `OpenWeather AQI (1–5)`.
4. **Kiểm thử bộ lọc:** Chuyển `Thời gian = 24 giờ cuối` (`24h`) và `Nguồn = Open-Meteo` (`open_meteo`), KPI và bảng thống kê tự động cập nhật (`AQI 77 european_aqi (0-500)`, `PM2.5/PM10: 15.6 / 16.5`).
5. **Kiểm thử Responsive (Mobile):** Thu nhỏ viewport kiểm tra chiều ngang (`scrollWidth: 486 <= innerWidth: 501`, `overflow: false`), các thẻ KPI xếp 2 cột gọn gàng, không chồng lấn.

---

## 4. Danh sách ảnh minh chứng (Tuần 4 — Phiên 4)

Lưu tại `evidence/week-04/github-public/`:

- `10-weather-aqi-dashboard-overview.png`: Tổng quan Dashboard, KPI và bảng thống kê tổng hợp.
- `11-weather-dashboard-trends.png`: Biểu đồ xu hướng Nhiệt độ, Độ ẩm và Tốc độ gió.
- `12-air-quality-dashboard-trends.png`: Biểu đồ PM2.5/PM10, AQI hai trục độc lập và bảng chất lượng dữ liệu S3.
- `13-dashboard-data-filter.png`: Giao diện sau khi lọc `24 giờ cuối` và nguồn `Open-Meteo`.
- `14-dashboard-aws-data-source.png`: AWS S3 Console tại `processed/thoi_tiet/nguon=open_meteo/nam=2026/thang=12/ngay=27/`.
