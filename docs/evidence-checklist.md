# Checklist Ảnh Minh chứng Tuần 1 — WeatherCloud Analytics

> Lưu ảnh thực tế vào thư mục `evidence/week-01/` (được `.gitignore` loại trừ khỏi repository công khai). Không chụp API Key hoặc AWS credentials.

## Danh sách 10 ảnh minh chứng cần thu thập

- [ ] 1. **AWS Learner Lab đang hoạt động** (trạng thái `Lab` màu xanh).
- [ ] 2. **AWS Region** (`us-east-1` / N. Virginia trên góc phải AWS Console).
- [ ] 3. **AWS Account Identity** (kết quả `aws sts get-caller-identity`, chỉ dùng nộp giảng viên).
- [ ] 4. **IAM `LabRole`** (trang Role `LabRole` trên IAM Console hoặc kết quả `get-role`).
- [ ] 5. **Danh sách VPC** (Default VPC `vpc-0fcef5a32815d3a8f` trên VPC Console).
- [ ] 6. **Subnets** (6 subnet mặc định của Default VPC trên VPC Console).
- [ ] 7. **S3 Bucket đã tạo** (`weathercloud-analytics-hcm-20261210` tại `us-east-1`).
- [ ] 8. **Block Public Access** (4 tùy chọn `On` trong tab `Permissions` của Bucket).
- [ ] 9. **Default Encryption & Versioning** (`SSE-S3 (AES256)` và `Bucket Versioning: Enabled` trong tab `Properties`).
- [ ] 10. **Resource Tags** (đủ 4 tags `Project`, `Owner`, `Environment`, `Week` trong tab `Properties -> Tags`).
