# Kiến trúc hệ thống WeatherCloud Analytics
## 1. Tổng quan kiến trúc

WeatherCloud Analytics được thiết kế theo mô hình **Serverless Data Pipeline** trên nền tảng AWS (Region `us-east-1`, môi trường **AWS Learner Lab** sử dụng `LabRole` có sẵn). Hệ thống tự động thu thập dữ liệu thời tiết và chất lượng không khí cho khu vực **TP. Hồ Chí Minh** (`lat=10.8231, lon=106.6297`) với tần suất **60 phút/lần**, đồng thời hỗ trợ thu thập dữ liệu lịch sử **30 ngày**.

Nguyên tắc thiết kế cốt lõi:
- **Lưu trữ theo múi giờ UTC**, hiển thị trên giao diện theo múi giờ **`Asia/Ho_Chi_Minh`** (UTC+7).
- **Tách biệt dữ liệu thời tiết và chất lượng không khí** để đảm bảo tính rõ ràng về đơn vị đo và tiêu chuẩn AQI.
- **Data Lake 3 vùng trên Amazon S3**: `raw/` (dữ liệu thô từ API), `processed/` (dữ liệu đã chuẩn hóa và đạt kiểm tra chất lượng), `quarantine/` (dữ liệu lỗi kèm lý do), cùng `athena-results/` cho kết quả truy vấn.
- **Không dùng giá trị `0` để thay thế dữ liệu thiếu (`null`)**.

---

## 2. Sơ đồ kiến trúc Serverless Data Pipeline

```mermaid
flowchart TB
    subgraph NguonDuLieu["Nguồn dữ liệu bên ngoài"]
        OM["Open-Meteo API<br/>(Thời tiết & Chất lượng không khí)"]
        OW["OpenWeather API<br/>(Air Pollution API)"]
        VC["Visual Crossing API<br/>(Timeline Weather API)"]
    end

    subgraph Dieuphoi["Điều phối & Bảo mật (AWS)"]
        EB["Amazon EventBridge<br/>(Lịch 60 phút/lần)"]
        SM["AWS Secrets Manager<br/>(Lưu API Keys)"]
        SFN["AWS Step Functions<br/>(Retry + Catch)"]
    end

    subgraph XuLy["Xử lý Serverless (AWS Lambda)"]
        L_ING["Lambda Thu thập<br/>(Ingestion)"]
        L_VAL["Lambda Chuẩn hóa &<br/>Data Quality"]
        L_ALT["Lambda Giám sát &<br/>Cảnh báo"]
    end

    subgraph LuuTru["Lưu trữ (Amazon S3)"]
        S3_RAW["s3://bucket/raw/<br/>(JSON gốc)"]
        S3_PROC["s3://bucket/processed/<br/>(JSON chuẩn hóa, Partitioned)"]
        S3_QUAR["s3://bucket/quarantine/<br/>(Dữ liệu lỗi + Lý do)"]
        S3_ATH["s3://bucket/athena-results/"]
    end

    subgraph PhanTich["Phân tích & Truy vấn"]
        GLUE_CAT["AWS Glue Data Catalog"]
        GLUE_ETL["AWS Glue ETL Job<br/>(Tổng hợp & Tối ưu file)"]
        ATH["Amazon Athena"]
    end

    subgraph GiamSat["Giám sát & Cảnh báo"]
        DLQ["Amazon SQS DLQ<br/>(Lưu lỗi sau Retry)"]
        SNS["Amazon SNS<br/>(Cảnh báo lỗi & AQI cao)"]
        CW["Amazon CloudWatch<br/>(Logs, Alarms, Dashboard)"]
    end

    subgraph HienThi["Hiển thị"]
        DASH["Web Dashboard<br/>(HTML/CSS/JS + Chart.js)"]
    end

    EB -->|Kích hoạt định kỳ| SFN
    SFN -->|Bước 1| L_ING
    SM -.->|Đọc API Key| L_ING
    OM -->|HTTPS| L_ING
    OW -->|HTTPS| L_ING
    VC -->|HTTPS| L_ING

    L_ING -->|Lưu raw JSON| S3_RAW
    L_ING -->|Thất bại sau Retry| DLQ
    SFN -->|Bước 2| L_VAL
    S3_RAW -->|Đọc dữ liệu thô| L_VAL

    L_VAL -->|Hợp lệ| S3_PROC
    L_VAL -->|Không hợp lệ| S3_QUAR

    SFN -->|Bước 3| L_ALT
    S3_PROC -->|Kiểm tra AQI & độ tươi| L_ALT
    L_ALT -->|AQI vượt ngưỡng / Stale data| SNS
    DLQ -->|Lỗi pipeline| SNS

    S3_PROC --> GLUE_CAT
    S3_PROC --> GLUE_ETL
    GLUE_ETL --> S3_PROC
    GLUE_CAT --> ATH
    ATH --> S3_ATH
    ATH --> DASH
    S3_PROC --> DASH

    SFN --> CW
    L_ING --> CW
    L_VAL --> CW
    L_ALT --> CW
```

