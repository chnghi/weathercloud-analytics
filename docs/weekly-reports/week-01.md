# Báo cáo Tiến độ Tuần 1 — WeatherCloud Analytics

- **Thời gian**: 04/12/2026 – 11/12/2026
- **Giai đoạn**: Tuần 1 — Nghiên cứu, Thiết kế Kiến trúc & Hạ tầng Nền tảng (AWS Foundation)
- **Sinh viên thực hiện**: Châu Hữu Nghị (MSSV: `24110036`)
- **Repository**: https://github.com/chnghi/weathercloud-analytics (nhánh `develop`)
- **Tài liệu liên quan trực tiếp**: [Nhật ký công việc (8 giờ 20 phút)](../worklogs/week-01.md) | [Khai báo sử dụng AI](../ai-usage.md) | [Đánh giá AWS Foundation](../aws-foundation-assessment.md)

---

## 1. Kiến trúc dự kiến toàn hệ thống

> **Lưu ý**: Sơ đồ dưới đây là **kiến trúc dự kiến toàn hệ thống** (đồng bộ với [architecture.md](../architecture/architecture.md)), sẽ được triển khai từng phần từ Tuần 1 đến Tuần 4. Trong **Tuần 1**, chỉ mới xác minh **IAM `LabRole`**, **Default VPC** và triển khai **Amazon S3 Bucket**; các dịch vụ Lambda, Glue, Athena, EventBridge, Step Functions, SQS, SNS và CloudWatch **chưa triển khai trên AWS thật**.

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

## 2. Kết quả triển khai thực tế trên AWS (Tuần 1)

- **AWS Learner Lab (`us-east-1`)**: Khởi tạo phiên Lab thành công (`Used $0 of $50`), xác thực STS bằng profile `learnerlab`.
  - Minh chứng: [learner-lab.png](../../evidence/week-01/github-public/learner-lab.png)
- **IAM (`LabRole` & `LabInstanceProfile`)**: Xác nhận sử dụng `LabRole` có sẵn, không tạo IAM User/Role mới.
  - Minh chứng: [lab-role.png](../../evidence/week-01/github-public/lab-role.png)
- **VPC & Subnets**: Tái sử dụng Default VPC `vpc-0fcef5a32815d3a8f` (`172.31.0.0/16`) cùng 6 Subnets mặc định, Route Table `rtb-0021d09241827c5ea` và Internet Gateway `igw-066b6b348e5cf7834`.
  - Minh chứng: [vpc-subnets.png](../../evidence/week-01/github-public/vpc-subnets.png)
- **Amazon S3 Bucket**: Khởi tạo Bucket `weathercloud-analytics-hcm-20261210` tại Region `us-east-1` (`Objects: 0`).
  - Minh chứng: [s3-bucket.png](../../evidence/week-01/github-public/s3-bucket.png)
- **Block Public Access**: Bật đầy đủ 4/4 tùy chọn chặn truy cập công khai (`On`).
  - Minh chứng: [block-public-access.png](../../evidence/week-01/github-public/block-public-access.png)
- **Default Encryption**: Cấu hình mã hóa mặc định `SSE-S3` (`AES256`).
  - Minh chứng: [encryption.png](../../evidence/week-01/github-public/encryption.png)
- **Bucket Versioning & Object Ownership**: Bật `Bucket Versioning: Enabled` và `Object Ownership: BucketOwnerEnforced` (tắt ACL).
  - Minh chứng: [versioning.png](../../evidence/week-01/github-public/versioning.png)
- **Resource Tags**: Gắn đủ 4 tags (`Project=WeatherCloud-Analytics`, `Owner=student`, `Environment=Learner-Lab`, `Week=Week-01`).
  - Minh chứng: [resource-tags.png](../../evidence/week-01/github-public/resource-tags.png)

*(Tài liệu chi tiết xem [aws-resources.md](../architecture/aws-resources.md), [data-schema.md](../architecture/data-schema.md) và [evidence-checklist.md](../evidence-checklist.md)).*

---

## 3. Bảng vấn đề phát sinh và hướng xử lý

| STT | Vấn đề phát sinh | Nguyên nhân | Hướng xử lý |
|---|---|---|---|
| 1 | AWS CLI chưa nhận diện cấu hình Learner Lab và PowerShell báo lỗi `ParamValidation` khi chạy `put-bucket-encryption`. | Thiếu profile riêng và PowerShell lược bỏ dấu ngoặc kép trong chuỗi JSON. | Tạo profile `learnerlab` trong `~/.aws/`, đặt region `us-east-1` và escape dấu ngoặc kép (`\"`) khi truyền JSON. |
| 2 | Ảnh chụp màn hình AWS Console ban đầu hiển thị email cá nhân ở góc trên bên phải. | Chụp trực tiếp giao diện Console đã đăng nhập. | Giữ nguyên ảnh gốc ở máy cục bộ (`evidence/week-01/`), tạo bản sao che email cá nhân đưa vào `evidence/week-01/github-public/`. |
| 3 | Xử lý gói nén minh chứng `MinhChung-Tuan1-24110036.zip` không đưa lên GitHub công khai. | File `.zip` bị `.gitignore` chặn để tránh đưa gói nhị phân/dữ liệu nhạy cảm lên repo công khai. | Không commit file `.zip`; thay bằng 8 ảnh đã kiểm tra an toàn trong `evidence/week-01/github-public/` và bảng đối chiếu trong `docs/evidence-checklist.md`. |

