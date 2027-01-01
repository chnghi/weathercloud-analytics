# Bộ Câu hỏi Phản biện & Chuẩn bị Bảo vệ Đồ án (25 Câu — Tuần 4 Phiên 8)

1. **Vì sao chọn kiến trúc Serverless thay vì EC2/RDS?**
   - *Trả lời:* Tần suất thu thập 60 phút/lần chỉ chạy vài giây mỗi giờ (`~8,3s`), Serverless (Lambda, Step Functions, S3, Athena) giúp không tốn chi phí máy chủ chạy 24/7 và tự mở rộng khi cần.
   - *Đối chiếu:* [architecture.md](architecture/architecture.md), Cost Explorer mới nhất **`$0,59 USD`** Estimated (`2026-12-01`–`2026-12-28`, `14` services; mốc 8F-B trước đó là `$0,350774 USD`). *Hạn chế:* Phụ thuộc cold start và giới hạn thời gian/bộ nhớ Lambda.

2. **Vì sao dùng AWS Step Functions thay vì Lambda gọi nối tiếp trực tiếp?**
   - *Trả lời:* Step Functions tách biệt rõ 3 bước (Thu thập → Chuẩn hóa → Giám sát), cung cấp Retry/Backoff chuẩn hóa, nhánh Catch đưa lỗi vào DLQ và Graph View trực quan để debug.
   - *Đối chiếu:* [pipeline-state-machine.json](../infrastructure/step-functions/pipeline-state-machine.json). *Hạn chế:* Tốn phí theo state transition (`$25/1M` ngoài Free Tier).

3. **Vai trò của Amazon EventBridge trong hệ thống là gì?**
   - *Trả lời:* Kích hoạt tự động State Machine `weathercloud-pipeline` theo lịch `rate(60 minutes)` (`weathercloud-lich-thu-thap-60p`), hỗ trợ retry giao nhận và DLQ riêng.
   - *Đối chiếu:* [weathercloud-tuan3.yaml](../infrastructure/cloudformation/weathercloud-tuan3.yaml). *Hạn chế:* Đang giữ `DISABLED` ngoài lúc đo SLA để tránh phát sinh chi phí Learner Lab.

4. **Sự khác nhau giữa hai SQS DLQ (`weathercloud-dlq` và `weathercloud-eventbridge-dlq`)?**
   - *Trả lời:* `weathercloud-dlq` nhận lỗi nghiệp vụ/runtime từ nhánh `Catch` bên trong Step Functions; `weathercloud-eventbridge-dlq` nhận lỗi khi bản thân EventBridge không giao được sự kiện tới Step Functions Target.
   - *Đối chiếu:* [weathercloud-tuan3.yaml](../infrastructure/cloudformation/weathercloud-tuan3.yaml). *Hạn chế:* Đã kiểm chứng delivery DLQ ở Phiên 8F-B trên rule/DLQ test cô lập (`ERROR_CODE=NO_RESOURCE`), chưa cố tình phá hỏng rule vận hành chính.

5. **Cơ chế Retry hoạt động như thế nào?**
   - *Trả lời:* Cấu hình trên từng Task trong State Machine với `IntervalSeconds: 2`, `MaxAttempts: 3`, `BackoffRate: 2.0` (2s → 4s → 8s) cho lỗi tạm thời (`Lambda.*`, `LoiAPI`), không bật retry chồng ở tầng Lambda async.
   - *Đối chiếu:* [pipeline-state-machine.json](../infrastructure/step-functions/pipeline-state-machine.json), [test_tuan3_xu_ly_loi.py](../tests/test_tuan3_xu_ly_loi.py). *Hạn chế:* Nếu lỗi kéo dài quá ~14s tổng retry sẽ chuyển sang `Catch`.

6. **Khối Catch có nhiệm vụ gì?**
   - *Trả lời:* Bắt `States.ALL` khi vượt quá Retry hoặc gặp lỗi không thể phục hồi, bảo toàn payload gốc kèm `$.Error`/`$.Cause` để gửi vào `weathercloud-dlq` và phát thông báo lỗi qua SNS.
   - *Đối chiếu:* [pipeline-state-machine.json](../infrastructure/step-functions/pipeline-state-machine.json), ảnh `04`–`05` Tuần 3. *Hạn chế:* Không bắt được lỗi vượt payload limit `States.DataLimitExceeded`.

7. **Data Freshness được tính thế nào?**
   - *Trả lời:* So sánh thời điểm hiện tại UTC với `thoi_gian_utc` mới nhất trong `processed/` (hoặc `moc_theo_nguon`); nếu độ trễ `> 90 phút` hoặc không có bản ghi mới sẽ đánh dấu stale và gửi cảnh báo SNS.
   - *Đối chiếu:* [giam_sat_du_lieu.py](../src/monitoring/giam_sat_du_lieu.py), [app.js](../dashboard/js/app.js). *Hạn chế:* Dựa trên timestamp quan sát do API cung cấp.