---

## 3. Luồng xử lý dữ liệu chi tiết

1. **Kích hoạt lịch trình**: Amazon EventBridge kích hoạt AWS Step Functions mỗi **60 phút** (`rate(60 minutes)`).
2. **Thu thập dữ liệu (Ingestion)**:
   - Lambda đọc API Key từ **AWS Secrets Manager** (biến môi trường chỉ lưu tên secret, không lưu key trực tiếp).
   - Gọi lần lượt 3 adapter: **Open-Meteo**, **OpenWeather Air Pollution**, **Visual Crossing**.
   - Lưu phản hồi JSON thô lên `s3://<bucket>/raw/nguon=<nguon>/nam=YYYY/thang=MM/ngay=DD/`.
3. **Chuẩn hóa & Kiểm tra chất lượng (Transformation & Data Quality)**:
   - Chuyển đổi toàn bộ thời gian về chuẩn **ISO 8601 UTC** (`YYYY-MM-DDTHH:MM:SSZ`).
   - Chuẩn hóa đơn vị đo: nhiệt độ (`°C`), độ ẩm (`%`), lượng mưa (`mm`), tốc độ gió (`km/h`), nồng độ chất ô nhiễm (`µg/m³`).
   - Chạy bộ kiểm tra Data Quality: Schema, Missing Value, Range, Duplicate, Timestamp, Batch.
   - Bản ghi hợp lệ ghi vào `processed/` (theo cấu trúc Hive-style partition); bản ghi lỗi chuyển vào `quarantine/` kèm mã lỗi và mô tả lý do.
4. **Giám sát & Cảnh báo**:
   - Kiểm tra độ tươi dữ liệu (stale data: quá 90 phút chưa có bản ghi mới) và ngưỡng AQI cao.
   - Gửi thông báo qua **Amazon SNS** khi có lỗi pipeline hoặc AQI ở mức xấu/nguy hại.
5. **Phân tích & Trực quan hóa**:
   - **AWS Glue Data Catalog** ánh xạ bảng thời tiết và chất lượng không khí từ `processed/`.
   - **AWS Glue ETL Job** chạy định kỳ để gộp các file JSON nhỏ (tránh vấn đề small files khi truy vấn Athena và tối ưu chi phí S3 Lifecycle).
   - **Amazon Athena** thực thi truy vấn SQL phân tích xu hướng, so sánh giữa các nguồn.
   - **Dashboard** (HTML/CSS/JS + Chart.js) hiển thị biểu đồ theo múi giờ `Asia/Ho_Chi_Minh`.

---

## 4. Quy tắc kiểm tra chất lượng dữ liệu (Data Quality Rules)

