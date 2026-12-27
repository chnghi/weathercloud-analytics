# Architecture Decision Records (ADRs) — WeatherCloud Analytics

Tài liệu này tổng hợp 11 quyết định kiến trúc cốt lõi của dự án WeatherCloud Analytics, làm rõ bối cảnh, phương án cân nhắc, đánh đổi (*trade-offs*) và hướng phát triển lên Production.

---

## ADR-01: Chọn Serverless (Lambda + Step Functions) thay vì EC2
- **Bối cảnh:** Pipeline thu thập dữ liệu theo chu kỳ 60 phút (`rate(60 minutes)`), mỗi lượt chạy chỉ mất ~8–17 giây.
- **Phương án cân nhắc:** EC2 `t3.micro` chạy cron (`~$7,50/tháng` 24/7) vs AWS Lambda + Step Functions (trả tiền theo mili-giây thực thi).
- **Quyết định:** Chọn Serverless hoàn toàn.
- **Lợi ích:** Chi phí gần bằng `$0` khi nhàn rỗi, tự động mở rộng, không cần vá OS.
- **Hạn chế & Hướng phát triển:** Bị giới hạn thời gian chạy tối đa 15 phút/Lambda (`timeout` thực tế 60s) và *cold start*; phù hợp chuyển sang ECS Fargate nếu cần xử lý batch lớn dài giờ.

## ADR-02: Dùng AWS Step Functions thay vì chỉ EventBridge + Lambda
- **Bối cảnh:** Pipeline gồm 3 bước tuần tự (`Thu thập` → `Kiểm tra & Chuẩn hóa` → `Giám sát`) cần Retry có backoff và Catch gửi SQS DLQ + SNS.
- **Phương án cân nhắc:** Chuỗi Lambda gọi nhau bất đồng bộ vs Step Functions Standard Workflow.
- **Quyết định:** Chọn Step Functions Standard Workflow (`weathercloud-pipeline`).
- **Lợi ích:** Trạng thái trực quan, `Retry` (`MaxAttempts: 3, BackoffRate: 2.0`), `Catch` bảo toàn ngữ cảnh lỗi sang `weathercloud-dlq` và `weathercloud-canh-bao-topic`.
- **Hạn chế & Hướng phát triển:** Tốn phí theo *state transitions* (`$0,025 / 1.000` transitions sau Free Tier); ở quy mô rất cao (hàng triệu lượt/ngày) có thể cân nhắc Express Workflows.

## ADR-03: Dùng Amazon S3 Data Lake thay vì Amazon RDS
- **Bối cảnh:** Dữ liệu thời tiết & không khí là chuỗi thời gian bán cấu trúc từ 3 API khác nhau, cần lưu cả payload thô (`raw/`) lẫn dữ liệu chuẩn hóa (`processed/`), dữ liệu lỗi (`quarantine/`) và phân tích (`curated/`).
- **Phương án cân nhắc:** RDS PostgreSQL (`~$15+/tháng` chạy 24/7) vs S3 Data Lake (`$0,023/GB/tháng`).
- **Quyết định:** Chọn S3 Data Lake nhiều tầng.
- **Lợi ích:** Chi phí lưu trữ cực thấp, S3 Versioning bảo vệ xóa nhầm, Lifecycle 90 ngày sang `STANDARD_IA`, lưu được dữ liệu thô nguyên bản.
- **Hạn chế & Hướng phát triển:** Không hỗ trợ giao dịch ACID OLTP trực tiếp; nếu cần API truy vấn độ trễ dưới 50ms có thể thêm DynamoDB hoặc RDS cho tầng phục vụ.

## ADR-04: Chọn AWS Glue + Amazon Athena thay vì Redshift
- **Bối cảnh:** Cần phân tích SQL trên dữ liệu lịch sử và tổng hợp Parquet theo nhu cầu (*ad-hoc*).
- **Phương án cân nhắc:** Redshift Cluster/Serverless vs Glue ETL + Athena Serverless (`$5/TB` quét).
- **Quyết định:** Chọn Glue + Athena.
- **Lợi ích:** Không tốn phí duy trì cluster 24/7; Glue chạy on-demand chỉ khi cần nén Parquet.
- **Hạn chế & Hướng phát triển:** Glue job hiện đọc toàn bộ prefix `processed/`; khi dữ liệu tăng lên nhiều năm cần chuyển sang **Glue Job Bookmarks / Incremental ETL**.

## ADR-05: Dùng JSONL ở `processed/` và Parquet ở `curated/`
- **Bối cảnh:** Tầng `processed/` nhận dữ liệu từng giờ từ Lambda, còn tầng `curated/` phục vụ truy vấn phân tích Athena.
- **Quyết định:** `processed/` dùng JSONL (dễ ghi append/idempotent từ Lambda thuần Python không cần `pyarrow`), `curated/` dùng Apache Parquet (nén cột qua Glue ETL).
- **Lợi ích:** Gói Lambda nhẹ (`< 1 MB`), nhưng Athena Benchmark thực tế chứng minh Parquet + Partition Projection giảm **`96,79%`** byte quét (`Q1`) và **`95,29%`** (`Q2`).
- **Hạn chế & Hướng phát triển:** Tốn thêm bước Glue ETL đồng bộ `processed/` → `curated/`.

