# Nhật ký công việc Tuần 2 (11/12/2026 – 18/12/2026)

- **Sinh viên thực hiện**: Châu Hữu Nghị (MSSV: `24110036`)
- **Mục tiêu Tuần 2**: Hoàn thiện pipeline thu thập dữ liệu 3 API, chuẩn hóa, Data Quality, Historical Backfill 30 ngày, đóng gói Lambda và triển khai S3 Data Lake / Glue / Athena (kế hoạch `9 giờ` thực tế).

## Bảng theo dõi thực hiện các giai đoạn

| Ngày | Bắt đầu | Kết thúc | Nội dung công việc | Kết quả thực tế |
|---|---|---|---|---|
| 17/12/2026 | 09:30 | 09:35 | **Giai đoạn 1**: Rà soát nhánh `develop` & `backup/prepared-code`, cập nhật `tasks/todo.md`, lập `docs/week2-scope.md`. | Hoàn thành danh sách file khôi phục có chọn lọc cho Tuần 2 (`769f493`). |
| 17/12/2026 | 09:42 | 09:45 | **Giai đoạn 2**: Khôi phục pipeline thu thập 3 API, chuẩn hóa UTC, Data Quality, lưu trữ & Backfill 30 ngày. | Đã khôi phục 15 tệp mã nguồn và kiểm tra `compileall` + `import` thành công (`85b2bbe`). |
| 17/12/2026 | 09:45 | 09:48 | **Giai đoạn 3**: Kiểm thử dữ liệu lịch sử 30 ngày (`2.832` bản ghi hợp lệ, `0` lỗi schema) & `pytest` Tuần 2. | Đạt `24/24` test PASS (`0.89s`), xác nhận OpenWeather thiếu 48h từ nguồn gốc (`822050f`). |
| 17/12/2026 | 09:48 | 09:53 | **Giai đoạn 4**: Khôi phục Lambda handlers Tuần 2, Glue ETL, Athena SQL, tách `weathercloud-tuan2.yaml`, chạy `cfn-lint` và đóng gói ZIP Linux x86_64. | `cfn-lint` sạch, ZIP `1.27 MB` (308 tệp, có `rpds/*.so`), `26/26` test PASS (`050bc24`). |
| 17/12/2026 | 10:02 | 10:05 | **Giai đoạn 5**: Cấu hình profile `learnerlab`, xác minh STS, `LabRole`, S3 Bucket `weathercloud-analytics-hcm-20261210`, kiểm tra quyền và tạo Secrets Manager `weathercloud/api-keys`. | Xác minh đầy đủ STS/S3/IAM và khởi tạo `weathercloud/api-keys` thành công (`593f014`). |
| 17/12/2026 | 10:05 | 10:09 | **Giai đoạn 6**: Upload Lambda ZIP, tạo & invoke 2 Lambda (`thu-thap`, `chuan-hoa`), đồng bộ 2.832 bản ghi lên S3 Data Lake, tạo Glue Database/Job & truy vấn Athena SQL. | 2 Lambda invoke `200 OK`; S3 đủ `2.832` bản ghi lịch sử; Athena query trả về `2.836` bản ghi (`1.442` thời tiết, `1.394` không khí). |
| 17/12/2026 | 10:45 | 10:50 *(+ phần SV đọc hiểu tự bổ sung)* | **Phiên 1 (Chuyên sâu)**: Kiểm tra cấu hình 2 Lambda, Secrets Manager, CloudWatch Logs, idempotency cùng đầu vào và bổ sung `tests/test_lambda_tuan2.py`. | `28/28` test PASS; CloudWatch Logs sạch; lưu báo cáo tại `docs/week2-lambda-verification.md` (`200ec5b`). |
| 17/12/2026 | 14:27 | 14:35 *(+ phần SV nghiệm thu tự bổ sung)* | **Phiên 2 (Chuyên sâu)**: Đối chiếu S3 Data Lake (`raw`/`processed`/`quarantine`), kiểm tra 2.832 bản ghi lịch sử 30 ngày (bao phủ 98,33%), 96 quarantine, đối chiếu raw 48h thiếu OpenWeather và 5 truy vấn Athena. | Khớp 100% giữa S3 và Athena (`2.836` bản ghi, `0` ID trùng, DataScanned < 0.7 MB/query); lưu báo cáo tại `docs/week2-s3-dq-athena-report.md`. |

> **Lưu ý**: Không tự điền tổng số giờ làm việc giả của sinh viên; sinh viên tự tổng hợp giờ thực tế sau khi hoàn thành phiên làm việc.
