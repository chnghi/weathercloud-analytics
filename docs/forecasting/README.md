# Thư mục Dự báo Chất lượng Không khí (Phiên 8E)

Thư mục này chứa toàn bộ giao thức, phương pháp luận, kết quả thực nghiệm và biểu đồ SVG cho bài toán dự báo chất lượng không khí đa mô hình (*Pure Python*, chạy ngoại tuyến trên snapshot [dashboard/data/latest.json](file:///d:/CloudComputing/WeatherCloud-Analytics/dashboard/data/latest.json)).

## Cấu trúc Tệp
- [protocol.json](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/protocol.json): Giao thức thực nghiệm cố định (split, lưới tham số, tiêu chí chọn).
- [methodology.md](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/forecasting/methodology.md): Mô tả toán học 5 mô hình, đặc trưng nhân quả, quantile 90% và kiểm định chống rò rỉ.
- `results/`:
  - `prepared_series.json`, `dataset_summary.json`, `window_manifest.json`
  - `validation_results.csv`, `backtest_predictions.csv`, `backtest_metrics.csv`, `horizon_metrics.csv`
  - `model_comparison.json`, `leakage_audit.json`, `forecast_24h.json`, `SHA256SUMS.txt`
- `charts/`: 4 biểu đồ SVG tương phản cao.
- Báo cáo tổng hợp: [docs/week4-forecasting-report.md](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/week4-forecasting-report.md).

## Lệnh Tái lập Ngoại tuyến
```bash
python scripts/chuan_bi_du_lieu_du_bao.py
python scripts/danh_gia_mo_hinh_du_bao.py
python scripts/tao_bieu_do_du_bao.py
python -m pytest tests/test_tuan4_forecasting.py tests/test_tuan4_forecast_backtest.py tests/test_tuan4_forecast_leakage.py -v
```

## Tái lập khi Snapshot AWS được cập nhật
Nếu `dashboard/data/latest.json` được xuất mới từ AWS trong tương lai (khiến SHA-256 của snapshot thay đổi so với `440dfef1...`), script `chuan_bi_du_lieu_du_bao.py` sẽ tự động trích xuất đoạn liên tục dài nhất (đoạn lịch sử `2026-11-09` → `2026-12-08` `720h` vẫn giữ nguyên bất biến trong S3 `processed/`), bảo toàn toàn bộ kết quả backtest và `SHA256SUMS.txt` của bộ `results/`.