8. **Vì sao không gộp các thang AQI của Open-Meteo và OpenWeather thành một?**
   - *Trả lời:* OpenWeather dùng thang 1–5, còn Open-Meteo cung cấp `european_aqi` và `us_aqi` theo chuẩn riêng; gộp chung sẽ sai lệch ngữ nghĩa y tế/môi trường nên phải lưu kèm `tieu_chuan_aqi` và `thang_aqi` riêng.
   - *Đối chiếu:* [data-schema.md](architecture/data-schema.md), [app.js](../dashboard/js/app.js). *Hạn chế:* Giao diện cần hiển thị 2 biểu đồ/thang đo riêng.

9. **SLA `100%` với `n=3` chu kỳ có ý nghĩa gì?**
   - *Trả lời:* Chứng minh pipeline tự động hoạt động ổn định trong 3 giờ liên tiếp (`14:15`, `15:15`, `16:15` ngày `27/12/2026`, `12/12` bản ghi hợp lệ, E2E latency `~16,81s`), nhưng **không** đủ cơ sở thống kê để khẳng định độ tin cậy dài hạn 99,9%.
   - *Đối chiếu:* [week4-sla-report.md](week4-sla-report.md). *Hạn chế:* Cỡ mẫu nhỏ (`n=3`) do giới hạn thời gian phiên Learner Lab.

10. **Vì sao AWS Glue ETL Job không chạy mỗi giờ?**
    - *Trả lời:* Glue tính phí tối thiểu theo DPU-hour (`$0,44/DPU-hour × 2 DPUs = $0,88/giờ`), chạy mỗi giờ sẽ tốn `~$1,34+/ngày`; thay vào đó hệ thống chạy Glue On-demand để gộp file khi cần phân tích.
    - *Đối chiếu:* [week4-cost-optimization-report.md](week4-cost-optimization-report.md). *Hạn chế:* Dữ liệu mới trong giờ chưa có ngay ở bảng `curated/` nếu chưa chạy Glue.

11. **Lợi ích của Parquet và Hive-style Partition (`nguon/nam/thang/ngay`)?**
    - *Trả lời:* Parquet nén Snappy dạng cột giúp giảm dung lượng lưu trữ và giảm lượng dữ liệu Athena phải quét (`627–840 B` ở Q2–Q3 trên phân vùng `ngay=27`), thay vì full-scan JSONL.
    - *Đối chiếu:* [glue_etl_tong_hop.py](../scripts/glue/glue_etl_tong_hop.py), ảnh `34`–`35`. *Hạn chế:* Cần chạy Glue ETL để chuyển đổi từ `processed/` sang `curated/`.

12. **Tại sao có `372` Delete Markers trên S3?**
    - *Trả lời:* Tất cả `372` delete markers nằm trong `curated/` và phát sinh đúng lúc `18:29` ngày `27/12` khi Glue ETL Phiên 6B dùng `partitionOverwriteMode = dynamic` ghi đè lại `124` partition cũ bằng UUID mới (`124 × 3` gồm `.parquet`, `/`, `_$folder$`), `0` partition bị mất file hiện hành.
    - *Đối chiếu:* [week4-cost-optimization-report.md](week4-cost-optimization-report.md) Mục 3. *Hạn chế:* Tích lũy `124` noncurrent `.parquet` cũ nếu chạy full-reprocess nhiều lần.

13. **Vai trò của S3 Versioning trong dự án?**
    - *Trả lời:* Bảo vệ dữ liệu khỏi ghi đè/xóa nhầm bằng cách giữ lại `142` noncurrent versions (ở `curated/`, `processed/`, `code/`) phía sau delete markers hoặc các lần cập nhật.
    - *Đối chiếu:* Mục 3 [week4-cost-optimization-report.md](week4-cost-optimization-report.md). *Hạn chế:* Cần cấu hình `NoncurrentVersionExpiration` khi lên production để tránh tăng chi phí lâu dài.

14. **S3 Lifecycle 90 ngày đã tiết kiệm chi phí thực tế chưa?**
    - *Trả lời:* **Chưa**, vì mới cấu hình ngày `27/12/2026` (chưa đủ 90 ngày) và hiện chỉ có `2` object ở `raw/` (`0` ở `processed/`) lớn hơn ngưỡng `128 KiB` của `STANDARD_IA`.
    - *Đối chiếu:* [lifecycle-tuan4.json](../infrastructure/s3/lifecycle-tuan4.json), [week4-cost-optimization-report.md](week4-cost-optimization-report.md). *Hạn chế:* File nhỏ `<128 KiB` nếu chuyển `STANDARD_IA` sẽ bị tính phí tối thiểu 128 KB.

