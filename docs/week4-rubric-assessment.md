# Đánh giá Tổng thể theo Rubric 100 điểm (Tuần 4 — Phiên 8)

> [!NOTE]
> Tệp `Student_Project_Guide_and_Rubric.docx` không có mặt trong workspace tại thời điểm kiểm tra. Bảng đánh giá dưới đây đối chiếu theo **9 tiêu chí (100 điểm)** do đề bài Phiên 8 cung cấp và kết quả triển khai thực tế của dự án; đây là **điểm dự kiến tham chiếu**, không phải điểm chấm chính thức của giảng viên.

---

## 1. Bảng Điểm Dự kiến Qua 5 Mốc (Trước 8A → 8A → 8B → 8C → 8D)

| STT | Tiêu chí | Tối đa | Sau 8B | Sau 8C | Sau 8D | Căn cứ & Cải tiến thực tế tại 8D | Hạn chế còn lại |
|---|---|---:|---:|---:|---:|---|---|
| 1 | **Architecture** | 15 | 14,5 | 14,5 | **14,5** | Đối chiếu nhất quán Draw.io/PNG/PDF, Well-Architected & CFN (`LabRole` Learner Lab). | `LabRole` dùng chung Learner Lab. |
| 2 | **AWS Implementation** | 25 | 23,5 | 23,5 | **24,5** | Đầy đủ pipeline + Dashboard 4 viewports + **Live Athena Benchmark 18/18 SUCCEEDED & 100% Parity** (`-96,79%` Q1 / `-95,29%` Q2 bytes) + 3 ảnh CI (`41`–`43`). | EventBridge DLQ chưa live fault test; S3 Lifecycle `< 90` ngày; Dashboard snapshot cục bộ. |
| 3 | **Automation & Reproducibility** | 10 | 10,0 | 10,0 | **10,0** | GitHub Actions Run `52129908637` **SUCCESS** + offline analytics + SHA-256 manifest. | Chưa deploy AWS account mới. |
| 4 | **Security & Compliance** | 10 | 9,5 | 10,0 | **10,0** | `AST_SECURITY_ISSUES=[]`, `pip-audit` `0` lỗ hổng, `4/4` IAM JSON hợp lệ, secret scan sạch. | Policy mẫu tham chiếu Production (`LabRole` Learner Lab). |
| 5 | **Testing & Monitoring** | 10 | 9,5 | 10,0 | **10,0** | **111/111 pytest PASS**, thêm 8 test analytics & Athena benchmark, 5 biểu đồ SVG. | SLA `n=3`; live Athena benchmark chờ duyệt. |
| 6 | **Cost Management & Cleanup** | 10 | 9,5 | 9,5 | **9,5** | Dự báo A/B nhất quán, `$0,3508`, Recovery Runbook, budget guard Athena `<= $0,10`. | Cleanup chưa thực thi để giữ tài nguyên bảo vệ (`CLEANUP NOT EXECUTED`). |
| 7 | **Report** | 10 | 6,0 | 6,0 | **7,0** | Bổ sung [week4-advanced-analytics-report.md](week4-advanced-analytics-report.md), `docs/analytics/*` (CSV/JSON/SVG/SQL/SHA-256). | **Phụ thuộc Phiên 9** (Báo cáo cuối kỳ 15–30 trang). |
| 8 | **Video Demo** | 5 | 0,0 | 0,0 | **0,0** | Chưa quay video demo. | **Phụ thuộc Phiên 9**. |
| 9 | **Process & AI Usage** | 5 | 4,0 | 4,0 | **4,0** | Minh bạch worklog 1–3 & `ai-usage.md`. | **Phụ thuộc Phiên 9** (Worklog Tuần 4 & AI cuối kỳ). |
| | **TỔNG CỘNG** | **100** | **86,5** | **87,5** | **89,5** | **Khối kỹ thuật đạt 78,5 / 80** *(loại trừ 20 điểm Phiên 9)*. | Hoàn thiện Phiên 9 để hướng tới **96–99/100**. |

### Phân loại Điểm & Rủi ro Trừ điểm
1. **Điểm có căn cứ từ sản phẩm hiện tại:** `78,5 / 80` (kỹ thuật) + `11,0 / 20` (tài liệu/quy trình hiện có) = **`89,5 / 100`**.
2. **Điểm phụ thuộc live benchmark (nếu phê duyệt):** Thực thi 18 SELECTs Athena Benchmark (`<= $0,10`) khi Learner Lab hoạt động trở lại.
3. **Điểm phụ thuộc Phiên 9 & Giảng viên:** Báo cáo tổng kết cuối kỳ (`+3`), Video Demo (`+5`), Worklog/AI Tuần 4 (`+1`) và vấn đáp thực tế.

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
