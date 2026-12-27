# Báo cáo Kiểm chứng Khả năng Tái triển khai từ GitHub (Tuần 4 — Phiên 6A)

## 1. Thông tin Kiểm chứng

- **Repository:** `https://github.com/chnghi/weathercloud-analytics`
- **Nhánh & Commit dùng để clone sạch:** `develop` — `826fb7e1e476f6c6950709fcf020c3d587f1b699`
- **Thư mục kiểm thử độc lập:** `%TEMP%\weathercloud-clean-check` (tách biệt hoàn toàn khỏi thư mục làm việc chính, không sao chép credentials hay dữ liệu cục bộ).

---

## 2. Kết quả Kiểm tra trên Bản Clone Sạch

1. **Trạng thái dữ liệu ban đầu:** `Test-Path dashboard/data/latest.json` trả về `False` (xác nhận snapshot cục bộ không bị đưa lên GitHub).
2. **Kiểm thử tự động (`pytest -q`):**
   - Chạy bằng `.venv` sẵn có trên bản clone sạch (`826fb7e`): **78/78 PASSED** trong `3.06s`.
   - Sau khi bổ sung 5 test biên ở Phiên 6A tại working tree chính: **83/83 PASSED** trong `2.63s`.
   - **Phát hiện khi thử cài mới từ `requirements.txt` trong venv độc lập:** `requirements.txt` hiện chưa khai báo `PyYAML` (`yaml`), khiến 4 tệp test YAML (`test_tuan3_cloudwatch.py`, `test_tuan3_eventbridge.py`, `test_tuan3_tich_hop.py`, `test_tuan4_dashboard.py`) báo `ModuleNotFoundError: No module named 'yaml'` nếu không cài thêm `cfn-lint` hoặc `pyyaml` (đề xuất bổ sung ở Phiên 8).
3. **Kiểm tra biên dịch & IaC:**
   - `python -m compileall -q src scripts tests`: exit `0`.
   - `cfn-lint` toàn bộ template Tuần 2–4: exit `0`.
   - `node --check dashboard/js/app.js`: exit `0`.
4. **Tái tạo Weather & Air Quality Dashboard từ S3 (chỉ đọc):**
   - Chạy `python scripts/xuat_dashboard_tu_aws.py --profile learnerlab --region us-east-1 --bucket weathercloud-analytics-hcm-20261210 --output dashboard/data/latest.json` trong thư mục clone sạch.
   - Kết quả: đọc **157 objects**, xuất **1.457 bản ghi thời tiết** và **1.407 bản ghi không khí** (bao gồm dữ liệu mới nhất lúc `2026-12-27T08:15:23Z` từ Chu kỳ 2 SLA).
   - Khởi chạy HTTP server `127.0.0.1:8001` trên bản clone sạch và mở kiểm tra trên Chrome (`19-reproducibility-clean-clone-dashboard.png`): hiển thị chính xác `15:15 27-12 Dữ liệu mới`, `32.1°C`, `43%`, `14.8 km/h`, `AQI 5`, `PM2.5/PM10: 83.9 / 88.4`.

---

## 3. Phân biệt Phạm vi đã Kiểm chứng và Bước Thủ công còn lại

- **Đã kiểm chứng thực tế:** Clone sạch từ GitHub, kiểm tra cấu trúc repository, chạy toàn bộ test suite, validate CloudFormation/JSON/JS, xuất lại snapshot từ S3 và khởi chạy Dashboard hoạt động bình thường.
- **Chưa thực hiện trong Phiên 6A:** Triển khai lại toàn bộ hạ tầng AWS từ con số 0 sang một tài khoản AWS mới (không được phép tạo stack trùng hoặc chạy teardown trong khi đang đo SLA trên Learner Lab).
- **Các bước thủ công vẫn cần khi triển khai tài khoản mới (Tuần 1–2):** Tạo/khởi tạo phiên AWS Academy Learner Lab, nhập giá trị API Key thật vào Secrets Manager `weathercloud/api-keys`, xác nhận Email Subscription SNS và chạy Glue Crawler/Athena DDL theo `docs/week2-deployment-guide.md` và `docs/week3-deployment-guide.md`.