15. **Chi phí ước tính khi vận hành 30 ngày là bao nhiêu?**
    - *Trả lời:* Nếu giữ nguyên tài nguyên cố định và chạy `720` chu kỳ/tháng (Glue 1 lần/tuần, Athena 30 queries): khoảng **`~$6,73/tháng`** trước Free Tier hoặc **`~$0,67/tháng`** sau Free Tier (so với **`~$6,31`** / **`~$0,40`** khi tạm dừng).
    - *Đối chiếu:* Mục 4 [week4-cost-optimization-report.md](week4-cost-optimization-report.md). *Hạn chế:* Free Tier không áp dụng đồng nhất trên mọi tài khoản Learner Lab.

16. **Vì sao giữ EventBridge ở trạng thái `DISABLED`?**
    - *Trả lời:* Sau khi đo đủ 3 chu kỳ SLA, tắt rule để tránh phát sinh `24` execution/ngày, tiêu tốn API quota miễn phí và giữ chi phí thấp trên tài khoản học tập.
    - *Đối chiếu:* Ảnh `25` Tuần 4. *Hạn chế:* Không có dữ liệu mới tự động sau khi tắt cho đến khi bật lại.

17. **`LabRole` có đáp ứng hoàn toàn nguyên tắc Least Privilege không?**
    - *Trả lời:* **Không khẳng định đáp ứng**, vì `LabRole` là IAM Role dựng sẵn của AWS Academy Learner Lab có quyền rộng hơn mức tối thiểu cần thiết cho từng Lambda; sinh viên không tự ý sửa đổi để tuân thủ giới hạn môi trường Lab.
    - *Đối chiếu:* [architecture.md](architecture/architecture.md) Mục 8, [week2-security-cost-report.md](week2-security-cost-report.md). *Hạn chế:* Cần tách IAM Role riêng khi đưa lên production.

18. **Weather & Air Quality Dashboard có chạy realtime không?**
    - *Trả lời:* **Không**, Dashboard là trang web tĩnh đọc tệp snapshot cục bộ `dashboard/data/latest.json` do `scripts/xuat_dashboard_tu_aws.py` xuất chỉ đọc từ S3, giúp không tốn chi phí hosting và không lộ credentials AWS lên trình duyệt.
    - *Đối chiếu:* [app.js](../dashboard/js/app.js), [xuat_dashboard_tu_aws.py](../scripts/xuat_dashboard_tu_aws.py). *Hạn chế:* Người dùng cần chạy lại script xuất khi muốn cập nhật dữ liệu mới nhất.

19. **Nếu hết thời gian phiên hoặc mất quyền Learner Lab thì làm gì?**
    - *Trả lời:* Dữ liệu/tài nguyên trên AWS được giữ trong thời gian Lab còn hiệu lực; khi cần chỉ cần Start Lab lại để làm mới STS credentials (`learnerlab` profile) hoặc tái triển khai mã nguồn từ Git + CloudFormation.
    - *Đối chiếu:* [week3-deployment-guide.md](week3-deployment-guide.md). *Hạn chế:* AWS Academy có thể reset tài khoản khi kết thúc khóa học.

20. **Có thể tái triển khai hệ thống bằng cách nào?**
    - *Trả lời:* Clone nhánh `develop`, cài `requirements.txt` (đã có `PyYAML`), đóng gói Lambda bằng `scripts/dong_goi_lambda.py`, triển khai tài nguyên nền + `weathercloud-tuan3.yaml` + `weathercloud-tuan4.yaml` + `cau_hinh_s3_lifecycle.py`.
    - *Đối chiếu:* [week2-deployment-guide.md](week2-deployment-guide.md), [week3-deployment-guide.md](week3-deployment-guide.md). *Hạn chế:* Tuần 1–2 chưa gom hết vào một CloudFormation root stack.

21. **Quy trình Cleanup tài nguyên an toàn thực hiện thế nào?**
    - *Trả lời:* Chờ sau khi bảo vệ đồ án → sao lưu snapshot cuối → xóa CFN stacks theo thứ tự (`weathercloud-tuan4`, `weathercloud-tuan3`) → xóa tài nguyên Tuần 1–2 → xóa toàn bộ versions & delete markers trong S3 bucket trước khi `delete-bucket` → xóa Secrets Manager.
    - *Đối chiếu:* [cleanup-guide.md](cleanup-guide.md). *Hạn chế:* Hiện chưa thực thi (`CLEANUP NOT EXECUTED`).

22. **Cách kiểm tra dữ liệu không bị trùng lặp (`Idempotency`)?**
    - *Trả lời:* Mỗi bản ghi có `id_ban_ghi` xác định duy nhất từ `(nguon, loai_du_lieu, thoi_gian_utc)`, lưu JSONL theo khóa giờ UTC và khử trùng bằng `Window.partitionBy("id_ban_ghi")` trong Glue ETL.
    - *Đối chiếu:* [kiem_tra_chat_luong.py](../src/validation/kiem_tra_chat_luong.py), [glue_etl_tong_hop.py](../scripts/glue/glue_etl_tong_hop.py). *Cập nhật 8F-B:* Đã kiểm chứng replay live trên prefix cô lập (không tăng số bản ghi nghiệp vụ, SHA-256 đầu ra giữ nguyên; không tuyên bố exactly-once delivery).