| STT | Quy tắc | Mô tả chi tiết | Hành động khi vi phạm |
|---|---|---|---|
| 1 | **Schema Validation** | Kiểm tra đủ các trường bắt buộc, đúng kiểu dữ liệu (string, float, int, ISO timestamp) theo JSON Schema. | Đưa vào `quarantine/` với lỗi `LOI_SCHEMA`. |
| 2 | **Missing Value Detection** | Phát hiện giá trị `null` ở các trường cốt lõi (`thoi_gian_utc`, `nguon`, hoặc toàn bộ chỉ số đo đều `null`). Cho phép `null` ở một số trường phụ nếu API không cung cấp (không thay bằng `0`). | Đưa vào `quarantine/` với lỗi `LOI_THIEU_DU_LIEU` nếu thiếu trường bắt buộc. |
| 3 | **Range Validation** | Kiểm tra ngưỡng vật lý hợp lệ: nhiệt độ `[-10, 55] °C`, độ ẩm `[0, 100] %`, lượng mưa `[0, 500] mm`, tốc độ gió `[0, 250] km/h`, PM2.5/PM10/khí `[0, 2000] µg/m³`, OpenWeather AQI `[1, 5]`, European/US AQI `[0, 500]`. | Đưa vào `quarantine/` với lỗi `LOI_NGOAI_NGUONG`. |
| 4 | **Duplicate Detection** | Phát hiện trùng lặp theo khóa `(nguon, loai_du_lieu, thoi_gian_utc)` trong cùng batch hoặc so với dữ liệu đã lưu. | Loại bỏ bản ghi trùng, giữ bản ghi đầu tiên hoặc mới nhất, ghi log cảnh báo. |
| 5 | **Timestamp Validation** | Thời gian phải đúng định dạng UTC, không vượt quá tương lai (`now + 15 phút` cho dữ liệu hiện tại) và không cũ hơn giới hạn cấu hình (trừ chế độ backfill). | Đưa vào `quarantine/` với lỗi `LOI_THOI_GIAN`. |
| 6 | **Batch Validation** | Kiểm tra tỷ lệ bản ghi lỗi trong một lô. Nếu tỷ lệ lỗi > 50% hoặc batch rỗng (0 bản ghi), phát cảnh báo qua SNS. | Ghi log + gửi cảnh báo SNS `CANH_BAO_BATCH`. |
| 7 | **Quarantine** | Mọi bản ghi không đạt được lưu kèm `ly_do_loi`, `chi_tiet_loi`, `thoi_gian_kiem_tra_utc` và `du_lieu_goc` vào `quarantine/`. | Lưu S3 `quarantine/` để truy vết và xử lý lại. |

---

## 5. Phương án xử lý lỗi và phục hồi (Error Handling & Resilience)

Dựa theo khuyến nghị chính thức của AWS Step Functions & SQS:
1. **Retry tại Step Functions (Exponential Backoff)**:
   - Cấu hình `Retry` cho các lỗi tạm thời (`Lambda.ServiceException`, `Lambda.TooManyRequestsException`, `Lambda.SdkClientException`, lỗi kết nối HTTP/timeout `LoiKetNoiAPI`).
   - Tham số: `IntervalSeconds: 2`, `MaxAttempts: 3`, `BackoffRate: 2.0` (chờ 2s -> 4s -> 8s).
   - Tránh bật retry chồng chéo ở cả tầng Lambda async và Step Functions để không gây nhân bản request lên API miễn phí.
2. **Catch & Dead-Letter Queue (SQS DLQ)**:
   - Khối `Catch` bắt `States.ALL` (trừ các lỗi vượt giới hạn payload không thể bắt như `States.DataLimitExceeded`) và chuyển sang trạng thái `GuiVaoDLQ` (`arn:aws:states:::sqs:sendMessage`).
   - Message gửi vào SQS DLQ giữ nguyên payload đầu vào (`OriginalInput`) kèm thông tin lỗi (`$.Error`, `$.Cause`) để có thể kiểm tra và chạy lại (Redrive) sau khi khắc phục.
3. **Phát hiện dữ liệu cũ / mất lịch (Stale Data Detection)**:
   - CloudWatch Alarm hoặc Lambda giám sát kiểm tra timestamp mới nhất trong `processed/`. Nếu quá 90 phút không có bản ghi mới hoặc số bản ghi thu thập bằng 0, gửi cảnh báo qua SNS.
4. **Idempotency**:
   - Đường dẫn S3 được đặt theo khóa thời gian và nguồn dữ liệu (`nguon=.../nam=.../thang=.../ngay=.../gio=HH.json`), đảm bảo chạy lại (backfill hoặc redrive) sẽ ghi đè sạch sẽ, không tạo bản ghi trùng.

---

## 6. Cam kết chất lượng dịch vụ (SLA dự kiến)

