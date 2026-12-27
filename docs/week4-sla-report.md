# Báo cáo Nghiệm thu Kiểm thử Vận hành và Đo lường SLA (Tuần 4 — Phiên 5)

## 1. Mục tiêu và Phạm vi Kiểm thử

- **Mục tiêu:** Đáp ứng yêu cầu nghiệm thu Tuần 3 của giảng viên về việc đo lường SLA trên nhiều chu kỳ vận hành tự động liên tiếp thay vì chỉ 1 lần kích hoạt EventBridge.
- **Phạm vi:** Đo **3 chu kỳ tự động liên tiếp** của EventBridge Rule `weathercloud-lich-thu-thap-60p` (`rate(60 minutes)`) kích hoạt Step Functions `weathercloud-pipeline` trong ngày `27/12/2026`.
- **Ngưỡng tham chiếu trong tài liệu đề tài ([architecture.md](architecture/architecture.md)):**
  - Availability (Tính sẵn sàng pipeline): `>= 99.0%`
  - Data Freshness (Độ tươi dữ liệu): `<= 65 phút` (ngưỡng cảnh báo stale của Lambda giám sát: `<= 90 phút`)
  - Data Completeness (Độ đầy đủ): `>= 95%`
  - Data Accuracy / Quality: `>= 98%`
  - RTO: `<= 2 giờ`

---

## 2. Môi trường và Phương pháp Đo

- **Môi trường:** AWS Academy Learner Lab (Account `975049902909`, Region `us-east-1`), 3 AWS Lambda (`weathercloud-thu-thap`, `weathercloud-kiem-tra-chuan-hoa`, `weathercloud-giam-sat`), Step Functions `weathercloud-pipeline`, EventBridge `weathercloud-lich-thu-thap-60p` (`Target: weathercloud-pipeline`, `MaximumRetryAttempts: 2`, `DLQ: weathercloud-eventbridge-dlq`), S3 `weathercloud-analytics-hcm-20261210`, CloudWatch `WeatherCloud/Pipeline` (8 Custom Metrics).
- **Thời gian bật/tắt Rule:** Bật `ENABLED` lúc `14:14:00+07:00`, tắt `DISABLED` lúc `17:06:34+07:00` ngày `27/12/2026`.
- **Phương pháp:** Đối chiếu chéo trực tiếp AWS Step Functions Execution History (`aws.events` input, Task outputs), Amazon S3 (`raw/`, `processed/`, `quarantine/`), CloudWatch Metrics (`WeatherCloud/Pipeline`, `AWS/States`, `AWS/Events`) và SQS DLQ, sau đó tổng hợp bằng [danh_gia_sla.py](../scripts/danh_gia_sla.py) từ [week4-sla-results.json](metrics/week4-sla-results.json).

---

## 3. Kết quả Chi tiết Từng Chu kỳ (UTC+7)

| Chỉ tiêu | Chu kỳ 1 | Chu kỳ 2 | Chu kỳ 3 |
|---|---|---|---|
| **Event ID** | `c6743dec-01ae-8288-fc0f-ddca1590884a` | `e0661521-f7ff-3093-b877-0914af9d1492` | `30c5ea3f-5bf0-ec94-58b6-fbbcb6f10c51` |
| **Execution Name** | `c6743dec-..._fdd172dd-...` | `e0661521-..._e881baa0-...` | `30c5ea3f-..._073d6924-...` |
| **Event Time** | `14:15:12` (`07:15:12Z`) | `15:15:12` (`08:15:12Z`) | `16:15:12` (`09:15:12Z`) |
| **Start → End** | `14:15:20.462` → `14:15:28.656` | `15:15:20.536` → `15:15:28.950` | `16:15:20.537` → `16:15:28.837` |
| **Trigger Delay** | `8,462s` | `8,536s` | `8,537s` |
| **Execution Duration** | `8,194s` | `8,414s` | `8,300s` |
| **End-to-End Latency** | `16,656s` | `16,950s` | `16,837s` |
| **Status / Pipeline** | `SUCCEEDED` (`thanh_cong_toan_phan`) | `SUCCEEDED` (`thanh_cong_toan_phan`) | `SUCCEEDED` (`thanh_cong_toan_phan`) |
| **Nguồn API / Bản ghi** | `3/3` — `4/4` (`0` quarantine, `0` trùng) | `3/3` — `4/4` (`0` quarantine, `0` trùng) | `3/3` — `4/4` (`0` quarantine, `0` trùng) |
| **Cảnh báo AQI** | `AQI_CAO_openweather` (`aqi=5`) | `AQI_CAO_openweather` (`aqi=5`) | `AQI_CAO_openweather` (`aqi=5`) |