23. **Cách đối chiếu dữ liệu giữa JSONL (`processed/`) và Parquet (`curated/`)?**
    - *Trả lời:* Đối chiếu tổng số bản ghi theo phân vùng ngày/nguồn qua Athena SQL trên 2 bảng `processed` và `curated` trong `weathercloud_db` (ví dụ ngày `27/12/2026` khớp số lượng bản ghi hợp lệ).
    - *Đối chiếu:* [week4-aws-integration-report.md](week4-aws-integration-report.md), ảnh `34`–`36`. *Hạn chế:* Cần chạy Glue ETL trước khi đối chiếu nếu có dữ liệu mới.

24. **AI đã hỗ trợ những phần nào và sinh viên tự kiểm tra phần nào?**
    - *Trả lời:* AI hỗ trợ viết khung mã nguồn, test, CloudFormation template, tổng hợp báo cáo và chụp/đối chiếu một phần thao tác qua Chrome DevTools MCP; sinh viên trực tiếp thiết kế kiến trúc, đăng nhập AWS/email xác nhận SNS, kiểm tra toàn bộ kết quả thực tế, duyệt từng commit và chịu trách nhiệm nội dung.
    - *Đối chiếu:* [ai-usage.md](ai-usage.md). *Trạng thái:* Đã hoàn thiện khai báo AI và worklog Tuần 4 (`docs/worklogs/week-04.md`) tại Phiên 9D Final.

25. **Nếu đưa hệ thống lên Production thực tế cần cải thiện những gì?**
    - *Trả lời:* Tách IAM Role theo nguyên tắc Least Privilege, gom toàn bộ hạ tầng vào một IaC pipeline (CI/CD), chuyển Glue ETL sang incremental/Job Bookmark, thêm `NoncurrentVersionExpiration`, bật EventBridge liên tục kèm AWS Budgets Alert và chuyển Dashboard sang CloudFront/S3 hoặc API Gateway có xác thực.
    - *Đối chiếu:* [architecture.md](architecture/architecture.md) Mục 8. *Hạn chế:* Các hạng mục này nằm ngoài phạm vi tài nguyên miễn phí của Learner Lab.

---

## Bổ sung Phiên 8B (Câu 26–37: CI/CD, Coverage, IAM & Reproducibility)

26. **CI (Continuous Integration) khác CD (Continuous Delivery/Deployment) như thế nào trong dự án?**
    - *Trả lời:* CI tự động chạy kiểm thử (`pytest`, `coverage`, `cfn-lint`, `compileall`, `node --check`) khi push/PR để phát hiện lỗi sớm; CD là bước tự động triển khai lên AWS. Dự án chỉ triển khai CI ở [.github/workflows/ci.yml](../.github/workflows/ci.yml).
27. **Vì sao không tự động deploy AWS (CD) từ GitHub Actions?**
    - *Trả lời:* Credentials của AWS Academy Learner Lab là STS token tạm thời (~4 giờ), không phù hợp lưu vào GitHub Secrets dài hạn và dễ phát sinh chi phí hoặc thay đổi tài nguyên đang dùng để bảo vệ.
28. **GitHub Actions Workflow hoạt động khi nào và dùng quyền gì?**
    - *Trả lời:* Chạy khi `push` hoặc `pull_request` vào `develop`/`main` và `workflow_dispatch`, với quyền tối thiểu `permissions: contents: read`.
29. **Coverage được tính như thế nào trong dự án?**
    - *Trả lời:* Dùng `pytest-cov --cov-branch` đo đồng thời dòng lệnh (`Stmts`/`Miss`) và rẽ nhánh (`Branch`/`BrPart`) trên `src/` và `scripts/`.
30. **Vì sao Combined Coverage khác Line Coverage?**
    - *Trả lời:* Line Coverage chỉ tính tỷ lệ dòng lệnh đã chạy, còn Combined Coverage (`(covered_lines + covered_branches) / (total_lines + total_branches)`) phạt cả các nhánh `if/else` chưa đi qua đủ 2 hướng (`BrPart`).
31. **Vì sao coverage cao (`95%` trên `src/`) không đồng nghĩa không còn lỗi?**
    - *Trả lời:* Unit test dùng mock cho API ngoài và AWS SDK nên không bắt được lỗi sai lệch dữ liệu thực tế từ API, lỗi cấu hình IAM/SCP hoặc giới hạn timeout mạng thật.
32. **Least Privilege trong Production khác `LabRole` như thế nào?**
    - *Trả lời:* Production tách 8 IAM Role riêng theo từng hàm/dịch vụ (giới hạn `s3:PutObject` vào `raw/*`, `GetSecretValue` vào đúng Secret ARN, `PutMetricData` theo `cloudwatch:namespace`), thay vì dùng chung một `LabRole` rộng quyền. Xem [least-privilege-design.md](security/least-privilege-design.md).
