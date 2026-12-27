# Báo cáo Cải tiến Chất lượng & Khắc phục Thiếu sót (Tuần 4 — Phiên 8)

## 1. Khắc phục Dependencies & Kiểm chứng Cài đặt Sạch

- **Vấn đề phát hiện ở Phiên 6A:** `requirements.txt` thiếu `PyYAML`, gây `ModuleNotFoundError` khi chạy các bài test đọc CloudFormation YAML trong môi trường Python mới.
- **Khắc phục đã thực hiện:**
  - Quét toàn bộ imports trên `src/`, `scripts/`, `tests/`.
  - Bổ sung `PyYAML==6.0.5` vào [requirements.txt](../requirements.txt).
  - Tạo [requirements-dev.txt](../requirements-dev.txt) tách riêng công cụ kiểm tra/phát triển (`cfn-lint==1.63.0`, `pip-audit==2.10.1`, `pytest-cov==7.1.0`).
  - Xác nhận [dong_goi_lambda.py](../scripts/dong_goi_lambda.py) chỉ đóng gói `("requests", "jsonschema", "python-dotenv")`, không đưa `PyYAML` hay test dependencies vào Lambda ZIP.
- **Kiểm chứng từ bản clone sạch + venv mới hoàn toàn ngoài repository:**
  - `pip install -r requirements.txt` → `pip check`: `No broken requirements found.`
  - `pytest -q`: **`97 passed in 3.81s`** (`exit = 0`).
  - `compileall -q src scripts tests`: `exit = 0`.
  - `node --check dashboard/js/app.js`: `exit = 0`.
  - Đã xóa thư mục tạm sau khi kiểm tra. *(Lưu ý: chứng minh khả năng cài đặt và chạy kiểm thử local, không phải tái triển khai cloud sang AWS account mới.)*

---

## 2. Bổ sung Kiểm thử & So sánh Code Coverage (Trước vs Sau Phiên 8A–8B)

Bổ sung [test_tuan4_nang_cao_coverage.py](../tests/test_tuan4_nang_cao_coverage.py) (`8` test) và [test_tuan4_eventbridge_dlq_idempotency.py](../tests/test_tuan4_eventbridge_dlq_idempotency.py) (`4` test: EventBridge DLQ CFN, 3x Idempotency replay, `thu_thap_hien_tai.main`, `dong_goi_lambda.main`), nâng tổng số test từ **89** lên **101** (`0` FAIL, `0` SKIP).

### Bảng Coverage Trước & Sau (đo bằng `pytest-cov --cov-branch`)

| Phạm vi / Module | Trước 8A (Combined / Line) | Sau 8B (Combined / Line) | Chênh lệch | Nhánh / Dòng còn thiếu |
|---|---:|---:|---:|---|
| **`src/` (Tổng: 593 stmts, 196 branches)** | **82%** (`84,65%` line, 91 miss) | **95%** (`96,96%` line, 18 miss) | **+13% / +12,31%** | `18` miss stmts, `14` partial branches |
| `src/ingestion/open_meteo.py` | 38% (14 miss) | **100%** (0 miss) | +62% | Không còn |
| `src/ingestion/openweather.py` | 40% (10 miss) | **100%** (0 miss) | +60% | Không còn |
| `src/ingestion/visual_crossing.py` | 35% (12 miss) | **100%** (0 miss) | +65% | Không còn |
| `src/lambda_handlers/lambda_chuan_hoa.py` | 73% (10 miss) | **99%** (0 miss) | +26% | `49->37` (1 nhánh vòng lặp) |
| `src/storage/luu_tru.py` | 75% (16 miss) | **99%** (0 miss) | +24% | `64->62` (dòng trống JSONL) |
| **`scripts/` (Tổng: 563 stmts, 198 branches)** | **63%** (`65,36%` line, 195 miss) | **80%** (`84,55%` line, 87 miss) | **+17% / +19,19%** | Chủ yếu `thu_thap_lich_su.py` (54%) |
| `scripts/cau_hinh_s3_lifecycle.py` | 80% | **92%** | +12% | `20, 31, 157-159, 163` |
| `scripts/danh_gia_sla.py` | 90% | **95%** | +5% | `23, 64->66, 111->109, 170` |
| `scripts/dong_goi_lambda.py` | 74% | **86%** | +12% | `15-34, 105` |
| `scripts/thu_thap_hien_tai.py` | 0% | **90%** | +90% | `107, 115` & một số nhánh rỗng |
| `scripts/xuat_dashboard_tu_aws.py` | 77% | **85%** | +8% | Một số nhánh lỗi phân trang & `__main__` |

---

## 3. Hoàn thiện CI/CD, Tái triển khai, Bảo mật & Chi phí

- **GitHub Actions CI:** Tạo [.github/workflows/ci.yml](../.github/workflows/ci.yml) (`permissions: contents: read`, Python 3.11, Node 22, `pip check`, `pytest`, ngưỡng Combined `src/` >= 90% & `scripts/` >= 70%, `compileall`, `cfn-lint`, `node --check`, JSON validation, upload XML artifacts). *Trạng thái GitHub Actions run: chưa xác minh do chưa push lên remote.*
- **Hướng dẫn Tái triển khai & IAM:** Tạo [deployment-guide.md](deployment-guide.md) (18 bước, tách rõ IaC vs Tuần 1–2 thủ công), [least-privilege-design.md](security/least-privilege-design.md) (`PRODUCTION REFERENCE ONLY`), và cập nhật [README.md](../README.md).
- **Dependency Audit (`pip-audit`):** `No known vulnerabilities found` trên cả `requirements.txt` và `requirements-dev.txt` (`27/12/2026`). Secret scan sạch.
- **Hiệu chỉnh tính nhất quán Dự báo Chi phí 30 ngày:** Trong [week4-cost-optimization-report.md](week4-cost-optimization-report.md), đã hiệu chỉnh **Kịch bản A (Tạm dừng)** từ `$0,95–$1,05` lên **`~$6,31/tháng` trước Free Tier** (`~$0,40/tháng` sau Free Tier) để phản ánh nhất quán toàn bộ tài nguyên cố định (`8` Custom Metrics `$2,40` + `1` Dashboard `$3,00` + `5` Alarms `$0,50` + `1` Secret `$0,40`) tương đồng với **Kịch bản B (`~$6,73/tháng` trước / `~$0,67/tháng` sau Free Tier)**. Số liệu Cost Explorer thực tế `$0,3508 USD` được giữ nguyên vẹn.
- **Minh chứng Tuần 4:** Giữ nguyên **`40` ảnh** (`01`–`40`), không chụp thêm ảnh trùng lặp hình thức.
