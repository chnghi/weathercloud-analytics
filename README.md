# WeatherCloud Analytics
## 1. Giới thiệu

WeatherCloud Analytics là hệ thống thu thập và phân tích dữ liệu
thời tiết, chất lượng không khí trên nền tảng AWS. Đây là đồ án cuối kỳ môn Điện toán đám mây.

## 2. Mục tiêu

- Thu thập dữ liệu tự động từ 3 nguồn API.
- Thu thập dữ liệu lịch sử trong 30 ngày.
- Kiểm tra và chuẩn hóa dữ liệu.
- Lưu trữ dữ liệu trên Amazon S3.
- Phân tích dữ liệu bằng AWS Glue và Amazon Athena.
- Hiển thị biểu đồ thời tiết và chất lượng không khí.
- Gửi cảnh báo khi AQI vượt ngưỡng.
- Giám sát, xử lý lỗi và tối ưu chi phí hệ thống.

## 3. Nguồn dữ liệu

- Open-Meteo
- OpenWeather
- Visual Crossing

Khu vực thu thập: Thành phố Hồ Chí Minh.
Tần suất thu thập dự kiến: 60 phút/lần.

## 4. Công nghệ sử dụng

- Python 3.11
- HTML, CSS, JavaScript
- Chart.js
- Amazon S3
- AWS Lambda
- Amazon EventBridge
- AWS Glue
- Amazon Athena
- AWS Step Functions
- Amazon CloudWatch
- Amazon SNS
- Amazon SQS
- AWS Secrets Manager

## 5. Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| src | Mã nguồn xử lý |
| infrastructure | Cấu hình AWS |
| sql | Truy vấn dữ liệu |
| dashboard | Giao diện hiển thị |
| scripts | Script hỗ trợ |
| tests | Kiểm thử |
| docs | Tài liệu và báo cáo |
| evidence | Minh chứng |
| tasks | Quản lý tiến độ |

## 6. Cài đặt

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt

Sao chép file .env.example thành .env và bổ sung cấu hình.

## 7. Môi trường triển khai

- AWS Learner Lab
- Region: us-east-1
- IAM: LabRole

## 8. Tiến độ

- [ ] Tuần 1: Nghiên cứu và thiết kế
- [ ] Tuần 2: Xây dựng chức năng cốt lõi
- [ ] Tuần 3: Tích hợp và tự động hóa
- [ ] Tuần 4: Kiểm thử và hoàn thiện

## 9. Lưu ý
Không công khai API Key và thông tin xác thực AWS.
Dự án đang trong quá trình phát triển.
