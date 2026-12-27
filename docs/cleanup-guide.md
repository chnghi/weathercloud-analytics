# Hướng dẫn Dọn dẹp Tài nguyên An toàn (Cleanup Guide)

> [!CAUTION]
> **CLEANUP NOT EXECUTED — WAITING FOR STUDENT APPROVAL AFTER PROJECT DEFENSE**
>
> **Không tự ý chạy các lệnh xóa trong tài liệu này trước khi hoàn tất bảo vệ đồ án.** Hiện tại toàn bộ tài nguyên và dữ liệu AWS đang được giữ nguyên (`EventBridge` ở trạng thái `DISABLED`) để phục vụ demo, phản biện và đối chiếu minh chứng.

---

## 1. Trạng thái Hiện tại (Cuối Phiên 7 — 27/12/2026)

- **EventBridge `weathercloud-lich-thu-thap-60p`:** `DISABLED`.
- **Step Functions & Glue ETL:** Không có execution hoặc Job Run đang chạy.
- **HTTP server cục bộ:** Đã tắt.
- **Chi phí nền có thể tiếp tục phát sinh khi giữ tài nguyên:** `~$0,029 USD/ngày` (chủ yếu từ Secrets Manager `$0,40/tháng` và 5 CloudWatch Alarms `$0,50/tháng`).

---

## 2. Kiểm kê Tài nguyên trước khi Cleanup

| Dịch vụ / Tài nguyên | Cách quản lý | Phụ thuộc & Dữ liệu cần lưu ý |
|---|---|---|
| `weathercloud-tuan4` (CloudWatch Dashboard) | CloudFormation Stack | Không chứa dữ liệu người dùng |
| `weathercloud-tuan3` (GiamSat Lambda, Step Functions, EventBridge, SNS, SQS DLQ, 5 Alarms, Log Group) | CloudFormation Stack | Phụ thuộc ARN của 2 Lambda Tuần 2 & `LabRole` |
| `weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`, Log Groups Lambda & Glue | Triển khai trực tiếp (Tuần 2) | Chứa logs kiểm thử |
| `weathercloud-etl-tong-hop`, `weathercloud_db` (4 Tables), `weathercloud-workgroup` | Glue & Athena (Tuần 1–2) | Tham chiếu tới S3 bucket |
| `weathercloud-analytics-hcm-20261210` (422 objects, 142 noncurrent, 372 delete markers) | S3 Bucket (có Versioning) | Cần làm rỗng cả versions & delete markers trước khi xóa bucket |
| `weathercloud/api-keys` | Secrets Manager | Có thể xóa kèm recovery window hoặc `--force-delete-without-recovery` |

---

## 3. Quy trình Cleanup An toàn (Chỉ thực hiện sau khi bảo vệ đồ án)

### Bước 1: Kiểm tra chỉ đọc (Read-only)

```bash
aws events describe-rule --name weathercloud-lich-thu-thap-60p --profile learnerlab --region us-east-1
aws stepfunctions list-executions --state-machine-arn arn:aws:states:us-east-1:975049902909:stateMachine:weathercloud-pipeline --status-filter RUNNING --profile learnerlab --region us-east-1
aws cloudformation describe-stacks --profile learnerlab --region us-east-1 --query "Stacks[?starts_with(StackName,'weathercloud')].StackName"
```

### Bước 2: Sao lưu dữ liệu & minh chứng (nếu cần)

```bash
# Xuất bản snapshot cuối cùng trước khi xóa S3
python scripts/xuat_dashboard_tu_aws.py --profile learnerlab --region us-east-1 --output dashboard/data/latest.json
```

### Bước 3: Xóa tài nguyên có tác động ghi (CHỈ CHẠY KHI ĐƯỢC XÁC NHẬN)