33. **Tại sao chưa thực hiện live test cho EventBridge Delivery DLQ?**
    - *Trả lời:* EventBridge Delivery DLQ chỉ kích hoạt khi EventBridge không thể giao sự kiện tới target (ví dụ target bị xóa hoặc mất quyền). Thử nghiệm trên production sẽ làm ảnh hưởng rule đang vận hành; Phiên 8F-B đã test live thành công trên rule/DLQ cô lập (`ERROR_CODE=NO_RESOURCE`, xem Câu 68).
34. **Kiểm thử Idempotency hiện tại có những giới hạn gì?**
    - *Trả lời:* Đã kiểm chứng replay trên `lambda_chuan_hoa`, `luu_jsonl_idempotent_cuc_bo`, `Window.partitionBy("id_ban_ghi")` trong Glue, và kiểm chứng live trên prefix cô lập ở Phiên 8F-B (giữ nguyên distinct ID và SHA-256 đầu ra, không tuyên bố exactly-once delivery).
35. **Vì sao dữ liệu S3 `curated/` có `372` Delete Markers?**
    - *Trả lời:* Do Glue ETL Phiên 6B dùng `partitionOverwriteMode = dynamic` ghi đè lại `124` partition từ Tuần 2 bằng UUID mới (`124 × 3` gồm `.parquet`, `/`, `_$folder$`), không làm mất dữ liệu hiện hành (`0` partition thiếu file).
36. **Làm sao tái triển khai toàn hệ thống từ đầu?**
    - *Trả lời:* Thực hiện đúng 18 bước phụ thuộc trong [deployment-guide.md](deployment-guide.md): clone `develop`, cài `requirements.txt`, tạo S3 + Secret, đóng gói Lambda ZIP, triển khai Lambda + CFN `tuan3`/`tuan4`, Glue/Athena và S3 Lifecycle.
37. **Vì sao đến nay vẫn chưa thực hiện Cleanup tài nguyên AWS?**
    - *Trả lời:* Để bảo toàn toàn bộ pipeline, dữ liệu S3 và Dashboard phục vụ demo, đối chiếu minh chứng và phản biện trước hội đồng; chỉ chạy [cleanup-guide.md](cleanup-guide.md) sau khi bảo vệ xong.

---

## Bổ sung Phiên 8C (Câu 38–45: Static Security, Recovery Runbook & Multi-Viewport Audit)

38. **Dự án đã kiểm tra bảo mật tĩnh mã nguồn bằng những phương pháp nào?**
    - *Trả lời:* Kết hợp `pip-audit` (runtime + dev dependencies, `0` lỗ hổng), quét AST phát hiện lệnh nguy hiểm (`eval`, `exec`, `subprocess(shell=True)`, bare `except:` → `0` phát hiện), secret scan regex và kiểm tra JSON IAM policy mẫu.
    - *Đối chiếu:* [week4-maximum-quality-audit.md](week4-maximum-quality-audit.md). *Hạn chế:* Không thay thế cho kiểm thử thâm nhập (pentest) trên môi trường production.
39. **CI Quality Gates chặn merge/push lỗi như thế nào?**
    - *Trả lời:* Workflow [.github/workflows/ci.yml](../.github/workflows/ci.yml) bắt buộc toàn bộ pytest PASS (bản cuối **`127/127`**, `src/` `95,44%`, `scripts/` `87,87%`), `cfn-lint`, `compileall` và `node --check` sạch.
