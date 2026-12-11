# WeatherCloud Analytics

> Hệ thống thu thập, kiểm tra chất lượng và phân tích dữ liệu thời tiết – chất lượng không khí tại TP. Hồ Chí Minh trên nền tảng AWS Serverless (Đồ án cuối kỳ môn Điện toán đám mây).

- **Repository**: https://github.com/chnghi/weathercloud-analytics
- **Nhánh phát triển chính thức**: `develop`
- **Môi trường AWS**: AWS Academy Learner Lab (`us-east-1`, sử dụng `LabRole`)
- **Mục lục tài liệu**: [docs/README.md](docs/README.md)

---

## 1. Giới thiệu dự án

**WeatherCloud Analytics** là nền tảng dữ liệu đám mây được thiết kế theo kiến trúc Serverless trên AWS nhằm tự động hóa việc thu thập, chuẩn hóa, kiểm tra chất lượng, lưu trữ phân vùng và trực quan hóa dữ liệu thời tiết cùng chất lượng không khí cho khu vực **TP. Hồ Chí Minh**.

## 2. Bối cảnh và vấn đề thực tiễn

Dữ liệu thời tiết và chất lượng không khí từ các nhà cung cấp API khác nhau thường có:
- Sự khác biệt về **múi giờ** (UTC vs giờ địa phương), **đơn vị đo** và **thang đo AQI** (OpenWeather dùng thang `1–5`, Open-Meteo dùng `European AQI`/`US AQI`).
- Nguy cơ thiếu dữ liệu (`null`), dữ liệu ngoài ngưỡng vật lý hoặc trùng lặp khi thu thập định kỳ.
- Nhu cầu lưu trữ chi phí thấp trên AWS Learner Lab nhưng vẫn đảm bảo truy vấn phân tích nhanh và giám sát lỗi tự động.

## 3. Mục tiêu hệ thống

- Thu thập dữ liệu định kỳ (dự kiến 60 phút/lần) từ 3 nguồn API độc lập và hỗ trợ dữ liệu lịch sử 30 ngày.
- Chuẩn hóa toàn bộ mốc thời gian về **UTC** (hiển thị theo `Asia/Ho_Chi_Minh`), giữ nguyên `null` (không thay bằng `0`) và tách biệt schema thời tiết với chất lượng không khí.
- Kiểm tra chất lượng dữ liệu (Data Quality) và cách ly bản ghi lỗi vào `quarantine/`.
- Lưu trữ an toàn trên Amazon S3 (Block Public Access, SSE-S3, Versioning).
- Phân tích bằng AWS Glue & Amazon Athena, điều phối bằng Step Functions & EventBridge, cảnh báo qua SNS/SQS DLQ và hiển thị trên Dashboard (triển khai dần theo lộ trình Tuần 2–4).

## 4. Phạm vi dự án

- **Khu vực thu thập**: TP. Hồ Chí Minh (`10.8231, 106.6297`).
- **Phạm vi hiện tại (Tuần 1)**: Hoàn thiện thiết kế kiến trúc, cấu trúc dữ liệu, kiểm tra nền tảng AWS Learner Lab (`LabRole`, Default VPC), khởi tạo **Amazon S3 Bucket** kèm cấu hình bảo mật/tags và thu thập minh chứng thực tế. Các dịch vụ tuần 2–4 (Lambda, Glue, Athena, Step Functions, EventBridge, SNS, SQS, CloudWatch) đang ở giai đoạn thiết kế/chuẩn bị mã nguồn và **chưa triển khai trên AWS thật**.

## 5. Nguồn dữ liệu