## ADR-06: Dùng Athena Partition Projection thay vì `MSCK REPAIR TABLE`
- **Bối cảnh:** Bảng phân vùng theo `nam/thang/ngay` cần nhận diện partition mới mà không phải chạy `MSCK REPAIR TABLE` tốn thời gian và dễ lỗi khi nhiều partition.
- **Quyết định:** Bật `projection.enabled = true` trong Glue Data Catalog (`weathercloud_benchmark` và bảng Production).
- **Lợi ích:** Tự suy luận đường dẫn S3 theo ngày tháng ngay lúc truy vấn, giảm độ trễ và loại bỏ chi phí Glue Crawler định kỳ.
- **Hạn chế & Hướng phát triển:** Phải giữ cấu trúc prefix S3 tuân thủ nghiêm mẫu `nam=.../thang=.../ngay=...`.

## ADR-07: Dashboard Hiện Dùng Local Snapshot Thay vì API Trực tiếp
- **Bối cảnh:** AWS Academy Learner Lab có session tạm thời (4 giờ) và hạn chế mở API Gateway/CloudFront công khai ổn định dài hạn.
- **Quyết định:** Xuất snapshot [dashboard/data/latest.json](file:///d:/CloudComputing/WeatherCloud-Analytics/dashboard/data/latest.json) qua `scripts/xuat_dashboard_tu_aws.py` cho Dashboard tĩnh.
- **Lợi ích:** Chi phí `$0`, không phụ thuộc phiên Lab khi chấm bài offline, dễ kiểm thử responsive 4 viewport.
- **Hạn chế & Hướng phát triển:** Không cập nhật tự động theo thời gian thực; ở Production dùng CloudFront + S3 Private Origin + API Gateway/Lambda hoặc S3 Pre-signed/Cognito.

## ADR-08: Thực nghiệm Dự báo Offline trong Phạm vi Đồ án
- **Bối cảnh:** Cần đánh giá bài toán dự báo `pm2_5`, `pm10`, `aqi` trên chuỗi liên tục 720h với Rolling-Origin Backtest và Leakage Audit.
- **Quyết định:** Cài đặt thuần Python (`stdlib`), chạy offline trên snapshot cố định (`docs/forecasting/`).
- **Lợi ích:** Không tăng kích thước Lambda, `0` lỗ hổng `pip-audit`, tái lập deterministic 100% (`SHA256SUMS.txt`).
- **Hạn chế & Hướng phát triển:** Chưa tự động dự báo sau mỗi chu kỳ AWS; ở Production có thể đóng gói thành Step/Lambda hoặc SageMaker Batch Transform chạy định kỳ hàng ngày.

## ADR-09: Sử dụng `LabRole` trên AWS Academy Learner Lab
- **Bối cảnh:** Chính sách của AWS Academy Learner Lab không cho phép sinh viên tạo hoặc gắn IAM Role tùy biến (`iam:CreateRole` bị chặn).
- **Quyết định:** Dùng `LabRole` có sẵn cho Lambda, Step Functions, EventBridge, Glue, đồng thời viết sẵn 4 policy JSON Least-Privilege tham chiếu tại `infrastructure/iam/` cho môi trường Production.
- **Hạn chế:** `LabRole` có quyền rộng hơn mức tối thiểu cần thiết; không đạt Least Privilege thực tế trong Lab.

## ADR-10: Tắt EventBridge Production (`DISABLED`) Ngoài Lúc Đo SLA
- **Bối cảnh:** Ngân sách Learner Lab có giới hạn và đồ án không yêu cầu thu thập 24/7 dài hạn sau khi đã đo SLA.
- **Quyết định:** Đặt `weathercloud-lich-thu-thap-60p` ở trạng thái `DISABLED` sau khi hoàn thành đo 3 chu kỳ SLA liên tiếp.
- **Lợi ích:** Tránh phát sinh chi phí tích lũy ngoài ý muốn và giữ log sạch.
- **Hạn chế:** Dữ liệu mới sau mốc đo chỉ thu thập khi kích hoạt thủ công hoặc bật lại Rule.

## ADR-11: Chưa Thực thi Cleanup Trước Bảo vệ Đồ án
- **Bối cảnh:** Giảng viên cần kiểm tra trực tiếp tài nguyên đang sống trên AWS Console / CLI khi nghiệm thu và bảo vệ.
- **Quyết định:** Ghi nhận `CLEANUP NOT EXECUTED — WAITING FOR STUDENT APPROVAL AFTER PROJECT DEFENSE`, chỉ chuẩn bị sẵn script dry-run và hướng dẫn `docs/cleanup-guide.md`.
- **Hạn chế:** Tài nguyên vẫn tồn tại nhẹ chi phí lưu trữ S3/Secrets Manager đến khi xóa sau bảo vệ.
