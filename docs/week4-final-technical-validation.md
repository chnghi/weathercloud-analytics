# Báo cáo Kiểm định Kỹ thuật Cuối cùng — Tuần 4, Phiên 8F

**Dự án:** WeatherCloud Analytics
**Sinh viên:** Châu Hữu Nghị — MSSV: `24110036`
**Trạng thái hiện tại:** **Hoàn thành Giai đoạn 8F-A (Offline) & Giai đoạn 8F-B (AWS Live Reliability Validation — Đã cleanup toàn bộ tài nguyên test tạm)**.

---

## 1. Baseline Kỹ thuật & Kiểm kê Tài nguyên AWS Read-Only

- **Baseline Git:** Nhánh `develop`, Commit 13 (`696b012c475ce5bf03f0fa1ea5fe9e969e7be98c`), GitHub Actions Run `52147462693` **SUCCESS** trên `ubuntu-latest`.
- **Kiểm kê trực tiếp AWS (`profile=learnerlab`, `us-east-1`, Account `975049902909`):**
  - **S3 Bucket:** `weathercloud-analytics-hcm-20261210` — Versioning `Enabled`, Block Public Access `4/4`, Encryption `AES256`, `2` Lifecycle Rules `Enabled` (`weathercloud-raw-transition-90d`, `weathercloud-processed-transition-90d`).
  - **Compute & Orchestration:** `3` Lambda (`weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`, `weathercloud-giam-sat`), Step Functions `weathercloud-pipeline`, EventBridge `weathercloud-lich-thu-thap-60p` (`DISABLED`, `rate(60 minutes)`).
  - **Messaging & Monitoring:** `2` SQS DLQ (`weathercloud-dlq`, `weathercloud-eventbridge-dlq`), SNS `weathercloud-canh-bao-topic`, `5` CloudWatch Alarms, Dashboard `WeatherCloud-Pipeline-Dashboard`, `8` Custom Metrics (`WeatherCloud/Pipeline`), `5` Log Groups retention `14` ngày.
  - **Analytics & IaC & Secrets:** Glue DBs (`weathercloud_db`, `weathercloud_benchmark`), Glue Job `weathercloud-etl-tong-hop`, Athena WorkGroup `weathercloud-workgroup`, CloudFormation (`weathercloud-tuan3` `UPDATE_COMPLETE`, `weathercloud-tuan4` `CREATE_COMPLETE`), Secrets Manager metadata `weathercloud/api-keys` (không truy xuất giá trị bí mật).

---

## 2. Kết quả Kiểm thử Độ tin cậy AWS (Phiên 8F-B — Thực nghiệm Live)

