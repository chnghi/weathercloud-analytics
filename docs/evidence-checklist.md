# Danh sách Minh chứng Thực hiện — Tuần 1 (AWS Foundation)

- **Ảnh gốc cục bộ**: `evidence/week-01/*.png` (được `.gitignore` loại trừ khỏi Git).
- **Ảnh công khai đã kiểm tra an toàn**: `evidence/week-01/github-public/*.png` (đã xác nhận không chứa Access Key, Secret Key, Session Token hay API Key).

| STT | Hạng mục minh chứng | Tên file | Nội dung xác minh | Ảnh công khai | Trạng thái |
|---|---|---|---|---|---|
| 01 | AWS Learner Lab | `learner-lab.png` | Môi trường Lab khởi động thành công (đèn xanh, `Used $0 of $50`) | [learner-lab.png](../evidence/week-01/github-public/learner-lab.png) | Hoàn thành |
| 02 | IAM `LabRole` | `lab-role.png` | Xác nhận sử dụng `LabRole` & `LabInstanceProfile` có sẵn | [lab-role.png](../evidence/week-01/github-public/lab-role.png) | Hoàn thành |
| 03 | Default VPC & Subnets | `vpc-subnets.png` | Default VPC `vpc-0fcef5a32815d3a8f` (`Available`) tại `us-east-1` | [vpc-subnets.png](../evidence/week-01/github-public/vpc-subnets.png) | Hoàn thành |
| 04 | Khởi tạo S3 Bucket | `s3-bucket.png` | Bucket `weathercloud-analytics-hcm-20261210` tại `us-east-1`, `Objects (0)` | [s3-bucket.png](../evidence/week-01/github-public/s3-bucket.png) | Hoàn thành |
| 05 | Block Public Access | `block-public-access.png` | Bật chặn truy cập công khai toàn bộ (4/4 tùy chọn `On`) | [block-public-access.png](../evidence/week-01/github-public/block-public-access.png) | Hoàn thành |
| 06 | Default Encryption | `encryption.png` | Mã hóa mặc định `SSE-S3` (`AES256`) | [encryption.png](../evidence/week-01/github-public/encryption.png) | Hoàn thành |
| 07 | Bucket Versioning | `versioning.png` | Trạng thái `Bucket Versioning: Enabled` | [versioning.png](../evidence/week-01/github-public/versioning.png) | Hoàn thành |
| 08 | Resource Tags | `resource-tags.png` | Đủ 4 tags (`Project`, `Owner`, `Environment`, `Week`) | [resource-tags.png](../evidence/week-01/github-public/resource-tags.png) | Hoàn thành |

---

## Minh chứng Tuần 2 (Cần chụp trên AWS Console vào `evidence/week-2/`)

- [ ] 01. **Secrets Manager**: Secret `weathercloud/api-keys` (không mở giá trị secret khi chụp).
- [ ] 02. **AWS Lambda**: Danh sách 2 hàm `weathercloud-thu-thap` & `weathercloud-kiem-tra-chuan-hoa` (Python 3.11) và kết quả Test Invoke thành công.
- [ ] 03. **S3 Data Lake**: Các thư mục `raw/`, `processed/`, `quarantine/`, `code/`, `scripts/`, `athena-results/` trong bucket `weathercloud-analytics-hcm-20261210`.
- [ ] 04. **AWS Glue**: Database `weathercloud_db` (2 bảng `thoi_tiet`, `chat_luong_khong_khi`) và Job `weathercloud-etl-tong-hop`.
- [ ] 05. **Amazon Athena**: Kết quả truy vấn `SELECT nguon, COUNT(*) ...` trên Workgroup `weathercloud-workgroup` (`721`/`721`/`721`/`673`).
