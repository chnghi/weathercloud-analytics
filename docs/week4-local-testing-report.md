# Báo cáo Kiểm thử Cục bộ Toàn hệ thống (Tuần 4 — Phiên 6A)

## 1. Phạm vi và Môi trường

- **Phạm vi:** Kiểm thử hồi quy toàn bộ mã nguồn từ Tuần 1 đến Tuần 4 ở mức cục bộ (không gọi API thời tiết thật, không tạo execution AWS, không sửa mã nguồn pipeline đang đo SLA).
- **Môi trường:** Windows, Python `3.11.9` (`.venv`), `pytest 9.2.0`, `boto3 1.44.21`, `botocore 1.44.21`, `cfn-lint 1.63.0`, Node.js (`node --check` và `vm` test cho `dashboard/js/app.js`).
- **Commit đường cơ sở:** `826fb7e1e476f6c6950709fcf020c3d587f1b699` (nhánh `develop`).

---

## 2. Kết quả Kiểm thử Hồi quy & Bổ sung

- **Số test trước Phiên 6A:** `78` test cases.
- **Số test bổ sung trong Phiên 6A:** `5` test cases trong `tests/test_tuan4_kiem_thu_tong_the.py`:
  - `test_tuan4_tt_01_monitoring_chi_so_0_va_loi_mot_nguon`: Phân biệt giá trị `0.0` với thiếu datapoint; kiểm tra chế độ thành công toàn phần (`3/3`), lỗi một phần (`2/3`, `75.0%`) và lỗi toàn phần (`0/3`, `0.0%`).
  - `test_tuan4_tt_02_dq_thoi_gian_va_ngoai_khoang_lich_su`: Kiểm tra từ chối timestamp thiếu `Z`, sai định dạng, quá hạn 45 ngày và nằm ngoài khoảng ngày Historical Backfill.
  - `test_tuan4_tt_03_idempotency_chay_lai_nhieu_lan`: Kiểm tra `luu_jsonl_idempotent_cuc_bo` không tạo bản ghi trùng ID khi chạy lặp lại với cùng đầu vào và batch chồng lấn.
  - `test_tuan4_tt_04_monitoring_loi_aws_api_sns_va_cw`: Kiểm tra `_gui_metric_cloudwatch` xử lý `ClientError` (`AccessDenied`) an toàn, không làm sập Lambda giám sát.
  - `test_tuan4_tt_05_dashboard_js_loc_thoi_gian_va_nguon`: Chạy `dashboard/js/app.js` trực tiếp trên Node.js (`vm`) kiểm chứng `locTheoThoiGian` (`24h`, `all`), `locTheoNguon` và `dinhDangSo(null)`.
- **Tổng kết quả `pytest -v`:** **83/83 PASSED** (0 FAILED, 0 SKIPPED).
- **Kiểm tra tĩnh & cú pháp:**
  - `python -m compileall -q src tests scripts`: exit `0`.
  - `cfn-lint` (`weathercloud-tuan2.yaml`, `weathercloud-tuan3.yaml`, `weathercloud-tuan4.yaml`): exit `0`.
  - `python -m json.tool` (`pipeline-state-machine.json`, `lifecycle-tuan4.json`, `dashboard/data/latest.json`): exit `0`.
  - `node --check dashboard/js/app.js`: exit `0`.
  - `git diff --check`: exit `0`.
  - `pip check`: `No broken requirements found`.

---

## 3. Độ bao phủ mã nguồn (Coverage — đo trong venv độc lập)

Đã tạo virtual environment tạm ngoài repository (`%TEMP%\wc-cov-venv`) cài `requirements.txt`, `pyyaml` và `pytest-cov` (giữ nguyên `.venv` dùng chung, đã xóa `.coverage` và thư mục tạm sau khi đo):

- **Phạm vi `src/` (`83 passed in 4.80s`):**
  - Tổng số dòng lệnh (`Stmts`): `593` (chưa bao phủ `Miss`: `93` → **Line Coverage: 84,32%**).
  - Tổng số nhánh (`Branch`): `196` (chưa đủ nhánh `BrPart`: `22`).
  - **Tổng hợp `pytest-cov` (Line + Branch):** **81%**.
  - Các module cao: `base_adapter.py` (`98%`), `lambda_thu_thap.py` (`95%`), `giam_sat_du_lieu.py` (`92%`), `canh_bao_sns.py` (`91%`), `cau_hinh.py` (`88%`), `chuan_hoa.py` (`88%`), `kiem_tra_chat_luong.py` (`86%`).
  - Các module thấp: `visual_crossing.py` (`35%`), `open_meteo.py` (`38%`), `openweather.py` (`40%`), `lambda_chuan_hoa.py` (`73%`), `luu_tru.py` (`75%`) — chủ yếu là các nhánh gọi API/S3/xử lý lỗi ở adapter chưa được mock toàn bộ.
- **Phạm vi `scripts/` (`83 passed in 4.36s`):**
  - Tổng `Stmts`: `471` (`Miss`: `186` → Line Coverage `60,51%`), `Branch`: `162` (`BrPart`: `21`), **tổng hợp `pytest-cov`: 57%** (`cau_hinh_s3_lifecycle.py` `80%`, `xuat_dashboard_tu_aws.py` `77%`, `dong_goi_lambda.py` `74%`, `thu_thap_lich_su.py` `54%`, `thu_thap_hien_tai.py` `0%`).
- **Giới hạn:** Số liệu coverage Python trên chỉ phản ánh `src/` và `scripts/`, **không** đại diện cho độ bao phủ frontend JavaScript hoặc hạ tầng AWS.

---

## 4. Hạn chế và Công việc tiếp theo (Phiên 6B)

- **Chưa kiểm chứng trong Phiên 6A:** Thực thi tích hợp end-to-end toàn bộ pipeline trên AWS sau khi tắt EventBridge, chạy kiểm chứng lại Glue ETL & Athena trên tập dữ liệu mới nhất (bao gồm dữ liệu phát sinh từ 3 chu kỳ SLA).
- **Vấn đề ghi nhận:** Không phát hiện lỗi P0/P1 mới trong mã nguồn. Chỉ ghi nhận giới hạn môi trường Learner Lab (`LabRole`) và thiếu `pytest-cov` trong `.venv`.