| Hạng mục kiểm thử | Trạng thái & Kết quả thực tế | Minh chứng & Giới hạn |
|---|---|---|
| **1. EventBridge Delivery DLQ Live Fault Test** | **PASS** — Custom Bus `weathercloud-test-8f-bus`, Rule `weathercloud-test-8f-rule`, Target không tồn tại (`weathercloud-test-8f-missing-target`, `Retry=1`), gửi `1` event (`event_id: c21a22eb-17c3-df26-1c14-e00b0eb1d0d8`, `correlation_id: 8f-eb-dlq-001`). DLQ test `weathercloud-test-8f-dlq` nhận `1` message (`MessageId: 26d38a53-a5c9-4878-b37f-2ae848570146`) kèm `ERROR_CODE=NO_RESOURCE` (`NonExistentQueue`). | Ảnh [59](file:///d:/CloudComputing/WeatherCloud-Analytics/evidence/week-04/github-public/59-eventbridge-delivery-test-rule.png), [60](file:///d:/CloudComputing/WeatherCloud-Analytics/evidence/week-04/github-public/60-eventbridge-delivery-dlq-message.png). Đã cleanup 100%; `weathercloud-dlq` (`1`) & `weathercloud-eventbridge-dlq` (`0`) không bị ảnh hưởng. |
| **2. Live Idempotency Verification** | **PASS (Processing + Storage-level)** — Dùng chính `chuan_hoa_open_meteo_khong_khi` + `kiem_tra_lo_du_lieu` ghi vào prefix cô lập `test-8f/idempotency/open_meteo_20261208.jsonl`: Lần 1 (`1` record, SHA-256 `bf110e24e5d7...`), Replay y nguyên (`1` record, `trung_lap_removed=1`, SHA-256 giống hệt, `2` S3 versions), Replay cùng ID đổi trường (`1` record giữ bản ghi đầu, `trung_lap_removed=1`, `3` S3 versions). | Ảnh [61](file:///d:/CloudComputing/WeatherCloud-Analytics/evidence/week-04/github-public/61-idempotency-replay-verification.png). Ghi nhận *idempotent processing* (không chứng minh *exactly-once delivery*); S3 Versioning sinh thêm version khi ghi đè. Đã cleanup 3 versions. |
| **3. S3 Versioning Recovery Live Test** | **PASS** — Trên `test-8f/versioning/sample.json`: tạo V1 (`52b19454cb12...`, `0VdcX7S...`), ghi V2 (`f88fbf480cd4...`, `XM17j8v...`), xóa tạo Delete Marker (`sjAoMqR...`), phục hồi V1 qua `CopyObject` mất **`613,46 ms`**, đọc lại khớp **`100%` SHA-256 V1**. | Ảnh [62](file:///d:/CloudComputing/WeatherCloud-Analytics/evidence/week-04/github-public/62-s3-versioning-recovery-versions.png). Không suy diễn đáp ứng RTO/RPO Production từ 1 phép thử nhỏ. Đã cleanup 3 versions + 1 delete marker. |
| **4. Cost Explorer Cuối kỳ (`2026-12-01` → `2026-12-28` exclusive)** | **PASS** — `1` lần gọi `GetCostAndUsage` (`UnblendedCost`, `USD`, `Estimated: true`): tổng các nhóm dịch vụ **`$0,350774 USD`** (làm tròn Console **`$0,35`**). | Ảnh [63](file:///d:/CloudComputing/WeatherCloud-Analytics/evidence/week-04/github-public/63-cost-explorer-final-total.png). Chưa phản ánh độ trễ billing cuối ngày 27/12 + chi phí ước tính 8F-B (`< $0,02 USD`). |

- **SLA & Reliability Review (Bảo toàn):** `3/3` chu kỳ EventBridge liên tiếp `SUCCEEDED`, `12/12` bản ghi hợp lệ, Execution Duration TB `8,303s`, E2E Latency TB `16,814s`, Freshness Max `45,482` phút. Ghi nhận giới hạn cỡ mẫu `n=3` (không suy diễn uptime dài hạn).

---

## 3. Kiến trúc Đề xuất Production, 11 ADRs & Well-Architected

- **Sơ đồ Production đề xuất (tách biệt Learner Lab):** [weathercloud-production-architecture.drawio](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/architecture/weathercloud-production-architecture.drawio), [weathercloud-production-architecture.png](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/architecture/weathercloud-production-architecture.png), [weathercloud-production-architecture.pdf](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/architecture/weathercloud-production-architecture.pdf).
- **11 Architecture Decision Records:** [docs/architecture/decisions/README.md](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/architecture/decisions/README.md).
- **Đánh giá 6 trụ cột AWS Well-Architected:** [docs/architecture/well-architected-review.md](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/architecture/well-architected-review.md).

---

## 4. Chi phí, Lifecycle 90 ngày & Cleanup Dry-Run

- **Báo cáo chi phí cập nhật:** [docs/week4-cost-optimization-report.md](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/week4-cost-optimization-report.md) (tách biệt Cost Explorer `$0,3508` với dự báo 30 ngày Kịch bản A/B/C/D và ngân sách `<= $0,10` cho 8F-B).
- **Lifecycle 90 ngày:** Đã xác minh read-only `2` Rules vẫn `Enabled`; chuyển lớp thực tế chưa xảy ra do dữ liệu chưa đủ 90 ngày tuổi.
- **Script kiểm kê & Cleanup Dry-Run:** [scripts/kiem_ke_va_don_dep_aws.py](file:///d:/CloudComputing/WeatherCloud-Analytics/scripts/kiem_ke_va_don_dep_aws.py) — `CLEANUP NOT EXECUTED — WAITING FOR STUDENT APPROVAL AFTER PROJECT DEFENSE`.

---

## 5. Minh chứng Khắc phục CI Đa nền tảng (`55`–`58`)

- [55-ci-commit11-failure.png](file:///d:/CloudComputing/WeatherCloud-Analytics/evidence/week-04/github-public/55-ci-commit11-failure.png): Commit 11 (`7596a32`, Run `52143408924`) lỗi phụ thuộc snapshot `dashboard/data/latest.json` bị `.gitignore`.
- [56-ci-commit12-failure.png](file:///d:/CloudComputing/WeatherCloud-Analytics/evidence/week-04/github-public/56-ci-commit12-failure.png): Commit 12 (`33cc443`, Run `52144992436`) đã bỏ phụ thuộc `latest.json`, phát hiện lệch SHA-256 LF/CRLF giữa Windows và Linux.
- [57-ci-commit13-success.png](file:///d:/CloudComputing/WeatherCloud-Analytics/evidence/week-04/github-public/57-ci-commit13-success.png): Commit 13 (`696b012`, Run `52147462693`) chuẩn hóa LF + `.gitattributes`, **CI Linux thành công `100%` (`122/122` pytest, artifact `weathercloud-coverage-reports`)**.
- [58-ci-forecasting-failure-recovery.png](file:///d:/CloudComputing/WeatherCloud-Analytics/evidence/week-04/github-public/58-ci-forecasting-failure-recovery.png): Chuỗi lịch sử GitHub Actions thể hiện quá trình khắc phục trung thực từ lỗi đến thành công.
