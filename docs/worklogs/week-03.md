# Nhật ký công việc Tuần 3 (18/12/2026 – 25/12/2026)

- **Dự án**: WeatherCloud Analytics (`Weather/Air-quality Data Collection and Analysis System`)
- **Sinh viên thực hiện**: Châu Hữu Nghị (MSSV: `24110036`) — **Trưởng nhóm**
- **Giảng viên hướng dẫn**: Huỳnh Xuân Phụng
- **Triển khai thực tế**: `19/12/2026`

## Bảng phân bổ thời gian thực hiện

| Ngày | Khung giờ | Thời lượng | Công việc thực hiện | Kết quả |
|---|---|---|---|---|
| 19/12/2026 | 10:00–12:00 | 2 giờ 00 phút | Nghiên cứu tài liệu AWS (Step Functions, EventBridge, SQS DLQ, SNS, CloudWatch Custom Metrics & Alarms) và định hướng kiến trúc Tuần 3 | Chốt kiến trúc mở rộng từ Tuần 2 và kế hoạch triển khai theo phiên |
| 19/12/2026 | 12:00–14:20 | 2 giờ 20 phút | Rà soát nền tảng Tuần 2 (`8ece800`); triển khai Lambda giám sát `weathercloud-giam-sat` & Step Functions `weathercloud-pipeline`; kiểm thử Retry/Catch, SQS DLQ, SNS email; triển khai & kiểm chứng EventBridge `rate(60 minutes)` | Hoàn tất Commit 01–02, đạt `58/58` pytest, thu thập `10` ảnh minh chứng (`01`–`10`), xác minh execution tự động `8,177` giây |
| 19/12/2026 | 14:30–16:50 | 2 giờ 20 phút | Thiết kế giải pháp kỹ thuật CloudWatch Custom Metrics, Stale Data Detection, cấu hình 5 CloudWatch Alarms và phương án tối ưu chi phí Tuần 3 | Chốt thiết kế bộ chỉ số `WeatherCloud/Pipeline`, ngưỡng cảnh báo và phương án cập nhật stack `weathercloud-tuan3` |
| 19/12/2026 | 18:10–19:35 | 1 giờ 25 phút | Bổ sung ảnh `11-eventbridge-monitoring.png`, hoàn tất Commit 03; triển khai 8 Custom Metrics & 5 CloudWatch Alarms, kiểm chứng `ALARM -> SNS Action Succeeded`, thu thập 3 ảnh (`12`–`14`) và hoàn tất Commit 04 | Đạt `61/61` pytest, đủ `14/14` ảnh minh chứng trên GitHub |
| 19/12/2026 | 19:35–20:30 | 55 phút | Chạy kiểm thử tích hợp E2E (`8,255` giây, `4/4` bản ghi S3), rà soát IAM `LabRole`, 5 Log Groups retention 14 ngày, bảo mật S3/Secrets Manager và truy vấn Cost Explorer (`0,0972 USD`) | Hoàn thiện `test_tuan3_tich_hop.py` (`63/63` pytest) và dự thảo báo cáo Phiên 6 |
| 19/12/2026 | 21:00–22:05 | 1 giờ 05 phút | Đối chiếu nhất quán số liệu chi phí Cost Explorer, quét bảo mật repository, rà soát hồi quy và hoàn tất Commit 05 | Chốt báo cáo tích hợp, bảo mật & chi phí trên GitHub |
| 19/12/2026 | 22:15–23:00 | 45 phút | Hoàn thiện hồ sơ GitHub (worklog, phân công, khai báo AI, báo cáo tổng kết Tuần 3, README), kiểm tra liên kết và chuẩn bị báo cáo nộp | Hoàn thành hồ sơ Tuần 3 và Commit 06 (`31a2b50`) |
| 19/12/2026 | 23:05–23:45 | 40 phút | Bổ sung hướng dẫn triển khai tuần 3 (`week3-deployment-guide.md`), kiểm tra minh chứng email CloudWatch Alarm, chuẩn hóa khai báo AI, hoàn thiện Commit 07 và nộp báo cáo | Hoàn tất toàn bộ hồ sơ nâng cao và bàn giao tuần 3 |
| **Tổng cộng** | | **11 giờ 30 phút** | | |

## Tổng kết Tuần 3

- **Toàn bộ thời gian**: Tính theo giờ Việt Nam (`UTC+7`).
- **Thời gian nghiên cứu tài liệu**: **2 giờ 00 phút**.
- **Thời gian thiết kế giải pháp, triển khai và hoàn thiện**: **9 giờ 30 phút**.
- **Ghi chú**:
  - Các khoảng nghỉ (`14:20–14:30`, `16:50–18:10`, `20:30–21:00`, `22:05–22:15`, `23:00–23:05`) đã được trừ ra khỏi thời lượng làm việc.
  - Thời gian commit dùng để đối chiếu tiến độ, không thay thế nhật ký công việc.