*Ghi chú:* Không phát sinh execution thứ 4 ngoài 3 chu kỳ trên. Cảnh báo `AQI_CAO_openweather` phản ánh đúng dữ liệu chất lượng không khí thực tế tại TP. HCM, không phải lỗi thực thi pipeline.

---

## 4. Tổng hợp Chỉ số SLA và Đối chiếu Mục tiêu

| Chỉ tiêu | Công thức | Kết quả thực tế (`n=3`) | Mục tiêu đề tài | Đánh giá |
|---|---|---|---|---|
| **Execution Success Rate** | `SUCCEEDED / Tổng execution × 100%` | **100,0%** (`3/3`) | `>= 99.0%` | Đạt trong đợt đo (`n=3`) |
| **Full Pipeline Success Rate** | `thanh_cong_toan_phan / Tổng × 100%` | **100,0%** (`3/3`) | Chưa quy định ngưỡng riêng — tham khảo | Ổn định |
| **API Source Success Rate** | `Lượt API thành công / Dự kiến × 100%` | **100,0%** (`9/9` lượt) | Chưa quy định ngưỡng riêng — tham khảo | Ổn định |
| **Data Completeness** | `Bản ghi thu thập / Dự kiến × 100%` | **100,0%** (`12/12` bản ghi duy nhất) | `>= 95%` | Đạt trong đợt đo |
| **Data Quality Rate** | `Hợp lệ / (Hợp lệ + Quarantine) × 100%` | **100,0%** (`12` hợp lệ, `0` quarantine) | `>= 98%` | Đạt trong đợt đo |
| **Data Freshness** | `Execution End - Observation Time` | Min `0,094` — Mean `15,659` — Max `45,482` phút (`0` stale) | `<= 65 phút` (cảnh báo `<= 90 phút`) | Đạt |
| **Trigger Delay** | `Start Time - Event Time` | Min `8,462s` — Mean `8,512s` — Max `8,537s` | Chưa quy định ngưỡng chính thức — tham khảo | — |
| **Execution Duration** | `End Time - Start Time` | Min `8,194s` — Mean `8,303s` — Max `8,414s` | Chưa quy định ngưỡng chính thức — tham khảo | — |
| **End-to-End Latency** | `End Time - Event Time` | Min `16,656s` — Mean `16,814s` — Max `16,950s` | Chưa quy định ngưỡng chính thức — tham khảo | — |
| **Schedule Interval & Jitter** | `Event Time(i) - Event Time(i-1)` | `3.600,0s` (`60 phút`), jitter `0,0s` | `60 phút/lần` | Đạt chính xác |

---

## 5. Đối chiếu Amazon S3, CloudWatch và SQS

- **Amazon S3 (`weathercloud-analytics-hcm-20261210`):** Đã kiểm tra toàn bộ **12 object `raw/`** và **12 object `processed/`** phát sinh ở giờ `07`, `08`, `09` UTC ngày `27/12/2026` (riêng `visual_crossing` phân vùng giờ `06`, `07`, `08` UTC theo mốc quan sát). Xác nhận **12 Record ID duy nhất**, `0` bản ghi trùng lặp, `0` object `quarantine/` mới.
- **CloudWatch Custom Metrics (`WeatherCloud/Pipeline`, `period=60s`):** Tại cả 3 mốc `14:15:00`, `15:15:00`, `16:15:00+07:00`: `ThanhCongToanPhan=1.0`, `ThanhCongMotPhan=0.0`, `SoNguonThanhCong=3.0`, `SoNguonLoi=0.0`, `SoBanGhiHopLe=4.0`, `SoBanGhiQuarantine=0.0`, `TyLeDuLieuHopLe=100.0`, `SoNguonDuLieuCu=0.0`.
- **AWS/States & AWS/Events:** `ExecutionsStarted=1.0`, `ExecutionsSucceeded=1.0`, `ExecutionsFailed=0.0`, `ExecutionTime=[8194.0, 8414.0, 8300.0] ms`; `TriggeredRules=1.0`, `Invocations=1.0`; `FailedInvocations`: `No data available`.
- **SQS DLQ:** `weathercloud-dlq` giữ nguyên `1` message kiểm thử Tuần 3 (`ApproximateNumberOfMessages=1`), `weathercloud-eventbridge-dlq` có `0` message.