```bash
# 1. Xóa 2 CloudFormation Stack theo thứ tự phụ thuộc
aws cloudformation delete-stack --stack-name weathercloud-tuan4 --profile learnerlab --region us-east-1
aws cloudformation delete-stack --stack-name weathercloud-tuan3 --profile learnerlab --region us-east-1

# 2. Xóa tài nguyên Tuần 1-2 triển khai trực tiếp
aws lambda delete-function --function-name weathercloud-thu-thap --profile learnerlab --region us-east-1
aws lambda delete-function --function-name weathercloud-kiem-tra-chuan-hoa --profile learnerlab --region us-east-1
aws glue delete-job --job-name weathercloud-etl-tong-hop --profile learnerlab --region us-east-1
aws glue delete-database --name weathercloud_db --profile learnerlab --region us-east-1
aws athena delete-work-group --work-group weathercloud-workgroup --recursive-delete-option --profile learnerlab --region us-east-1

# 3. Xóa S3 Bucket (phải xóa toàn bộ Versions và DeleteMarkers trước khi delete-bucket)
# (Sử dụng script Python boto3 list_object_versions -> delete_objects theo lô 1000 rồi delete_bucket)

# 4. Xóa Secret & Log Groups còn lại
aws secretsmanager delete-secret --secret-id weathercloud/api-keys --force-delete-without-recovery --profile learnerlab --region us-east-1
```

### Bước 4: Kiểm tra lại sau cleanup

Chạy lại các lệnh read-only ở Bước 1 và kiểm tra Cost Explorer sau 24–48 giờ để xác nhận không còn chi phí nền phát sinh.

---

## 4. Runbook Phục hồi Dữ liệu từ S3 Versioning (Read-only Check vs Controlled Recovery)

1. **Xác định Object/Version cần phục hồi (chỉ đọc):**
   ```bash
   aws s3api list-object-versions --bucket weathercloud-analytics-hcm-20261210 --prefix curated/ --profile learnerlab --region us-east-1
   ```
2. **Kiểm tra quyền & sao lưu trước khi phục hồi:** Tải bản noncurrent theo `VersionId` về thư mục tạm để kiểm tra schema/Parquet (`aws s3api get-object --bucket <BUCKET> --key <KEY> --version-id <VERSION_ID> /tmp/check.parquet`).
3. **Phục hồi có kiểm soát (chỉ thực hiện khi sinh viên chấp thuận):** Copy phiên bản cũ thành phiên bản hiện hành hoặc xóa `DeleteMarker` theo `VersionId` cụ thể; đối chiếu lại bằng Athena `SELECT COUNT(*)`.
   - *Phân biệt:* Việc kiểm tra đọc metadata/version cũ là thao tác chỉ đọc; thao tác phục hồi ghi đè/xóa DeleteMarker chưa được thực thi ở đồ án vì `0` partition `curated/` bị mất dữ liệu hiện hành.


---

## Kiểm kê Tài nguyên & Cleanup Dry-Run An toàn (Phiên 8F)

- **Trạng thái dọn dẹp hệ thống chính:** `CLEANUP NOT EXECUTED — WAITING FOR STUDENT APPROVAL AFTER PROJECT DEFENSE`.
- **Script kiểm kê & lập kế hoạch dry-run:** [scripts/kiem_ke_va_don_dep_aws.py](file:///d:/CloudComputing/WeatherCloud-Analytics/scripts/kiem_ke_va_don_dep_aws.py) (mặc định `dry_run=True`, khóa chặt Account `975049902909`, Region `us-east-1`, prefix `weathercloud-` và allowlist loại tài nguyên).
- **Phân tách phạm vi:**
  - *Managed bởi CloudFormation:* `weathercloud-tuan3`, `weathercloud-tuan4` (Lambda giám sát, Step Functions, EventBridge, 5 Alarms, Dashboard, `weathercloud-eventbridge-dlq`).
  - *Tạo ngoài CloudFormation:* S3 `weathercloud-analytics-hcm-20261210` (cần làm rỗng cả `versions` và `delete markers` trước khi xóa bucket), Secrets Manager `weathercloud/api-keys`, Glue DB/Job, Athena WorkGroup, Lambda thu thập & chuẩn hóa, SQS `weathercloud-dlq`, SNS `weathercloud-canh-bao-topic`.
  - *Tài nguyên test tạm Phiên 8F-B (`weathercloud-test-8f-*`):* Chỉ tạo và xóa sau khi được sinh viên phê duyệt riêng.