40. **Làm sao bảo đảm CI YAML chạy ổn định cross-platform (Windows local vs Ubuntu runner)?**
    - *Trả lời:* Dùng `pathlib.Path` chuẩn POSIX trong Python, không hardcode backslash `\` trong `ci.yml`, và chạy mô phỏng toàn bộ bước CI trên bản clone sạch trước khi push.
41. **Nếu cần phục hồi một phiên bản file Parquet cũ từ S3 Versioning thì làm thế nào?**
    - *Trả lời:* Liệt kê `VersionId` bằng `aws s3api list-object-versions`, tải bản noncurrent về thư mục tạm để kiểm tra schema, sau đó mới copy/xóa `DeleteMarker` theo `VersionId` nếu được phê duyệt và đối chiếu lại qua Athena.
    - *Đối chiếu:* [cleanup-guide.md](cleanup-guide.md) Mục 4.
42. **Dashboard xử lý dữ liệu đến muộn hoặc snapshot cũ như thế nào?**
    - *Trả lời:* Hàm `kiemTraDuLieuCu` so sánh mốc `thoi_gian_utc` mới nhất với `Date.now()`; nếu `> 90 phút` sẽ hiển thị cảnh báo `Snapshot cũ (> 90 phút)` và không tự làm giả dữ liệu mới.
43. **Kết quả kiểm tra Responsive của Weather Dashboard trên các thiết bị?**
    - *Trả lời:* Kiểm tra trực tiếp bằng Chrome DevTools MCP trên `390px` (Mobile), `768px` (Tablet), `1280px` (Laptop) và `1440px` (Desktop) đều `overflow: false` và `0` lỗi JavaScript.
44. **Khi phiên AWS Learner Lab hết hạn (`voc-cancel-cred`), hệ thống bị ảnh hưởng gì?**
    - *Trả lời:* STS credentials tạm thời bị vô hiệu hóa nên không gọi được AWS CLI/Console cho đến khi sinh viên Start Lab lại qua giao diện AWS Academy; mã nguồn, test local và CI trên GitHub vẫn hoạt động bình thường.
45. **Những điểm nào có khả năng bị trừ điểm nếu giảng viên chấm khắt khe, và hướng xử lý?**
    - *Trả lời:* `LabRole` không tách Least Privilege thật, SLA `n=3`, S3 Lifecycle chưa đủ 90 ngày, Dashboard snapshot cục bộ, Forecasting offline (AQI Skill âm) và chưa chạy cleanup trước bảo vệ — đều là giới hạn có chủ đích hoặc do Learner Lab, đã có phương án giải trình rõ ràng và kế hoạch Production tương ứng.


---

## 8. Dự báo Chất lượng Không khí & Đánh giá Đa mô hình (Phiên 8E — 20 Câu hỏi)

46. **Vì sao chọn chuỗi `open_meteo` 720 giờ (`2026-11-09` → `2026-12-08`) thay vì `openweather`?**
    - *Trả lời:* `open_meteo` có đúng 720 giờ liên tiếp (`0` giờ thiếu) và khớp 720/720 bản ghi thời tiết cùng nguồn; `openweather` bị thiếu 48 giờ trong giai đoạn lịch sử.
47. **Dữ liệu Open-Meteo dùng để backtest có phải quan trắc trạm mặt đất độc lập không?**
    - *Trả lời:* Không. Đây là dữ liệu mô hình/tái phân tích từ Open-Meteo Air Quality API, nên kết quả chỉ phản ánh *retrospective backtest* trên dữ liệu lịch sử đã thu thập.
48. **Vì sao tách Train (360h) / Validation (120h) / Held-out Test (240h)?**
    - *Trả lời:* Để giữ nguyên thứ tự thời gian, dùng Validation chọn siêu tham số và ước lượng khoảng tin cậy 90%, còn Held-out Test hoàn toàn tách biệt để đánh giá khách quan.
49. **Rolling-Origin Backtest khác gì K-fold Cross-Validation thông thường?**
    - *Trả lời:* K-fold xáo trộn ngẫu nhiên sẽ gây rò rỉ tương lai vào quá khứ; Rolling-Origin luôn dự báo tiến về phía trước từ gốc thời gian $t$ với dữ liệu $\le t$.
50. **Vì sao cài đặt thuần Python (`stdlib`) thay vì thêm `scikit-learn` hay `statsmodels`?**
    - *Trả lời:* Giữ gọn nhẹ cho môi trường Lambda/CI (`0` phụ thuộc nặng, `0` lỗ hổng `pip-audit`) và giải trực tiếp phương trình chuẩn Ridge bằng khử Gauss.
51. **Vì sao trong Ridge Regression không phạt hệ số chặn (intercept index 0)?**
    - *Trả lời:* Phạt intercept sẽ làm chệch mức trung bình dự báo (*bias*) về 0 khi dữ liệu không chuẩn hóa tâm.
52. **Những đặc trưng nào được đưa vào `Ridge Autoregressive`?**
    - *Trả lời:* Các độ trễ nhân quả ($y_t, y_{t-1}, y_{t-2}, y_{t-5}, y_{t-11}, y_{t-23}$), trung bình trượt 6h và 24h kết thúc tại $t$, mã hóa chu kỳ $\sin/\cos$ giờ đích $t+h$, và tùy chọn thời tiết tại gốc $t$.
53. **Có dùng thời tiết tương lai $t+h$ làm đầu vào cho mô hình không?**
    - *Trả lời:* Tuyệt đối không. Chỉ dùng thời tiết tại gốc $t$ để tránh *oracle leakage*.
54. **Vì sao chọn MAE làm thước đo chính thay vì chỉ dùng RMSE?**
    - *Trả lời:* MAE dễ diễn giải trực tiếp theo đơn vị µg/m³ hoặc AQI và ít bị chi phối quá mức bởi một vài đỉnh ô nhiễm đột biến.
55. **Skill Score so với Persistence được tính như thế nào?**
    - *Trả lời:* $\text{Skill} = (1 - \text{MAE}_{\text{model}} / \text{MAE}_{\text{persistence}}) \times 100\%$.
56. **Kết quả tốt nhất trên `pm2_5` và `pm10` là bao nhiêu?**
    - *Trả lời:* `Ridge Autoregressive` đạt MAE `9,6202` (`+25,72%` Skill) cho `pm2_5` và `10,1065` (`+24,19%` Skill) cho `pm10` trên tập Held-out Test (`148` lượt đánh giá/biến).
57. **Tại sao với `aqi`, `Seasonal Naive (24h)` được chọn trên Validation nhưng `Ridge` lại tốt hơn trên Test?**
    - *Trả lời:* Trong 5 ngày Validation `Seasonal Naive` có Validation MAE thấp hơn nhẹ (`9,4330`), nên giao thức cố định chọn mô hình này; trên Test `Ridge` đạt `7,7842` (`+9,92%` Skill). Giữ nguyên kết quả chứng minh không *test-set peeking*.
58. **Tại sao không phạt hay loại bỏ Persistence ở horizon 1h?**
    - *Trả lời:* Ở `1h`, quán tính chuỗi thời gian rất mạnh (`Persistence` MAE `5,9973`), nhưng `Ridge AR` vẫn vượt qua (`5,4515`, `+9,10%` Skill) và đặc biệt vượt trội ở `6h–24h` (`+23%` đến `+33%`).
59. **Khoảng tin cậy 90% (Prediction Interval) được tính bằng cách nào?**
    - *Trả lời:* Dùng phân vị thực nghiệm (`q05`, `q95`) của phần dư Validation theo từng `(target, model, horizon)`, không chạm vào tập Test.
60. **Độ phủ thực tế (Empirical Coverage 90% PI) trên tập Test đạt bao nhiêu?**
    - *Trả lời:* Với `Ridge AR`, độ phủ đạt `84,46%` (`pm2_5`), `85,81%` (`pm10`) và `91,22%` (`aqi`).
61. **Kiểm định chống rò rỉ (`Leakage Invariance Audit`) hoạt động ra sao?**
    - *Trả lời:* Gây nhiễu `+500.0` lên toàn bộ dữ liệu từ `origin_idx + 1` trở đi và kiểm tra sai lệch dự báo trên toàn bộ 60 tổ hợp `(5 mô hình × 3 biến × 4 horizon)`.
62. **Kết quả kiểm định chống rò rỉ đạt bao nhiêu?**
    - *Trả lời:* `60/60` đạt với `max_abs_diff = 0.0`.
63. **Dự báo 24h mới nhất được neo tại thời điểm nào?**
    - *Trả lời:* Neo tại điểm cắt cuối của chuỗi liên tục `2026-12-08T23:00:00Z` trong `forecast_24h.json`.
64. **Làm sao bảo đảm các tệp kết quả dự báo không bị sửa đổi âm thầm?**
    - *Trả lời:* Toàn bộ tệp JSON/CSV trong `docs/forecasting/results/` được băm vào `SHA256SUMS.txt` và kiểm tra tự động trong `pytest`.
65. **Hướng phát triển tiếp theo nếu triển khai sản xuất thực tế?**
    - *Trả lời:* Huấn luyện lại định kỳ khi đủ dữ liệu liên tục mới, tích hợp dữ liệu trạm quan trắc mặt đất để hiệu chuẩn sai số mô hình, và cập nhật `forecast_24h.json` tự động sau mỗi chu kỳ Step Functions.
66. **Tại sao không sử dụng LSTM hoặc Transformer cho bài toán này?**
    - *Trả lời:* Chuỗi liên tục chỉ có 720 giờ (`360h` train khởi tạo) — quá nhỏ cho mạng sâu nhiều tham số (dễ *overfit*), đồng thời `Ridge Autoregressive` thuần Python chạy nhanh, giải tích xác định, giải thích được hệ số và không tăng kích thước/lỗ hổng phụ thuộc cho Lambda.
67. **Vì sao không khẳng định khoảng dự báo 90% đạt bảo đảm thống kê tuyệt đối?**
    - *Trả lời:* Độ phủ thực tế đạt `84,46%` (`pm2_5`) và `85,81%` (`pm10`) — có thể do sự thay đổi phân phối hoặc các đỉnh PM2.5 đột biến trong tập Test vượt biên độ 5 ngày Validation (chưa thực hiện kiểm định tính dừng), và chúng tôi không nới khoảng theo tập Test để giữ tính khách quan.


---

## 9. Độ tin cậy AWS, Kiến trúc Production & Khắc phục CI (Phiên 8F — 14 Câu hỏi)

68. **EventBridge Delivery DLQ khác pipeline DLQ như thế nào?**
    - *Trả lời:* Pipeline DLQ (`weathercloud-dlq`) nhận lỗi khi Step Functions đã chạy và Lambda/State bị lỗi qua nhánh `Catch`; còn EventBridge Delivery DLQ (`weathercloud-eventbridge-dlq`) nhận sự kiện khi chính EventBridge không gọi/phân phối được sự kiện tới target.
69. **Vì sao một execution `SUCCEEDED` chưa đủ để kết luận toàn bộ dữ liệu hợp lệ?**
    - *Trả lời:* Vì một nguồn API có thể lỗi cục bộ hoặc dữ liệu bẩn bị đẩy vào `quarantine/` mà pipeline vẫn kết thúc `SUCCEEDED` có kiểm soát; cần kiểm tra thêm `Custom Metrics`, `Data Completeness`, và tỷ lệ `quarantine`.
70. **Idempotency khác `exactly-once delivery` như thế nào?**
    - *Trả lời:* `Exactly-once delivery` là bảo đảm ở tầng truyền tải; còn hệ thống của chúng ta chứng minh *idempotent processing* (xử lý lặp lại cùng `id_ban_ghi` không tạo bản ghi trùng trong kết quả nghiệp vụ), dù S3 Versioning có thể sinh thêm object version khi ghi đè.
71. **S3 `delete marker` và `noncurrent versions` là gì? Làm thế nào phục hồi dữ liệu?**
    - *Trả lời:* Khi xóa object trên bucket bật Versioning, S3 đặt một *delete marker* che object chứ không xóa mất phiên bản cũ (*noncurrent versions*). Phục hồi bằng cách xóa delete marker hoặc `copy-object` chỉ định `VersionId` của phiên bản V1.
72. **Vì sao chưa cleanup tài nguyên AWS trước bảo vệ?**
    - *Trả lời:* Để giữ nguyên tài nguyên sống cho giảng viên kiểm chứng trực tiếp trên AWS Console/CLI khi chấm đồ án (`CLEANUP NOT EXECUTED — WAITING FOR STUDENT APPROVAL AFTER PROJECT DEFENSE`).
73. **Vì sao S3 Lifecycle 90 ngày chưa chuyển lớp lưu trữ thực tế?**
    - *Trả lời:* Dữ liệu mới thu thập trong tháng 12/2026 (chưa đủ 90 ngày tuổi) và Lifecycle chỉ chuyển các object `> 128 KiB` sang `STANDARD_IA`.
74. **Tại sao `LabRole` chưa đáp ứng hoàn toàn Least Privilege?**
    - *Trả lời:* AWS Academy Learner Lab chặn `iam:CreateRole` nên mọi dịch vụ dùng chung `LabRole` có phạm vi quyền rộng; chúng tôi đã viết sẵn 4 policy JSON tách quyền cho Production tại `infrastructure/iam/`.
75. **Kiến trúc triển khai hiện tại khác Production đề xuất như thế nào?**
    - *Trả lời:* Production tách Dev/Test/Prod, dùng IAM Role riêng từng dịch vụ + KMS CMK, Glue Job Bookmarks incremental, Dashboard qua CloudFront + WAF + Cognito thay vì snapshot tĩnh, dự báo định kỳ và AWS Budgets/Anomaly Detection.
76. **Nếu mở rộng lên nhiều thành phố thì bottleneck nằm ở đâu?**
    - *Trả lời:* Ở số lượng API calls tuần tự/rate-limit của API ngoài, kích thước file nhỏ lẻ trên S3, số chiều Custom Metrics CloudWatch, và việc Glue ETL chạy full-scan `processed/` nếu chưa bật Job Bookmarks.
77. **Chi phí vận hành tăng theo yếu tố nào?**
    - *Trả lời:* Tăng theo tần suất chạy (Step Functions transitions), số lượng thành phố/nguồn (Custom Metrics & API calls), tần suất Glue DPU-hours, và dung lượng quét Athena nếu không dùng Parquet + Partition Projection.
78. **Vì sao GitHub Actions thất bại tại Commit 11 và Commit 12?**
    - *Trả lời:* Commit 11 lỗi vì 2 test mới đọc `dashboard/data/latest.json` (tệp bị `.gitignore` trên runner); Commit 12 bỏ phụ thuộc `latest.json` nhưng lộ lỗi lệch SHA-256 trên Linux do `.csv` ghi CRLF trên Windows.
79. **Vì sao SHA-256 khác nhau giữa Windows và Linux?**
    - *Trả lời:* Do Python `csv.DictWriter` trên Windows mặc định `lineterminator="\r\n"` (2 byte CRLF), còn Git checkout trên `ubuntu-latest` dùng `\n` (1 byte LF), làm thay đổi byte thô khi băm SHA-256.
80. **Cách khắc phục dứt điểm và xác minh khả năng tái lập từ clean clone?**
    - *Trả lời:* Ghi toàn bộ artifact với `encoding="utf-8", newline="\n"` + `lineterminator="\n"`, thêm `.gitattributes` ép `eol=lf`, và kiểm chứng `122/122` pytest trên cả hai clean clone `core.autocrlf=false` và `true` (không có `latest.json`) lẫn GitHub Actions `ubuntu-latest`.
81. **Vai trò của 11 Architecture Decision Records (ADRs) trong đồ án là gì?**
    - *Trả lời:* Ghi lại minh bạch bối cảnh, phương án cân nhắc, đánh đổi chi phí/bảo mật/hiệu năng của từng lựa chọn kỹ thuật (Serverless, Step Functions, S3, Parquet, Partition Projection, LabRole, Offline Forecasting).
