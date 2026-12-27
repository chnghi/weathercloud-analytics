# Báo cáo Rà soát Bảo mật Repository và AWS (Tuần 4 — Phiên 6A)

## 1. Bảo mật Repository & Dependencies

- **Quét bí mật toàn bộ tệp Git đang theo dõi (`git ls-files`) & lịch sử Git (`git log --all -p`):** Không phát hiện AWS Access Key (`ASIA*`/`AKIA*`), Secret Key, Session Token, Private Key hay API Key thật (`0` phát hiện trong lịch sử Git). Hai kết quả khớp regex ở tệp hiện hành (`docs/week2-security-cost-report.md` và `tests/test_tuan4_weather_dashboard.py`) chỉ là tên biến trong tài liệu và khẳng định phủ định của unit test.
- **`.gitignore` & Dữ liệu cục bộ:**
  - `.env`, `.venv/`, `__pycache__/`, `outputs/`, `*.zip`, `data/` (bao gồm `dashboard/data/latest.json`) đều được ignore an toàn.
  - Checkpoint và ảnh SLA tạm được lưu ngoài working tree (`brain/<id>/scratch/`).
- **Dependencies & Lỗ hổng bảo mật (`pip-audit`):**
  - `pip check`: `No broken requirements found` (`boto3 1.44.21`, `botocore 1.44.21`, `requests 2.34.2`, `urllib3 2.8.0`, `pytest 9.2.0`).
  - `pip-audit -r requirements.txt` (chạy trong venv độc lập): **`No known vulnerabilities found`**.
  - Chart.js trên Dashboard dùng bản `4.4.3` qua CDN jsDelivr.

---

## 2. Rà soát Bảo mật AWS (Chế độ Chỉ đọc — Profile `learnerlab`, `us-east-1`)

| Dịch vụ / Tài nguyên | Kết quả xác minh thực tế | Trạng thái | Giới hạn / Ghi chú |
|---|---|---|---|
| **Amazon S3** (`weathercloud-analytics-hcm-20261210`) | Block Public Access bật cả 4 cờ (`true`); SSE-S3 `AES256`; Versioning `Enabled`; không có Bucket Policy công khai (`NoSuchBucketPolicy`); 2 Lifecycle Rules `Enabled` (90 ngày → `STANDARD_IA`, không Expiration) | Đạt | Minh chứng: `15-security-s3-block-public-access.png` |
| **AWS IAM** (`LabRole`) | Toàn bộ 3 Lambda, Step Functions và Glue Job dùng `arn:aws:iam::975049902909:role/LabRole` | Giới hạn Learner Lab | AWS Academy từ chối `iam:GetPolicy` (`Explicit deny` trong `VocLabPolicy1`); chưa thể khẳng định đạt Least Privilege tuyệt đối (`18-security-iam-execution-role.png`) |
| **Secrets Manager** (`weathercloud/api-keys`) | Kiểm tra qua `describe-secret`: ARN hợp lệ, tags đầy đủ, `RotationEnabled: null` | Đạt (read-only) | Không gọi `GetSecretValue`, không lộ API Key (`16-security-secrets-manager-metadata.png`) |
| **AWS Lambda** (3 hàm) | `python3.11`, `x86_64`, `256 MB`, timeout `120s`/`60s`/`60s`, tham chiếu Secret qua `AWS_SECRET_NAME` (không hardcode key) | Đạt | Chỉ đọc `keys(Environment.Variables)` |
| **CloudWatch Logs** | Đã xác minh 4 Log Groups (`weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`, `weathercloud-giam-sat`, `/aws-glue/jobs/error`) đều giữ retention **14 ngày** (`17-security-cloudwatch-log-retention.png` hiển thị 3 Log Groups Lambda). Log Group thứ 5 của Tuần 3 là `/aws-glue/jobs/logs-v2` chưa được truy vấn lại trong Phiên 6A do bộ lọc prefix ban đầu và phiên Learner Lab hết hạn lúc `16:56+07:00` (`voc-cancel-cred`) | Đạt (4/5 xác minh trực tiếp ở 6A) | Cần kiểm kê lại `/aws-glue/jobs/logs-v2` sau khi khôi phục Learner Lab |
| **Amazon SQS** (`weathercloud-dlq`, `weathercloud-eventbridge-dlq`) | Retention `1209600s` (14 ngày), `SqsManagedSseEnabled: true`; DLQ có `1` message kiểm thử Tuần 3, EventBridge DLQ có `0` message | Đạt | Không purge queue trong lúc đo SLA |
| **Amazon SNS** (`weathercloud-canh-bao-topic`) | 1 Email Subscription trạng thái đã xác nhận (có ARN subscription hợp lệ) | Đạt | Không publish thử trong Phiên 6A |
| **Step Functions / Glue / Athena / CFN** | `weathercloud-pipeline` (`ACTIVE`, `STANDARD`), Glue `4.0` (`2x G.1X`), Athena `weathercloud-workgroup` (`ENABLED`), CFN `weathercloud-tuan3` (`UPDATE_COMPLETE`) & `weathercloud-tuan4` (`CREATE_COMPLETE`) | Đạt | `weathercloud-tuan2` không tồn tại dưới dạng CFN Stack (triển khai trực tiếp ở Tuần 2) |

---

## 3. Phân loại Rủi ro (P0 / P1 / P2)

- **P0 (Nghiêm trọng):** Không phát hiện.
- **P1 (Chất lượng / Tái triển khai):**
  - `LabRole` dùng chung do giới hạn AWS Academy Learner Lab, chưa tách IAM Role Least Privilege riêng cho từng dịch vụ (đề xuất mô tả kiến trúc Least Privilege mục tiêu trong Phiên 7–8).
- **P2 (Cải tiến):**
  - `Secrets Manager` chưa bật tự động xoay khóa (`RotationEnabled: null`) — phù hợp với khóa API miễn phí của đồ án nhưng cần ghi chú khi vận hành thực tế.
  - Chưa cài `pytest-cov` / `pip-audit` trong `.venv` để đo coverage phần trăm và quét CVE tự động.
