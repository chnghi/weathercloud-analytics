# Báo cáo Kiểm định Chất lượng Toàn diện (Maximum Quality Audit — Tuần 4 Phiên 8C)

## 1. Phạm vi & Baseline Phiên 8B
- **Phạm vi:** Kiểm định độc lập trên toàn bộ mã nguồn (`src/`, `scripts/`, `dashboard/`), hạ tầng (`infrastructure/`, `.github/workflows/ci.yml`), tài liệu (`docs/`, `README.md`), kiểm thử, bảo mật và khả năng tái triển khai.
- **Baseline Phiên 8B:** `101/101` pytest PASS, `src/` `95,44%` Combined (`96,96%` Line), `scripts/` `80,03%` Combined (`84,55%` Line), `40` ảnh minh chứng, `86,5/100` Rubric (`76,5/80` kỹ thuật).

---

## 2. Danh sách Phát hiện theo Mức độ (P0 – P3)

| Mức | Phát hiện | Trạng thái tại Phiên 8C | Mức độ ảnh hưởng |
|---|---|---|---|
| **P0** | Hardcoded secrets / lộ key / mất dữ liệu S3 `curated/` (`372` delete markers) | **0 lỗi (An toàn):** Secret scan sạch, `AST_SECURITY_ISSUES=[]`, `0` partition `curated/` mất Parquet hiện hành. | Không có |
| **P1** | `scripts/thu_thap_lich_su.py` còn coverage thấp (`70%`) và thiếu kiểm thử backfill error/idempotency nội dung mới | **Đã khắc phục:** Bổ sung `2` test (`test_idempotency_noi_dung_moi_ghi_de_sach_va_giu_ban_ghi_khac`, `test_thu_thap_lich_su_helpers_va_loi_api`) → **103/103 PASS**, `scripts/` đạt **88,10% Line / 85% Combined**. | Nâng trực tiếp tiêu chí Testing |
| **P1** | Thiếu Runbook phục hồi S3 Versioning khi có noncurrent versions / delete markers | **Đã khắc phục:** Bổ sung Mục 4 vào [cleanup-guide.md](cleanup-guide.md). | Nâng Reliability & Cleanup |
| **P1** | Kiểm chứng Dashboard đa kích thước màn hình (`390px`, `768px`, `1280px`, `1440px`) | **Đã xác minh:** `0` overflow ngang trên cả 4 viewports, `0` lỗi JS, lọc `Open-Meteo` hoạt động đúng. | Xác minh thực tế UI |
| **P2** | EventBridge Delivery DLQ (`weathercloud-eventbridge-dlq`) chưa live fault test; SLA `n=3` chu kỳ | **Ghi nhận giới hạn + lập phương án:** Không tự chạy live fault test khi chưa có phê duyệt riêng. | Ảnh hưởng nhẹ AWS Implementation |
| **P3** | `LabRole` Learner Lab chưa đạt Least Privilege; Dashboard là Local Snapshot; Cleanup chưa chạy trước bảo vệ | **Đã có thiết kế Production** ([least-privilege-design.md](security/least-privilege-design.md)) & giữ nguyên môi trường phục vụ bảo vệ. | Đề xuất Production |

---

## 3. Kết quả Kiểm thử, Bảo mật, Tái triển khai & Dashboard

- **Kiểm thử (sau Phiên 8C):** **`103/103` pytest PASS** (`0` FAIL, `0` SKIP); `src/` **95,44% Combined** (`96,96%` Line, `18` miss); `scripts/` **85% Combined** (`88,10%` Line, `67` miss).
- **Bảo mật tĩnh & Dependencies:**
  - `AST_SECURITY_ISSUES=[]` (`0` `eval`/`exec`/`shell=True`/bare `except:` trên `src/` & `scripts/`).
  - `pip-audit -r requirements.txt` & `pip-audit -r requirements-dev.txt`: `No known vulnerabilities found`.
  - `4/4` JSON policies trong [least-privilege-design.md](security/least-privilege-design.md) hợp lệ (`IAM_JSON_POLICIES_OK`).
  - Secret scan sạch trên toàn bộ tệp Phiên 8A/8B/8C.
- **CI & Tái triển khai:** `CI_YAML_CROSSPLATFORM_OK` (không chứa backslash Windows), mô phỏng chạy toàn bộ các bước CI trên **clean clone + venv mới ngoài repository** đều PASS (`103/103`, `src/` >= 90%, `scripts/` >= 70%, `cfn-lint`, `compileall`, `node --check`, `pip check`). *Trạng thái GitHub Actions run thật: chờ xác minh sau khi push.*
- **Dashboard (Chrome DevTools MCP với `dashboard/data/latest.json`):** Kiểm tra trực tiếp trên 4 viewports `390x844` (`scrollW=375`), `768x1024` (`scrollW=753`), `1280x800` (`scrollW=1265`), `1440x900` (`scrollW=1425`) đều `overflow: false`, không có lỗi JS, chỉ duy nhất `404 /favicon.ico` vô hại.
- **Trạng thái AWS:** Phiên Learner Lab hết hạn từ `21:48` (`voc-cancel-cred`), nên không thực hiện truy vấn AWS mới tại 8C; mốc xác minh gần nhất tại Phiên 8A xác nhận EventBridge `weathercloud-lich-thu-thap-60p` đang `DISABLED`.

---

## 4. Phương án Live Test Cần Phê duyệt Riêng (Chưa thực hiện)

1. **Live Fault Test cho EventBridge Delivery DLQ:** Tạo Rule tạm `weathercloud-test-eb-dlq` + Target bị từ chối quyền + SQS DLQ tạm trong `us-east-1`, kích hoạt 1 sự kiện lỗi, xác minh message trong DLQ tạm và xóa ngay sau test (chi phí dự kiến `< $0,001`, thời lượng ~`5` phút). **Không chạm vào Rule/State Machine/DLQ hiện hành.**
2. **Live Idempotency Test cô lập:** Chạy `lambda_chuan_hoa` 2 lần trên prefix thử nghiệm `test-idempotency/` (không ghi đè `processed/`), đối chiếu `id_ban_ghi` và xóa prefix thử nghiệm sau kiểm tra (chi phí `< $0,001`, thời lượng ~`5` phút).

---

## 5. Đánh giá Rubric & Công việc Còn lại (Phiên 9)

- **Điểm tự đánh giá sau Phiên 8C:** **`87,5 / 100`** (trong đó **khối kỹ thuật đạt `77,5 / 80`**).
- **Công việc còn lại tại Phiên 9:** Hoàn thiện Báo cáo tổng kết cuối kỳ (`15–30` trang), quay Video Demo (`<= 10` phút), chốt Worklog Tuần 4 & Khai báo AI cuối kỳ, và xác minh GitHub Actions run thật sau khi được cấp quyền push.
