# Đánh giá Tổng thể theo Rubric 100 điểm (Tuần 4 — Phiên 8)

> [!NOTE]
> Tệp `Student_Project_Guide_and_Rubric.docx` không có mặt trong workspace tại thời điểm kiểm tra. Bảng đánh giá dưới đây đối chiếu theo **9 tiêu chí (100 điểm)** do đề bài Phiên 8 cung cấp và kết quả triển khai thực tế của dự án; đây là **điểm dự kiến tham chiếu**, không phải điểm chấm chính thức của giảng viên.

---

## 1. Bảng Điểm Dự kiến Qua 4 Mốc (Trước 8A → Sau 8A → Sau 8B → Sau 8C)

| STT | Tiêu chí | Tối đa | Sau 8A | Sau 8B | Sau 8C | Căn cứ & Cải tiến thực tế tại 8C | Hạn chế còn lại |
|---|---|---:|---:|---:|---:|---|---|
| 1 | **Architecture** | 15 | 14,5 | 14,5 | **14,5** | Đối chiếu nhất quán Draw.io/PNG/PDF, Well-Architected, CFN & Dashboard. | `LabRole` dùng chung Learner Lab. |
| 2 | **AWS Implementation** | 25 | 23,5 | 23,5 | **23,5** | Đầy đủ pipeline thực tế, S3 422 objects, Dashboard 4 viewports (`390–1440 px`) `overflow=false`. | EventBridge DLQ chưa live fault test; Lifecycle `< 90` ngày; Dashboard snapshot cục bộ. |
| 3 | **Automation & Reproducibility** | 10 | 9,5 | 10,0 | **10,0** | CI YAML cross-platform (`CI_YAML_CROSSPLATFORM_OK`), `deployment-guide.md`, clean clone `103/103` PASS. | CI run trên GitHub chờ sau push; chưa deploy AWS account mới. |
| 4 | **Security & Compliance** | 10 | 9,0 | 9,5 | **10,0** | `AST_SECURITY_ISSUES=[]`, `pip-audit` `0` lỗ hổng (runtime & dev), 4 IAM JSON policies hợp lệ, secret scan sạch. | Policy mẫu chỉ là tham chiếu Production (`LabRole` Learner Lab). |
| 5 | **Testing & Monitoring** | 10 | 9,5 | 9,5 | **10,0** | **103/103 pytest PASS**, `src/` **95,44%** (`96,96%` line), `scripts/` **85%** (`88,10%` line), Idempotency + EventBridge DLQ + Dashboard 4 viewports. | SLA `n=3`; chưa live replay AWS. |
| 6 | **Cost Management & Cleanup** | 10 | 9,5 | 9,5 | **9,5** | Nhất quán A (`~$6,31`) & B (`~$6,73`), `$0,3508`, `372` delete markers, Recovery Runbook. | Cleanup chưa thực thi để giữ tài nguyên bảo vệ (`CLEANUP NOT EXECUTED`). |
| 7 | **Report** | 10 | 6,0 | 6,0 | **6,0** | Đủ tài liệu kỹ thuật + Maximum Quality Audit. | **Phụ thuộc Phiên 9** (Báo cáo cuối kỳ 15–30 trang). |
| 8 | **Video Demo** | 5 | 0,0 | 0,0 | **0,0** | Chưa quay video demo. | **Phụ thuộc Phiên 9**. |
| 9 | **Process & AI Usage** | 5 | 4,0 | 4,0 | **4,0** | Minh bạch worklog 1–3 & `ai-usage.md`. | **Phụ thuộc Phiên 9** (Worklog Tuần 4 & AI cuối kỳ). |
| | **TỔNG CỘNG** | **100** | **85,5** | **86,5** | **87,5** | **Khối kỹ thuật đạt 77,5 / 80** *(loại trừ 20 điểm Phiên 9)*. | Hoàn thiện Phiên 9 + CI run sau push để hướng tới **95–98/100**. |

### Phân loại Điểm & Rủi ro Trừ điểm
1. **Điểm có căn cứ từ sản phẩm hiện tại:** `77,5 / 80` (kỹ thuật) + `10,0 / 20` (tài liệu/quy trình hiện có) = **`87,5 / 100`**.
2. **Điểm phụ thuộc CI run sau push & live test (nếu phê duyệt):** Xác minh GitHub Actions run thật trên commit đã push.
3. **Điểm phụ thuộc Phiên 9 & Giảng viên:** `12,5` điểm còn lại thuộc Báo cáo tổng kết cuối kỳ (`+4`), Video Demo (`+5`), Worklog/AI Tuần 4 (`+1`) và vấn đáp thực tế (`2,5` điểm chênh lệch còn lại do giới hạn Learner Lab: `LabRole`, EventBridge DLQ chưa fault-test live, chưa cleanup trước khi bảo vệ).

---

## 2. Bảng Truy vết Yêu cầu Chức năng & Phi chức năng

### 2.1. Yêu cầu Chức năng (21/21 hạng mục)

