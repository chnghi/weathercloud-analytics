# Nhật ký công việc Tuần 2 (11/12/2026 – 18/12/2026)

- **Sinh viên thực hiện**: Châu Hữu Nghị (MSSV: `24110036`)
- **Mục tiêu Tuần 2**: Hoàn thiện pipeline thu thập dữ liệu 3 API, chuẩn hóa, Data Quality, Historical Backfill 30 ngày, đóng gói Lambda và triển khai S3 Data Lake / Glue / Athena.

## Bảng theo dõi thực hiện các giai đoạn

| Ngày | Bắt đầu | Kết thúc | Nội dung công việc | Kết quả thực tế |
|---|---|---|---|---|
| 17/12/2026 | 09:30 | 09:35 | **Giai đoạn 1**: Rà soát nhánh `develop` & `backup/prepared-code`, cập nhật `tasks/todo.md`, lập `docs/week2-scope.md`. | Hoàn thành danh sách file khôi phục có chọn lọc cho Tuần 2 (`769f493`). |
| 17/12/2026 | 09:42 | 09:45 | **Giai đoạn 2**: Khôi phục pipeline thu thập 3 API, chuẩn hóa UTC, Data Quality, lưu trữ & Backfill 30 ngày. | Đã khôi phục 15 tệp mã nguồn và kiểm tra `compileall` + `import` thành công (`85b2bbe`). |
| 17/12/2026 | 09:45 | 09:48 | **Giai đoạn 3**: Kiểm thử dữ liệu lịch sử 30 ngày (`2.832` bản ghi hợp lệ, `0` lỗi schema) & `pytest` Tuần 2. | Đạt `24/24` test PASS (`0.89s`), xác nhận OpenWeather thiếu 48h từ nguồn gốc (`822050f`). |
| 17/12/2026 | 09:48 | 09:53 | **Giai đoạn 4**: Khôi phục Lambda handlers Tuần 2, Glue ETL, Athena SQL, tách `weathercloud-tuan2.yaml`, chạy `cfn-lint` và đóng gói ZIP Linux x86_64. | `cfn-lint` sạch, ZIP `1.27 MB` (308 tệp, có `rpds/*.so`), `26/26` test PASS (`050bc24`). |
| 17/12/2026 | 10:02 | 10:05 | **Giai đoạn 5**: Cấu hình profile `learnerlab`, xác minh STS, `LabRole`, S3 Bucket `weathercloud-analytics-hcm-20261210`, kiểm tra quyền và tạo Secrets Manager `weathercloud/api-keys`. | Xác minh đầy đủ STS/S3/IAM và khởi tạo `weathercloud/api-keys` thành công. |

> **Lưu ý**: Không tự điền tổng số giờ làm việc giả của sinh viên; sinh viên tự tổng hợp giờ thực tế sau khi hoàn thành phiên làm việc.
