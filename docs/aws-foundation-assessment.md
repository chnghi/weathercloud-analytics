# Đánh giá Hạ tầng Nền tảng AWS (Tuần 1) — WeatherCloud Analytics

- **Profile kiểm tra**: `learnerlab`
- **Region**: `us-east-1`
- **Nhánh Git**: `develop`

> **Lưu ý bảo mật**: AWS Account ID đã được che (`********2909`) và không lưu bất kỳ thông tin xác thực nào trong tài liệu công khai.

---

## 1. Kết quả kiểm tra AWS Account Identity (STS)

- **Lệnh**: `aws sts get-caller-identity --profile learnerlab --region us-east-1`
- **Kết quả**: Đã xác thực thành công.
- **Account**: `********2909`
- **Arn**: `arn:aws:sts::********2909:assumed-role/voclabs/<learner-lab-user>`

## 2. Kết quả kiểm tra IAM (`LabRole` & `LabInstanceProfile`)

- **`LabRole`**: Tồn tại, khả dụng.
  - `RoleName`: `LabRole`
  - `Path`: `/`
  - `Arn`: `arn:aws:iam::********2909:role/LabRole`
- **`LabInstanceProfile`**: Tồn tại, khả dụng.
  - `Name`: `LabInstanceProfile`
  - `Arn`: `arn:aws:iam::********2909:instance-profile/LabInstanceProfile`
- **Quyền bị từ chối**: Không ghi nhận `AccessDenied` ở các thao tác kiểm tra IAM, EC2/VPC và S3.

## 3. Kết quả kiểm tra VPC, Subnet, Route Table & Internet Gateway

Hệ thống đã có sẵn **Default VPC** hoạt động đầy đủ trên 6 Availability Zones:

- **VPC**: `vpc-0fcef5a32815d3a8f` (`CIDR: 172.31.0.0/16`, `Default: True`, `State: available`).
- **Subnets (6 subnets, trạng thái `available`)**:
  - `us-east-1a`: `subnet-05c2c6b3d0f9a2b40` (`172.31.80.0/20`)
  - `us-east-1b`: `subnet-09f5f17e7e6ccec18` (`172.31.16.0/20`)
  - `us-east-1c`: `subnet-002d904d55d27694e` (`172.31.32.0/20`)
  - `us-east-1d`: `subnet-02bbf78de530890c5` (`172.31.0.0/20`)
  - `us-east-1e`: `subnet-0b647af68cc535634` (`172.31.48.0/20`)
  - `us-east-1f`: `subnet-08b0f032d38971095` (`172.31.64.0/20`)
- **Route Table**: `rtb-0021d09241827c5ea` (gắn với `vpc-0fcef5a32815d3a8f`) có 2 route `active`:
  - `172.31.0.0/16` -> `local`
  - `0.0.0.0/0` -> `igw-066b6b348e5cf7834`
- **Internet Gateway**: `igw-066b6b348e5cf7834` (đã gắn và ở trạng thái `available` với `vpc-0fcef5a32815d3a8f`).

## 4. Kết quả kiểm tra và khởi tạo Amazon S3 (Tuần 1)

- **Kiểm tra trước khi tạo**: `aws s3api list-buckets` (`0` bucket hiện có); `head-bucket` xác nhận tên `weathercloud-analytics-hcm-20261210` khả dụng toàn cầu.
- **Khởi tạo thành công**: Đã tạo S3 Bucket `weathercloud-analytics-hcm-20261210` tại Region `us-east-1` (`aws s3api create-bucket` không truyền `LocationConstraint`).
- **Kiểm tra bảo mật sau khi cấu hình**:
  - Block Public Access: `BlockPublicAcls=true`, `IgnorePublicAcls=true`, `BlockPublicPolicy=true`, `RestrictPublicBuckets=true`.
  - Default Encryption: `SSE-S3` (`AES256`).
  - Bucket Versioning: `Enabled`.
  - Object Ownership: `BucketOwnerEnforced` (ACL disabled).
- **Resource Tags đã xác minh**:
  - `Project=WeatherCloud-Analytics`
  - `Owner=student`
  - `Environment=Learner-Lab`
  - `Week=Week-01`

## 5. Đề xuất cấu hình nền tảng Tuần 1

1. **VPC**: Tái sử dụng **Default VPC** (`vpc-0fcef5a32815d3a8f`) và 6 subnet mặc định; không tạo VPC mới, không tạo NAT Gateway hay EC2 để tránh phát sinh chi phí.
2. **IAM**: Sử dụng `LabRole` có sẵn, không tạo IAM User/Role mới.
3. **Amazon S3 (bước tiếp theo khi được xác nhận)**: Tạo 1 S3 Bucket duy nhất toàn cầu tại `us-east-1` (bật Block Public Access, mã hóa mặc định SSE-S3, Versioning và gắn đủ 4 Resource Tags: `Project=WeatherCloud-Analytics`, `Owner=student`, `Environment=Learner-Lab`, `Week=Week-01`).
