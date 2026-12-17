# Báo cáo Kiểm thử Vận hành Lambda, CloudWatch Logs & Idempotency (Phiên 1)

- **Ngày kiểm thử**: `17/12/2026` (AWS Learner Lab, `us-east-1`, profile `learnerlab`)
- **Hàm kiểm thử**: `weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`

## 1. Cấu hình xác minh trên AWS

- **Runtime / Kiến trúc**: `python3.11` / `x86_64`
- **IAM Role**: `arn:aws:iam::********2909:role/LabRole`
- **Memory / Timeout**: `weathercloud-thu-thap` (`256 MB` / `120s`), `weathercloud-kiem-tra-chuan-hoa` (`256 MB` / `60s`)
- **Secrets Manager**: `weathercloud/api-keys` tồn tại, gắn đủ 4 tags (`Project`, `Owner`, `Environment`, `Week=Week-02`).

## 2. Kết quả CloudWatch Logs thực tế

- **`/aws/lambda/weathercloud-thu-thap`**:
  - `Init Duration`: `495.08 ms` | `Duration`: `2,594.54 ms` | `Billed Duration`: `3,090 ms` | `Max Memory Used`: `97 MB`.
  - Log chỉ ghi đường dẫn S3 `raw/...`, không chứa API Key hoặc URL có query key.
- **`/aws/lambda/weathercloud-kiem-tra-chuan-hoa`**:
  - `Init Duration`: `550.78 ms` | `Duration`: `1,592.89 ms` | `Billed Duration`: `2,144 ms` | `Max Memory Used`: `99 MB`.

## 3. Kết quả kiểm thử Idempotency & Giới hạn xác minh

- Gọi `weathercloud-kiem-tra-chuan-hoa` **2 lần liên tiếp** với cùng bộ 4 tệp `raw/` của ngày `2026-12-17`:
  - Lần 1: `StatusCode: 200`, `hop_le: 4`, `quarantine: 0`.
  - Lần 2: `StatusCode: 200`, `hop_le: 4`, `quarantine: 0`.
  - Kết quả trên S3 (`thoi_tiet_20261217_03.jsonl`, `thoi_tiet_20261217_02.jsonl`, `khong_khi_20261217_03.jsonl`): mỗi tệp giữ nguyên **`1` dòng**, không sinh bản ghi trùng.
- **Lưu ý phạm vi xác minh**: Thử nghiệm idempotency này **mới xác minh trường hợp chạy lại cùng đầu vào (`cac_tep_raw` giống nhau)**, **chưa khẳng định cho toàn bộ các trường hợp** (ví dụ nếu thu thập 2 lần ở các phút khác nhau trong cùng 1 giờ UTC `HH` với các `raw` khác nhau, cơ chế `put_object` theo key `..._HH.jsonl` sẽ giữ bản ghi mới nhất của lần chạy sau thay vì gộp với bản ghi phút trước đó).

## 4. Kiểm thử tự động bổ sung (`pytest`)

- Bổ sung `tests/test_lambda_tuan2.py` (2 test cases: đọc Secrets Manager không lộ key khi lỗi; chạy lại `lambda_chuan_hoa` cùng đầu vào không trùng bản ghi).
- Tổng kết `pytest -v`: **28/28 tests PASS**.
