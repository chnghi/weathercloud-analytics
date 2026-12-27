# Báo cáo Thực nghiệm Dự báo Chất lượng Không khí — Phiên 8E

**Dự án:** WeatherCloud Analytics
**Sinh viên:** Châu Hữu Nghị — MSSV: `24110036`
**Tuyên bố phạm vi:** **Dự báo thực nghiệm 24 giờ từ mốc dữ liệu lịch sử — không phải dự báo trực tiếp hiện tại.**

---

## 1. Tính chất Dữ liệu, Mốc Thời gian & Kiểm kê Khoảng trống

- **Thời điểm xuất snapshot:** `2026-12-27T11:28:23Z` ([dashboard/data/latest.json](file:///d:/CloudComputing/WeatherCloud-Analytics/dashboard/data/latest.json), `SHA-256: 440dfef1ed30e486543ba56b9e2d5ba020e734e128d103dcb48b1e4e2aef689e`, `2.872` bản ghi tổng).
- **Đoạn dữ liệu thực nghiệm:** `open_meteo` — **720 giờ liên tục** (`2026-11-09T00:00:00Z` → `2026-12-08T23:00:00Z`, `0` giờ thiếu, khớp `720/720` mốc thời tiết cùng nguồn).
- **Forecast Cutoff:** `2026-12-08T23:00:00Z` → **Dự báo 24h tiếp theo:** `2026-12-09T00:00:00Z` → `2026-12-09T23:00:00Z`.
- **Lý do loại các bản ghi sau 08/12:** 10 bản ghi `hien_tai` rải rác các ngày 17, 19, 27/12 có khoảng trống `5h–196h`, không tạo được cửa sổ lag 24h liên tục.
- **Lưu ý khoa học (Caveat):** Dữ liệu lịch sử Open-Meteo là dữ liệu mô hình/tái phân tích (*reanalysis/model history*), không phải quan trắc trạm mặt đất độc lập; thang đo AQI là `european_aqi` (`0–500`), tách biệt với thang `1–5` của OpenWeather.

---

## 2. Giao thức Thực nghiệm & Phân tách Lựa chọn Mô hình

Giao thức cố định: [docs/forecasting/protocol.json](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/protocol.json) | [docs/forecasting/methodology.md](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/methodology.md).
- **Train khởi tạo:** `360h` (`15` ngày) | **Validation:** `120h` (`5` ngày, `97` gốc cuốn bước `1h`) | **Held-out Test:** `240h` (`10` ngày, `37` gốc cuốn bước `6h`, `148` lượt đánh giá/mô hình/biến).

### 2.1. Bảng 1: Validation-selected Models — Held-out Test Performance
*(Chỉ dùng kết quả Validation để chọn mô hình; `forecast_24h.json` và Dashboard sử dụng đúng các mô hình này.)*

| Biến | Mô hình chọn từ Validation | Tham số | Test MAE | Test RMSE | Bias | Skill vs Persistence | Phủ 90% PI |
|---|---|---|---:|---:|---:|---:|---:|
| `pm2_5` | **Ridge Autoregressive** | `{"lambda": 10.0, "use_weather": true}` | **9,6202** | **15,7701** | 0,5164 | **+25,72%** | 84,46% |
| `pm10` | **Ridge Autoregressive** | `{"lambda": 0.1, "use_weather": false}` | **10,1065** | **16,3212** | 0,3971 | **+24,19%** | 85,81% |
| `aqi` | **Seasonal Naive (24h)** | `{}` | 10,3041 | 14,3482 | 0,9392 | -19,23% | 84,46% |

### 2.2. Bảng 2: Exploratory Comparison of All Models on Held-out Test
*(Đối chiếu hồi cứu toàn bộ 5 mô hình trên Test; không dùng để thay đổi lựa chọn từ Validation.)*

| Biến | Mô hình | Tham số (Validation) | Test MAE | Test RMSE | Skill vs Persistence | Phủ 90% PI |
|---|---|---|---:|---:|---:|---:|
| `pm2_5` | Persistence | `{}` | 12,9520 | 21,0857 | 0,00% | 81,08% |
| `pm2_5` | Seasonal Naive (24h) | `{}` | 14,1905 | 22,1875 | -9,56% | 82,43% |
| `pm2_5` | Moving Average | `{"window": 24}` | 12,3582 | 19,6308 | +4,58% | 87,84% |
| `pm2_5` | SES | `{"alpha": 0.1}` | 12,3874 | 19,5800 | +4,36% | 84,46% |
| `pm2_5` | **Ridge Autoregressive** *(Val Selected)* | `{"lambda": 10.0, "use_weather": true}` | **9,6202** | **15,7701** | **+25,72%** | 84,46% |
| `pm10` | Persistence | `{}` | 13,3311 | 21,5731 | 0,00% | 81,76% |
| `pm10` | Seasonal Naive (24h) | `{}` | 14,9378 | 23,1711 | -12,05% | 82,43% |
| `pm10` | Moving Average | `{"window": 24}` | 12,9430 | 20,3164 | +2,91% | 87,16% |
| `pm10` | SES | `{"alpha": 0.1}` | 12,8613 | 20,1615 | +3,52% | 85,14% |
| `pm10` | **Ridge Autoregressive** *(Val Selected)* | `{"lambda": 0.1, "use_weather": false}` | **10,1065** | **16,3212** | **+24,19%** | 85,81% |
| `aqi` | Persistence | `{}` | 8,6419 | 12,3417 | 0,00% | 94,59% |
| `aqi` | Seasonal Naive (24h) *(Val Selected)* | `{}` | 10,3041 | 14,3482 | -19,23% | 84,46% |
| `aqi` | Moving Average | `{"window": 24}` | 9,6357 | 12,8026 | -11,50% | 95,27% |
| `aqi` | SES | `{"alpha": 0.2}` | 9,3817 | 12,6445 | -8,56% | 94,59% |
| `aqi` | **Ridge Autoregressive** *(Test-Best hồi cứu)* | `{"lambda": 50.0, "use_weather": true}` | **7,7842** | **10,4810** | **+9,92%** | 91,22% |

---

## 3. Phân tích Độ nhạy Rolling-Origin Không chồng lấn (Bước 24h)

Trong thực nghiệm chính (`bước = 6h`, `37` gốc), các cửa sổ 24h chồng lấn nhau nên không phải các mẫu thống kê độc lập. Bảng dưới đây kiểm chứng trên **`10` cửa sổ 24h hoàn toàn không chồng lấn** (`40` lượt đánh giá/mô hình/biến, `bước = 24h`) từ cùng tập Test ([non_overlapping_backtest_metrics.csv](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/results/non_overlapping_backtest_metrics.csv)):

| Biến | Mô hình | MAE (6h Rolling, n=148) | MAE (24h Non-overlapping, n=40) | Skill (24h Non-overlapping) |
|---|---|---:|---:|---:|
| `pm2_5` | Persistence | 12,9520 | 15,0200 | 0,00% |
| `pm2_5` | **Ridge Autoregressive** *(Val Selected)* | **9,6202** | **9,9813** | **+33,55%** |
| `pm10` | Persistence | 13,3311 | 15,3625 | 0,00% |
| `pm10` | **Ridge Autoregressive** *(Val Selected)* | **10,1065** | **10,2720** | **+33,14%** |
| `aqi` | Persistence | 8,6419 | 8,0500 | 0,00% |
| `aqi` | Seasonal Naive (24h) *(Val Selected)* | 10,3041 | 8,5750 | -6,52% |
| `aqi` | Ridge Autoregressive | 7,7842 | 8,5123 | -5,74% |

- Kết quả cho `pm2_5` và `pm10` giữ vững độ ổn định cao (`+33,55%` và `+33,14%` Skill trên các cửa sổ không chồng lấn). Không đưa ra tuyên bố ý nghĩa thống kê khi chưa có kiểm định Diebold-Mariano.

---

## 4. Kiểm định Chống rò rỉ Nâng cao (Leakage Invariance Audit)

- `Ridge Autoregressive` (`use_weather=true`) chỉ dùng `nhiet_do_c`, `do_am_phan_tram`, `toc_do_gio_kmh` tại đúng `origin_idx` (không dùng `luong_mua_mm` hay bất kỳ giá trị nào tại `> origin_idx`; mô hình *direct multi-horizon*, không dùng target thật tương lai).
- Kiểm định đa chế độ ([leakage_audit.json](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/results/leakage_audit.json)) trên 3 gốc (`359, 479, 599`) × 3 chế độ (`target_only`, `weather_only`, `both`) × 5 mô hình × 3 biến × 4 horizon = **`540 / 540` PASS**, **`max_abs_diff = 0.0`**.

---

## 5. Đánh giá Khoảng Dự báo Bất định (90% Prediction Interval)

Khoảng dự báo được hiệu chỉnh **duy nhất từ phần dư Validation** (`q05`, `q95`), không dùng sai số Test ([prediction_interval_metrics.csv](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/results/prediction_interval_metrics.csv)):

| Biến (Mô hình Val Selected) | Horizon 1h (Phủ / Rộng) | 6h (Phủ / Rộng) | 12h (Phủ / Rộng) | 24h (Phủ / Rộng) | Tổng thể |
|---|---:|---:|---:|---:|---:|
| `pm2_5` (`Ridge AR`) | 78,38% / 18,23 | 86,49% / 43,67 | 81,08% / 47,29 | 91,89% / 44,27 | **84,46%** |
| `pm10` (`Ridge AR`) | 78,38% / 19,25 | 86,49% / 45,87 | 86,49% / 49,50 | 91,89% / 45,31 | **85,81%** |
| `aqi` (`Seasonal Naive 24h`) | 78,38% / 31,40 | 83,78% / 40,00 | 89,19% / 49,80 | 86,49% / 44,40 | **84,46%** *(Ridge: 91,22%)* |

- **Giải thích trung thực:** Độ phủ `pm2_5` (`84,46%`) và `pm10` (`85,81%`) thấp hơn danh nghĩa `90%` có thể do sự thay đổi phân phối giữa 5 ngày Validation và 10 ngày Test (tập Test xuất hiện một số đỉnh PM2.5 cao hơn biên độ Validation). Không khẳng định đã chứng minh nguyên nhân hay bảo đảm thống kê `90%`, và không nới khoảng theo tập Test.

---

## 6. Dự báo Thực nghiệm 24 Giờ tại Cutoff (`2026-12-08T23:00:00Z`) & Biểu đồ

| Biến | Mô hình Validation chọn | Tại Cutoff | +1h [90% PI] | +6h [90% PI] | +12h [90% PI] | +24h [90% PI] |
|---|---|---:|---:|---:|---:|---:|
| `pm2_5` | Ridge Autoregressive | 28,9 | 28,8 [19,2–37,5] | 18,7 [3,4–47,4] | 22,1 [6,9–54,2] | 26,8 [0,0–46,9] |
| `pm10` | Ridge Autoregressive | 30,4 | 30,2 [19,9–39,2] | 19,8 [2,2–48,4] | 23,9 [7,0–56,5] | 28,8 [0,2–48,3] |
| `aqi` | Seasonal Naive (24h) | 48,0 | 44,0 [31,0–62,4] | 47,0 [25,4–65,4] | 42,0 [10,6–60,4] | 48,0 [16,6–61,0] |

- Biểu đồ SVG: [01-pm25-backtest-mae-comparison.svg](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/charts/01-pm25-backtest-mae-comparison.svg), [02-horizon-error-profile.svg](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/charts/02-horizon-error-profile.svg), [03-forecast-24h-with-pi.svg](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/charts/03-forecast-24h-with-pi.svg), [04-ridge-actual-vs-predicted-test.svg](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/charts/04-ridge-actual-vs-predicted-test.svg).
