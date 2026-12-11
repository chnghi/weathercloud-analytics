# Báo cáo Tiến độ Tuần 1 — WeatherCloud Analytics

- **Thời gian**: 04/12/2026 – 11/12/2026
- **Giai đoạn**: Tuần 1 — Nghiên cứu, Thiết kế Kiến trúc & Hạ tầng Nền tảng (AWS Foundation)
- **Repository**: https://github.com/chnghi/weathercloud-analytics (nhánh `develop`)

---

## 1. Bảng tổng hợp công việc Tuần 1

| Hạng mục | Nội dung thực hiện | Tài liệu / Tài nguyên liên quan | Trạng thái |
|---|---|---|---|
| Nghiên cứu & Thiết kế kiến trúc | Chốt kiến trúc Serverless 6 phân hệ, chọn 3 nguồn API (`Open-Meteo`, `OpenWeather`, `Visual Crossing`) | [architecture.md](../architecture/architecture.md) | Hoàn thành |
| Thiết kế Data Schema & S3 Partition | Chuẩn hóa UTC, giữ `null`, tách thang AQI, phân vùng `raw/`, `processed/`, `quarantine/`, `athena-results/` | [data-schema.md](../architecture/data-schema.md) | Hoàn thành |
| Thiết kế tài nguyên AWS | Quy tắc đặt tên, Resource Tags, phân tích S3 Lifecycle 90 ngày (128 KB) và Glue `G.1X` Flex | [aws-resources.md](../architecture/aws-resources.md) | Hoàn thành |
| Kiểm tra AWS Foundation | Xác thực STS (`learnerlab`), xác nhận `LabRole`, `LabInstanceProfile` và Default VPC (`us-east-1`) | [aws-foundation-assessment.md](../aws-foundation-assessment.md) | Hoàn thành |
| Tạo & bảo mật S3 Bucket | Tạo `weathercloud-analytics-hcm-20261210`, bật Block Public Access (4/4), SSE-S3, Versioning, `BucketOwnerEnforced` và 4 Tags | `weathercloud-analytics-hcm-20261210` | Hoàn thành |
| Chuẩn bị mã nguồn Tuần 2–4 | Lưu trữ sẵn bộ adapter 3 API, Data Quality, Backfill, Dashboard trên nhánh dự phòng (chưa triển khai AWS) | Nhánh `backup/prepared-code` | Đã chuẩn bị cục bộ |

---

## 2. Kết quả triển khai thực tế trên AWS (Tuần 1)

- **IAM**: Xác minh `LabRole` và `LabInstanceProfile` khả dụng; không tạo IAM User/Role mới.
- **VPC**: Tái sử dụng Default VPC `vpc-0fcef5a32815d3a8f` (`172.31.0.0/16`) cùng 6 Subnets mặc định, Route Table `rtb-0021d09241827c5ea` và Internet Gateway `igw-066b6b348e5cf7834`.
- **Amazon S3**: Bucket `weathercloud-analytics-hcm-20261210` tại `us-east-1` hoạt động an toàn với 4/4 Block Public Access, mã hóa `SSE-S3` (`AES256`), Versioning `Enabled`, Object Ownership `BucketOwnerEnforced` và đủ 4 Resource Tags (`Project=WeatherCloud-Analytics`, `Owner=student`, `Environment=Learner-Lab`, `Week=Week-01`).

---

## 3. Bảng đối chiếu yêu cầu Tuần 1

| Yêu cầu Tuần 1 | Kết quả đạt được | Minh chứng trực tiếp |
|---|---|---|
| AWS Learner Lab hoạt động & đúng Region `us-east-1` | Lab Ready, Region `us-east-1` | [learner-lab.png](../../evidence/week-01/github-public/learner-lab.png) |
| Kiểm tra IAM `LabRole` | Xác nhận `LabRole` khả dụng | [lab-role.png](../../evidence/week-01/github-public/lab-role.png) |
| Kiểm tra VPC & Subnets | Default VPC & 6 Subnets `available` | [vpc-subnets.png](../../evidence/week-01/github-public/vpc-subnets.png) |
| Tạo S3 Bucket riêng tại `us-east-1` | `weathercloud-analytics-hcm-20261210` | [s3-bucket.png](../../evidence/week-01/github-public/s3-bucket.png) |
| Bật Block Public Access | 4/4 tùy chọn `On` | [block-public-access.png](../../evidence/week-01/github-public/block-public-access.png) |
| Bật Default Encryption & Versioning | `SSE-S3 (AES256)` & `Enabled` | [encryption.png](../../evidence/week-01/github-public/encryption.png), [versioning.png](../../evidence/week-01/github-public/versioning.png) |
| Gắn đủ 4 Resource Tags | `Project`, `Owner`, `Environment`, `Week` | [resource-tags.png](../../evidence/week-01/github-public/resource-tags.png) |

---

## 4. Lịch sử Commit Tuần 1 (nhánh `develop`)

- `62874f3` — `docs(week1):tai lieu kien truc`
- `1f75c89` — `docs(week1): danh gia AWS foundation`
- `7b4f3a3` — `infra(week1): tao S3 bucket`
- `4416402` — `infra(week1): cau hinh bao mat va resource tags`
- `1d76212` — `docs(week1): hoan thien bao cao, nhat ky, khai bao AI va minh chung tuan 1`
- `f7243ba` — `docs(week1): bo sung minh chung AWS`
- `31d9d5a` — `docs(week1): hoan thien README va muc luc repository`

---

## 5. Khai báo sử dụng AI & Kế hoạch Tuần 2

- **Khai báo AI**: Xem chi tiết tại [ai-usage.md](../ai-usage.md).
- **Kế hoạch Tuần 2 (11/12/2026 – 18/12/2026)**:
  - Đưa mã nguồn thu thập 3 API, Data Quality và Historical Backfill 30 ngày vào nhánh `develop`.
  - Triển khai AWS Lambda, Secrets Manager lưu API Key và kiểm thử ghi dữ liệu lên `weathercloud-analytics-hcm-20261210`.
  - Thiết lập AWS Glue Data Catalog và truy vấn phân tích trên Amazon Athena.