| Chỉ số SLA | Mục tiêu | Cách đo lường |
|---|---|---|
| **Availability (Tính sẵn sàng pipeline)** | >= 99.0% | Tỷ lệ lần chạy Step Functions thành công trên tổng số lần kích hoạt theo lịch 60 phút/lần. |
| **Data Freshness (Độ tươi dữ liệu)** | <= 65 phút | Khoảng thời gian từ lúc EventBridge kích hoạt đến khi dữ liệu xuất hiện trong `s3://.../processed/`. |
| **Data Completeness (Độ đầy đủ)** | >= 95% | Tỷ lệ số giờ có đủ bản ghi hợp lệ từ ít nhất 2/3 nguồn trong 24 giờ và 30 ngày lịch sử. |
| **Data Accuracy / Quality** | >= 98% | Tỷ lệ bản ghi vượt qua Data Quality (vào `processed/`) so với tổng bản ghi thu thập được. |
| **RTO (Recovery Time Objective)** | <= 2 giờ | Thời gian khắc phục lỗi API/cấu hình và chạy lại từ SQS DLQ hoặc script backfill. |

---

## 7. Kiến trúc Hoàn thiện Cuối Tuần 4

- **Sơ đồ kiến trúc chính thức:**
  - Nguồn chỉnh sửa (Draw.io): [weathercloud-final-architecture.drawio](weathercloud-final-architecture.drawio)
  - Hình ảnh PNG độ phân giải cao: [weathercloud-final-architecture.png](weathercloud-final-architecture.png)
  - Bản PDF phục vụ báo cáo: [weathercloud-final-architecture.pdf](weathercloud-final-architecture.pdf)
- **Các thành phần hoàn thiện thêm ở Tuần 4:**
  - **CloudWatch Pipeline Health Dashboard (`WeatherCloud-Pipeline-Dashboard`):** Trực quan hóa Step Functions, 3 Lambda, 8 Custom Metrics, 5 Alarms và 2 SQS DLQ.
  - **S3 Lifecycle 90 ngày:** Hai Rule `weathercloud-raw-transition-90d` và `weathercloud-processed-transition-90d` chuyển object `> 128 KiB` sang `STANDARD_IA` sau 90 ngày (không xóa tự động).
  - **Weather & Air Quality Dashboard (Local Snapshot):** Giao diện web tĩnh đọc `dashboard/data/latest.json` xuất từ S3 qua `scripts/xuat_dashboard_tu_aws.py` (không hosted trên AWS, không kết nối realtime).
  - **Trạng thái vận hành cuối Tuần 4:** EventBridge `weathercloud-lich-thu-thap-60p` giữ ở trạng thái `DISABLED` sau khi hoàn thành 3 chu kỳ SLA; Glue ETL `weathercloud-etl-tong-hop` chạy theo nhu cầu.

---

## 8. Đánh giá Tham chiếu theo AWS Well-Architected Framework (6 Trụ cột)

> [!NOTE]
> Đây là bảng đánh giá tham chiếu theo nguyên tắc kiến trúc của **AWS Well-Architected Framework** cho phạm vi đồ án trên môi trường AWS Academy Learner Lab, **không phải** chứng nhận hay kết quả đánh giá chính thức từ AWS.