| Hạng mục | Trạng thái | Thành phần / Tài liệu đối chiếu |
|---|---|---|
| Thu thập Open-Meteo, OpenWeather, Visual Crossing | Đạt | `src/ingestion/*.py`, `scripts/thu_thap_*.py` |
| Lưu dữ liệu `raw/` | Đạt | `src/storage/luu_tru.py`, S3 `raw/` (`52` objects) |
| Chuẩn hóa dữ liệu (UTC, metric, giữ `null`) | Đạt | `src/transformation/chuan_hoa.py` |
| Kiểm tra chất lượng & `quarantine/` | Đạt | `src/validation/kiem_tra_chat_luong.py`, S3 `quarantine/` (`5` objects) |
| Chống trùng lặp (`id_ban_ghi`) | Đạt | `kiem_tra_lo_du_lieu`, `luu_jsonl_idempotent_cuc_bo` |
| Điều phối AWS Step Functions | Đạt | `weathercloud-pipeline`, `infrastructure/step-functions/pipeline-state-machine.json` |
| Lập lịch EventBridge 60 phút | Đạt (đang `DISABLED`) | `weathercloud-lich-thu-thap-60p` (`rate(60 minutes)`) |
| Retry / Catch | Đạt | State Machine `MaxAttempts: 3`, `BackoffRate: 2.0`, `Catch -> GuiVaoSQSDLQ` |
| Pipeline SQS DLQ & EventBridge Delivery DLQ | Đạt | `weathercloud-dlq` (đã test thực tế), `weathercloud-eventbridge-dlq` (cấu hình CFN) |
| Cảnh báo SNS Email | Đạt | `weathercloud-canh-bao-topic` (`24110036@student.hcmute.edu.vn` Confirmed) |
| Giám sát AQI & Data Freshness (`>90p`) | Đạt | `src/monitoring/giam_sat_du_lieu.py` |
| CloudWatch Custom Metrics & 5 Alarms | Đạt | Namespace `WeatherCloud/Pipeline`, 5 Alarms trong `weathercloud-tuan3.yaml` |
| Pipeline Health Dashboard | Đạt | `WeatherCloud-Pipeline-Dashboard` (`weathercloud-tuan4.yaml`, 12 widgets) |
| S3 Lifecycle 90 ngày | Đạt | `infrastructure/s3/lifecycle-tuan4.json`, 2 Rules Enabled (`>128 KiB -> STANDARD_IA`) |
| AWS Glue ETL, Data Catalog & Athena SQL | Đạt | `weathercloud-etl-tong-hop`, `weathercloud_db` (4 tables), `weathercloud-workgroup` |
| Weather & Air Quality Dashboard | Đạt (Local Snapshot) | `dashboard/index.html`, `dashboard/js/app.js`, `scripts/xuat_dashboard_tu_aws.py` |

### 2.2. Yêu cầu Phi chức năng (10/10 hạng mục)

| Tiêu chí | Mục tiêu & Thực tế ghi nhận | Giới hạn |
|---|---|---|
| Data Completeness | Mục tiêu ≥ 95%; Backfill Tuần 2 đạt `98,33%`, 3 chu kỳ SLA đạt `100%` (`12/12`) | SLA mới đo trên `n=3` chu kỳ. |
| Data Quality | Mục tiêu ≥ 98%; Phiên 6B đạt `100%` (`4/4` bản ghi hợp lệ) | Quy mô kiểm thử ngắn hạn. |
| Execution Success Rate | Mục tiêu ≥ 99%; 3/3 chu kỳ tự động `SUCCEEDED` (`100%`) | Không dùng `n=3` để khẳng định độ tin cậy dài hạn. |
| Data Freshness | Mục tiêu ≤ 65 phút; End-to-End Latency trung bình `16,814 giây` | Đo trên 3 chu kỳ liên tiếp. |
| Tần suất thu thập | `60 phút/lần` (`rate(60 minutes)`) | Hiện để `DISABLED` ngoài lúc đo SLA để tiết kiệm chi phí. |
| Bảo mật dữ liệu | SSE-S3, Block Public Access, Secrets Manager, `pip-audit` sạch | `LabRole` do AWS Academy quản lý. |
| Khả năng tái triển khai | CFN `tuan3`/`tuan4` + clean clone `97/97` pytest PASS | Tuần 1–2 tạo trực tiếp; chưa deploy lại trên AWS account mới. |
| Khả năng mở rộng | Serverless + Parquet Partition + đánh giá Kịch bản C | Glue cần chuyển sang incremental khi dữ liệu lớn. |
| Tối ưu chi phí | Cost Explorer `$0,3508 USD`, Log 14d, Lifecycle 90d, Glue On-demand | Chưa đủ 90 ngày để đo tiết kiệm `STANDARD_IA`. |
| Khả năng giám sát | 8 Custom Metrics, 5 Alarms, 2 Dashboards, SNS Email | Dashboard thời tiết là snapshot cục bộ. |