---

## 4. Bảng nghiệm thu các yêu cầu Tuần 1

| Yêu cầu Tuần 1 | Kết quả thực hiện | Trạng thái |
|---|---|---|
| Nghiên cứu dịch vụ AWS & thiết kế kiến trúc | Hoàn thiện `architecture.md`, `data-schema.md`, `aws-resources.md` | Đạt |
| Kiểm tra AWS Identity, `LabRole`, Default VPC | Xác minh `LabRole`, Default VPC & 6 Subnets tại `us-east-1` | Đạt |
| Tạo S3 Bucket riêng tại `us-east-1` | Tạo `weathercloud-analytics-hcm-20261210` (không chứa Account ID) | Đạt |
| Cấu hình bảo mật S3 & Resource Tags | Block Public Access (4/4), SSE-S3, Versioning, `BucketOwnerEnforced`, 4 Tags | Đạt |
| Thu thập 8 ảnh minh chứng an toàn | Đủ 8 ảnh trong `evidence/week-01/github-public/`, đã che email cá nhân | Đạt |
| Báo cáo, nhật ký giờ làm việc & khai báo AI | Hoàn thiện `week-01.md`, `worklogs/week-01.md` (`8 giờ 20 phút`), `ai-usage.md` | Đạt |
| Quản lý Git nhánh `develop` | Commit tách bạch theo từng nhiệm vụ, không merge `main` | Đạt |

---

## 5. Lịch sử Git trên nhánh `develop`

| STT | Commit ID | Thời gian commit (UTC+7) | Thời gian push đã xác minh | Nội dung công việc |
|---|---|---|---|---|
| 1 | [`62874f3`](https://github.com/chnghi/weathercloud-analytics/commit/62874f3) | 10/12/2026 10:00:49 | Chưa xác minh | Tài liệu kiến trúc |
| 2 | [`1f75c89`](https://github.com/chnghi/weathercloud-analytics/commit/1f75c89) | 10/12/2026 14:51:00 | Chưa xác minh | Đánh giá AWS Foundation |
| 3 | [`7b4f3a3`](https://github.com/chnghi/weathercloud-analytics/commit/7b4f3a3) | 10/12/2026 15:10:23 | 10/12/2026 15:14:33 | Tạo S3 Bucket |
| 4 | [`4416402`](https://github.com/chnghi/weathercloud-analytics/commit/4416402) | 10/12/2026 15:11:36 | Chưa xác minh | Cấu hình bảo mật và Resource Tags |
| 5 | [`1d76212`](https://github.com/chnghi/weathercloud-analytics/commit/1d76212) | 10/12/2026 16:39:09 | 10/12/2026 16:39:19 | Hoàn thiện báo cáo, nhật ký, khai báo AI và minh chứng |
| 6 | [`f7243ba`](https://github.com/chnghi/weathercloud-analytics/commit/f7243ba) | 11/12/2026 09:35:48 | Chưa xác minh | Bổ sung minh chứng AWS |
| 7 | [`4d10369`](https://github.com/chnghi/weathercloud-analytics/commit/4d10369) | 11/12/2026 13:28:51 | Chưa xác minh | Hoàn thiện README và mục lục |
| 8 | [`e7a8351`](https://github.com/chnghi/weathercloud-analytics/commit/e7a8351) | 11/12/2026 13:28:51 | Chưa xác minh | Hoàn thiện báo cáo và nhật ký |
| 9 | [`e68abeb`](https://github.com/chnghi/weathercloud-analytics/commit/e68abeb) | 11/12/2026 13:28:51 | Chưa xác minh | Hoàn thiện danh mục minh chứng |
| 10 | [`9bf079b`](https://github.com/chnghi/weathercloud-analytics/commit/9bf079b) | 11/12/2026 13:28:52 | 11/12/2026 13:53:53 | Che email cá nhân trên ảnh minh chứng |
| 11 | [`0cc941f`](https://github.com/chnghi/weathercloud-analytics/commit/0cc941f) | 11/12/2026 14:34:08 | Chưa xác minh | Rà soát và hoàn thiện báo cáo nộp bài |

- Xem lịch sử commit đầy đủ trên GitHub: [commits/develop](https://github.com/chnghi/weathercloud-analytics/commits/develop)
- **Ghi chú**:
  - Thời gian trình bày theo giờ Việt Nam (`UTC+7`).
  - Thời gian commit và thời gian push là hai thông tin khác nhau; thời gian commit không đại diện cho thời lượng làm việc thực tế của sinh viên.
  - Dữ liệu GitHub Events API hiện chỉ xác minh được 3 mốc push (`7b4f3a3`, `1d76212`, `9bf079b`).
  - Bảng lịch sử được chốt đến commit `0cc941f`.

---

## 6. Kế hoạch Tuần 2 (11/12/2026 – 18/12/2026)

- Tích hợp mã nguồn thu thập 3 API (`Open-Meteo`, `OpenWeather`, `Visual Crossing`), Data Quality và Historical Backfill 30 ngày từ `backup/prepared-code` vào `develop`.
- Triển khai AWS Lambda, AWS Secrets Manager và kiểm thử ghi dữ liệu thực tế lên S3 Bucket `weathercloud-analytics-hcm-20261210`.
- Thiết lập AWS Glue Data Catalog và truy vấn phân tích trên Amazon Athena.