| Trụ cột | Giải pháp đã triển khai | Minh chứng thực tế | Giới hạn hiện tại | Đề xuất Production |
|---|---|---|---|---|
| **1. Operational Excellence** *(Vận hành xuất sắc)* | Hạ tầng IaC với CloudFormation (`weathercloud-tuan3`, `weathercloud-tuan4`), tự động hóa 89 pytest + `cfn-lint`, Pipeline Health Dashboard (`WeatherCloud-Pipeline-Dashboard`), tài liệu vận hành & cleanup guide. | Stack `CREATE_COMPLETE`/`UPDATE_COMPLETE`, 89/89 pytest PASS, Dashboard 12 widgets (`01`–`05`), `docs/cleanup-guide.md`. | Tài nguyên Tuần 1–2 (`thu-thap`, `kiem-tra-chuan-hoa`, Glue, Athena, S3) triển khai trực tiếp chưa gom hết vào một IaC root stack. | Gom toàn bộ tài nguyên vào CloudFormation/SAM/CDK kèm CI/CD pipeline và runbook tự động. |
| **2. Security** *(Bảo mật)* | Lưu API keys trong AWS Secrets Manager (`weathercloud/api-keys`), mã hóa S3 SSE-S3 (`AES256`), bật Block Public Access, không lưu credentials trong mã nguồn hay Dashboard tĩnh. | Secrets Manager metadata, S3 Bucket policy/encryption, secret scan sạch (`0` phát hiện). | Sử dụng `LabRole` có sẵn của AWS Academy Learner Lab nên **chưa thể khẳng định đáp ứng hoàn toàn nguyên tắc quyền tối thiểu (Least Privilege)**. | Tách IAM Role riêng theo từng Lambda/Glue/Step Functions với policy tối thiểu và bật KMS CMK nếu cần audit key. |
| **3. Reliability** *(Độ tin cậy)* | Step Functions `Retry` (3 lần, backoff 2x) + `Catch` chuyển 2 SQS DLQ riêng biệt (`weathercloud-dlq`, `weathercloud-eventbridge-dlq`), SNS Email cảnh báo, S3 Versioning, idempotency theo khóa ngày/giờ. | Kiểm thử lỗi thực tế Phiên 3 (`04`–`07`), 3/3 chu kỳ SLA tự động liên tiếp thành công (`21`–`26`), S3 Versioning bảo toàn noncurrent versions. | Chưa cấu hình DLQ Redrive tự động; EventBridge đang ở trạng thái `DISABLED` ngoài thời gian đo SLA. | Bật EventBridge Scheduler liên tục, thiết lập quy trình DLQ Redrive và backup cross-region cho dữ liệu quan trọng. |
| **4. Performance Efficiency** *(Hiệu năng)* | Chuyển đổi JSONL sang Parquet (nén Snappy) bằng Glue ETL (`partitionOverwriteMode = dynamic`), phân vùng Hive-style (`nguon/nam/thang/ngay`), Athena chỉ quét partition cần thiết. | Execution Duration trung bình `8,303s`; Athena Q2–Q3 chỉ quét `627–840 B` trên phân vùng `ngay=27` (`34`–`35`). | Coalesce(1) mỗi partition phù hợp dữ liệu nhỏ hiện tại; khi dữ liệu lớn sẽ cần tinh chỉnh số partition/file size. | Dùng Apache Iceberg hoặc tối ưu kích thước file Parquet (~128 MB/file) và tự động hóa compaction theo ngày. |
| **5. Cost Optimization** *(Tối ưu chi phí)* | Mô hình Serverless (Lambda, Step Functions, Athena trả theo sử dụng), tắt EventBridge khi không đo SLA, CloudWatch Log Retention 14 ngày, S3 Lifecycle 90 ngày → `STANDARD_IA`, Glue chạy theo nhu cầu. | Tổng chi phí tháng 12 đến `27/12/2026` là `$0,3508 USD`; S3 Lifecycle (`06`–`08`), Log Retention 14 ngày (`17`), EventBridge `DISABLED` (`25`). | Cost Allocation Tags bị `AccessDenied` trên Learner Lab; S3 `curated/` tích lũy `124` noncurrent versions sau khi Glue ghi đè lại partition. | Kích hoạt AWS Budgets Alert, Cost Allocation Tags, gom file nhỏ trước khi transition và thêm `NoncurrentVersionExpiration` phù hợp. |
| **6. Sustainability** *(Bền vững)* | Kiến trúc Serverless theo sự kiện (không duy trì EC2/RDS chạy 24/7), lưu trữ Parquet nén Snappy giảm băng thông quét Athena, Local Snapshot Dashboard tránh hosting dư thừa. | `0` máy chủ ảo chạy nền; Athena quét dữ liệu ở mức byte/KB trên partition thay vì full-scan JSON. | Dữ liệu `curated/` vẫn tạo noncurrent versions khi Glue ETL chạy lại toàn bộ `processed/`. | Chạy Glue ETL tăng dần (incremental/bookmark) theo ngày thay vì đọc lại toàn bộ lịch sử `processed/`. |


---

## Kiến trúc Đề xuất Production & Tài liệu Quyết định (Phiên 8F)

- **Sơ đồ Production đề xuất (tách biệt với triển khai Learner Lab):**
  - [weathercloud-production-architecture.drawio](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/architecture/weathercloud-production-architecture.drawio)
  - [weathercloud-production-architecture.png](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/architecture/weathercloud-production-architecture.png)
  - [weathercloud-production-architecture.pdf](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/architecture/weathercloud-production-architecture.pdf)
- **11 Architecture Decision Records (ADRs):** [docs/architecture/decisions/README.md](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/architecture/decisions/README.md).
- **AWS Well-Architected 6-Pillar Review:** [docs/architecture/well-architected-review.md](file:///d:/CloudComputing/WeatherCloud-Analytics/docs/architecture/well-architected-review.md).