---

## 6. Giới hạn Thống kê & Sự cố Phiên Learner Lab

- **Giới hạn thống kê:** Cỡ mẫu **`n=3` chu kỳ** trong 3 giờ liên tiếp (`14:15–16:15`); kết quả `100%` phản ánh đợt đo thực tế này, **không** khẳng định uptime dài hạn `99,9%–100%` và chưa kiểm thử tải lớn.
- **Sự cố Learner Lab & Cách xử lý:** Phiên Learner Lab ban đầu hết hạn sau `~16:46+07:00` khiến AWS trả về `Explicit deny` (`voc-cancel-cred`) ở thời điểm kiểm tra `16:56+07:00`. Sinh viên đã khởi động lại Learner Lab và cập nhật credentials cục bộ cho profile `learnerlab`; ngay sau đó hệ thống đã xác minh đủ 3 execution hợp lệ (`14:15`, `15:15`, `16:15`), không có execution thứ 4 và tắt Rule `weathercloud-lich-thu-thap-60p` sang `DISABLED` lúc `17:06:34+07:00`. Trong môi trường production, cần cơ chế giám sát/cảnh báo vòng đời phiên và tự động ngắt lịch theo ngân sách.

---

## 7. Minh chứng & Công cụ liên quan

- Script tính SLA: [danh_gia_sla.py](../scripts/danh_gia_sla.py) | Kiểm thử: [test_tuan4_sla.py](../tests/test_tuan4_sla.py) | Dữ liệu kết quả: [week4-sla-results.json](metrics/week4-sla-results.json).
- **7 ảnh minh chứng SLA thực tế (`evidence/week-04/github-public/`):**
  - [20-sla-eventbridge-enabled-schedule.png](../evidence/week-04/github-public/20-sla-eventbridge-enabled-schedule.png) (`304.574` bytes, chụp `14:21:55`) — EventBridge Rule `weathercloud-lich-thu-thap-60p` trạng thái `Enabled` (`rate(60 minutes)`).
  - [21-sla-three-consecutive-executions.png](../evidence/week-04/github-public/21-sla-three-consecutive-executions.png) (`447.801` bytes, chụp `17:38:38`) — Step Functions Execution History hiển thị đủ 3 chu kỳ tự động liên tiếp `14:15`, `15:15`, `16:15` đều `Succeeded`.
  - [22-sla-cycle3-execution-success.png](../evidence/week-04/github-public/22-sla-cycle3-execution-success.png) (`334.030` bytes, chụp `17:39:00`) — Chi tiết execution Chu kỳ 3 (`30c5ea3f-..._073d6924-...`, `Succeeded`, `00:00:08.300`, Graph View 3 Task xanh).
  - [23-sla-eventbridge-execution-input.png](../evidence/week-04/github-public/23-sla-eventbridge-execution-input.png) (`329.701` bytes, chụp `17:39:18`) — Execution Input thể hiện `source: "aws.events"`, Event ID, Timestamp `2026-12-27T09:15:12Z` và Output `thanh_cong_toan_phan`.
  - [24-sla-cloudwatch-pipeline-metrics.png](../evidence/week-04/github-public/24-sla-cloudwatch-pipeline-metrics.png) (`321.412` bytes, chụp `17:41:09`) — CloudWatch Dashboard hiển thị `SoBanGhiHopLe=4`, `TyLeDuLieuHopLe=100%`, `SoNguonThanhCong=3`, `SoNguonDuLieuCu=0` qua cả 3 chu kỳ (`07:15`, `08:15`, `09:15` UTC).
  - [25-sla-eventbridge-disabled.png](../evidence/week-04/github-public/25-sla-eventbridge-disabled.png) (`304.594` bytes, chụp `17:39:45`) — EventBridge Rule `weathercloud-lich-thu-thap-60p` trạng thái `Disabled` sau khi tắt lúc `17:06:34`.
  - [26-sla-s3-processed-data.png](../evidence/week-04/github-public/26-sla-s3-processed-data.png) (`379.680` bytes, chụp `17:40:13`) — Amazon S3 tại `processed/thoi_tiet/nguon=open_meteo/nam=2026/thang=12/ngay=27/` hiển thị 3 object của 3 chu kỳ (`07`, `08`, `09` UTC).