| Nguồn | Dữ liệu thu thập | Ghi chú kỹ thuật |
|---|---|---|
| **Open-Meteo** | Thời tiết (`temperature_2m`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m`) & Không khí (`european_aqi`, `us_aqi`, PM2.5, PM10, CO, NO2, SO2, O3) | Hỗ trợ `timezone=UTC`, miễn phí cho mục đích phi thương mại |
| **OpenWeather** | Air Pollution API (`aqi` thang `1–5`, PM2.5, PM10, CO, NO2, SO2, O3) | Dữ liệu lịch sử theo Unix UTC timestamp |
| **Visual Crossing** | Timeline Weather API (`temp`, `humidity`, `precip`, `windspeed`) | Hạn mức miễn phí 1.000 bản ghi/ngày (`unitGroup=metric`) |

## 6. Kiến trúc tổng thể

Hệ thống áp dụng mô hình **Serverless Data Pipeline** với Data Lake trên Amazon S3 gồm 4 vùng: `raw/` (dữ liệu gốc), `processed/` (dữ liệu sạch phân vùng Hive-style), `quarantine/` (dữ liệu lỗi kèm lý do) và `athena-results/`. Chi tiết xem [docs/architecture/architecture.md](docs/architecture/architecture.md) và [docs/architecture/data-schema.md](docs/architecture/data-schema.md).

## 7. Sơ đồ Mermaid

```mermaid
flowchart TB
    OM["Open-Meteo API"] --> ING["Tầng Thu thập (Ingestion)"]
    OW["OpenWeather API"] --> ING
    VC["Visual Crossing API"] --> ING
    EB["EventBridge (60 phút/lần)"] --> SFN["Step Functions (Retry/Catch)"]
    SFN --> ING
    ING -->|JSON gốc| S3R["S3: raw/"]
    ING -->|Chuẩn hóa & DQ| VAL["Tầng Data Quality"]
    VAL -->|Hợp lệ| S3P["S3: processed/"]
    VAL -->|Lỗi| S3Q["S3: quarantine/"]
    SFN -->|Lỗi sau Retry| DLQ["SQS DLQ"] --> SNS["Amazon SNS"]
    S3P --> GLUE["AWS Glue & Athena"] --> DASH["Web Dashboard"]
```

## 8. Vai trò các dịch vụ AWS

| Dịch vụ AWS | Vai trò thiết kế | Trạng thái hiện tại |
|---|---|---|
| **Amazon S3** | Lưu trữ Data Lake (`raw/`, `processed/`, `quarantine/`, `athena-results/`) | **Đã triển khai Tuần 1** (`weathercloud-analytics-hcm-20261210`) |
| **IAM (`LabRole`) & VPC** | Quyền thực thi mặc định và mạng Default VPC (`us-east-1`) | **Đã xác minh Tuần 1** |
| **AWS Lambda, Secrets Manager** | Chạy serverless thu thập, chuẩn hóa, giám sát & lưu API Key | Thiết kế (Triển khai Tuần 2) |
| **AWS Glue & Amazon Athena** | Data Catalog, ETL gộp file và truy vấn SQL phân vùng | Thiết kế (Triển khai Tuần 2) |
| **EventBridge, Step Functions, SQS, SNS, CloudWatch** | Điều phối lịch, retry/DLQ, cảnh báo AQI & giám sát | Thiết kế (Triển khai Tuần 3) |

Chi tiết danh sách tài nguyên xem [docs/architecture/aws-resources.md](docs/architecture/aws-resources.md).

## 9. Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `src/` | Mã nguồn xử lý (dành cho giai đoạn tích hợp) |
| `infrastructure/` | Cấu hình hạ tầng AWS (CloudFormation, Step Functions) |
| `sql/` | Truy vấn SQL cho Amazon Athena |
| `dashboard/` | Giao diện hiển thị biểu đồ |
| `scripts/` | Script hỗ trợ |
| `tests/` | Kiểm thử tự động |
| `docs/` | Tài liệu thiết kế, báo cáo tuần, nhật ký và minh chứng |
| `evidence/` | Ảnh minh chứng thực tế từ AWS Console |
| `tasks/` | Kế hoạch (`plan.md`) và danh sách công việc (`todo.md`) |

## 10. Môi trường và công nghệ

- **Ngôn ngữ**: Python 3.11.9
- **Công cụ**: Git, AWS CLI v2 (`profile: learnerlab`, `region: us-east-1`), Virtual Environment (`.venv`)
- **Thư viện chính**: `requests`, `jsonschema`, `python-dotenv`, `boto3`, `pytest`
- **Giao diện**: HTML5, CSS3, JavaScript, Chart.js

## 11. Hướng dẫn cài đặt

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 12. Hướng dẫn cấu hình môi trường

1. Sao chép `.env.example` thành `.env` và bổ sung `OPENWEATHER_API_KEY`, `VISUAL_CROSSING_API_KEY` (không commit `.env`).
2. Cấu hình AWS CLI với profile `learnerlab` và region `us-east-1` khi sử dụng AWS Academy Learner Lab.

## 13. Hướng dẫn chạy kiểm thử local

Kiểm tra phiên bản môi trường và xác thực AWS CLI trên máy cục bộ:

```powershell
.venv\Scripts\python.exe --version
aws sts get-caller-identity --profile learnerlab --region us-east-1
```

*(Các kịch bản kiểm thử pipeline Python thuộc nhánh chuẩn bị `backup/prepared-code` sẽ được tích hợp vào `develop` từ Tuần 2).*

## 14. Kết quả triển khai AWS Foundation Tuần 1

- **STS & IAM**: Xác thực thành công profile `learnerlab` tại `us-east-1`; xác nhận `LabRole` và `LabInstanceProfile` khả dụng.
- **VPC**: Tái sử dụng Default VPC (`vpc-0fcef5a32815d3a8f`, `172.31.0.0/16`) và 6 Subnets mặc định.
- **Amazon S3**: Tạo thành công Bucket `weathercloud-analytics-hcm-20261210` tại `us-east-1` với:
  - Block Public Access: Bật cả 4/4 tùy chọn.
  - Default Encryption: `SSE-S3` (`AES256`).
  - Bucket Versioning: `Enabled`.
  - Object Ownership: `BucketOwnerEnforced` (tắt ACL).
  - Resource Tags: `Project=WeatherCloud-Analytics`, `Owner=student`, `Environment=Learner-Lab`, `Week=Week-01`.

Chi tiết xem [docs/aws-foundation-assessment.md](docs/aws-foundation-assessment.md).

## 15. Danh sách minh chứng Tuần 1

Đầy đủ 8 ảnh minh chứng AWS Console thực tế tại `evidence/week-01/github-public/` (xem mô tả chi tiết tại [docs/evidence-checklist.md](docs/evidence-checklist.md)):
- `learner-lab.png`, `lab-role.png`, `vpc-subnets.png`, `s3-bucket.png`, `block-public-access.png`, `encryption.png`, `versioning.png`, `resource-tags.png`.

## 16. Lịch sử phát triển GitHub

| Commit | Mô tả |
|---|---|
| `62874f3` | `docs(week1):tai lieu kien truc` |
| `1f75c89` | `docs(week1): danh gia AWS foundation` |
| `7b4f3a3` | `infra(week1): tao S3 bucket` |
| `4416402` | `infra(week1): cau hinh bao mat va resource tags` |
| `1d76212` | `docs(week1): hoan thien bao cao, nhat ky, khai bao AI va minh chung tuan 1` |
| `f7243ba` | `docs(week1): bo sung minh chung AWS` |
| `4d10369` | `docs(week1): hoan thien README va muc luc repository` |
| `e7a8351` | `docs(week1): hoan thien bao cao va nhat ky tuan 1` |
| `e68abeb` | `docs(week1): hoan thien danh muc minh chung AWS` |
| `9bf079b` | `docs(week1): che email ca nhan tren anh minh chung cong khai` |

## 17. Kế hoạch bốn tuần

| Giai đoạn | Hạng mục chính | Trạng thái |
|---|---|---|
| **Tuần 1** | Nghiên cứu dịch vụ AWS; Thiết kế kiến trúc; Kiểm tra `LabRole` và VPC; Tạo S3 Bucket; Cấu hình bảo mật; Resource Tags; Minh chứng và báo cáo | **Hoàn thành** |
| **Tuần 2** | Data Ingestion; Data Quality; Historical Backfill; Lambda; Secrets Manager; Glue và Athena | Chưa thực hiện |
| **Tuần 3** | EventBridge; Step Functions; Retry và DLQ; CloudWatch; SNS; Monitoring | Chưa thực hiện |
| **Tuần 4** | Kiểm thử tổng thể; Đo SLA; Tối ưu chi phí; Dọn dẹp tài nguyên; Báo cáo và demo | Chưa thực hiện |

## 18. Thành viên và vai trò

- **Châu Hữu Nghị** (MSSV: `24110036`) — Thiết kế kiến trúc, cấu hình môi trường, triển khai hạ tầng AWS và quản lý mã nguồn.

## 19. Khai báo sử dụng AI

Dự án có sử dụng **ChatGPT (GPT-6.2)** và **Antigravity (Gemini 4 Hydrogen Medium)** để hỗ trợ phân tích yêu cầu, thiết kế tài liệu và kiểm tra hạ tầng. Chi tiết xem [docs/ai-usage.md](docs/ai-usage.md).

## 20. Các lưu ý bảo mật

- Tuyệt đối không công khai `.env`, API Key, Access Key, Secret Key hoặc Session Token lên GitHub.
- Không thiết lập Bucket Policy công khai trên S3; giữ nguyên Block Public Access (4/4).
- Ảnh chứa AWS Account ID đầy đủ chỉ dùng cho hồ sơ nộp giảng viên; mọi tài liệu công khai trên GitHub đều che Account ID.
