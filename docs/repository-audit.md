# Báo cáo Rà soát Repository (Repository Audit) — Tuần 1

- **Nhánh kiểm tra**: `develop`
- **Repository**: https://github.com/chnghi/weathercloud-analytics

## 1. Các file đã cập nhật / tạo mới

- `README.md`: Viết lại đầy đủ 20 mục, sơ đồ Mermaid, bảng kế hoạch 4 tuần và liên kết tài liệu.
- `docs/README.md`: Tạo mới trang mục lục điều hướng tài liệu.
- `docs/weekly-reports/week-01.md`: Chuẩn hóa định dạng Markdown, bổ sung sơ đồ Mermaid dự kiến toàn hệ thống, link ảnh minh chứng theo từng mục AWS, bảng vấn đề phát sinh (bao gồm sự cố nộp nhầm ZIP và xử lý ảnh), bảng nghiệm thu Tuần 1, lịch sử commit phân tách đã push/local và kế hoạch Tuần 2.
- `docs/worklogs/week-01.md`: Khôi phục định dạng bảng Markdown chuẩn, giữ nguyên toàn bộ giờ làm việc thực tế của sinh viên (`8 giờ 20 phút`).
- `docs/ai-usage.md`: Chuẩn hóa bảng khai báo ChatGPT (`GPT-6.2 Thinking`) và Antigravity (`Gemini 4 Hydrogen Medium`).
- `docs/evidence-checklist.md`: Đồng bộ danh sách 8 ảnh minh chứng Tuần 1 kèm đường dẫn trực tiếp tới `evidence/week-01/github-public/*.png`.
- `docs/repository-audit.md`: Báo cáo rà soát tổng thể này.

## 2. Tài liệu còn thiếu (Theo lộ trình Tuần 2–4)

- Tài liệu kiểm thử (`docs/testing-report.md`), hướng dẫn triển khai chi tiết (`docs/deployment-guide.md`) và các báo cáo tuần 2–4 chưa đưa vào nhánh `develop` vì thuộc phạm vi Tuần 2–4 (đã chuẩn bị trước ở nhánh `backup/prepared-code`).

## 3. Liên kết nội bộ đã kiểm tra

- Toàn bộ liên kết từ `README.md` và `docs/README.md` đến `docs/architecture/*.md`, `docs/aws-foundation-assessment.md`, `docs/weekly-reports/week-01.md`, `docs/worklogs/week-01.md`, `docs/evidence-checklist.md`, `docs/ai-usage.md` và 8 ảnh trong `evidence/week-01/github-public/` đều trỏ đúng tệp tồn tại.

## 4. Trạng thái ảnh minh chứng (`evidence/week-01/github-public/`)

- **Đủ 8/8 ảnh**: `learner-lab.png`, `lab-role.png`, `vpc-subnets.png`, `s3-bucket.png`, `block-public-access.png`, `encryption.png`, `versioning.png`, `resource-tags.png`.
- **Kiểm tra nội dung & bảo mật**: Tất cả ảnh rõ nét, đúng tên bucket `weathercloud-analytics-hcm-20261210` tại `us-east-1`, **không chứa** Access Key, Secret Key, Session Token hay API Key. Email cá nhân trên 7 ảnh AWS Console trong `evidence/week-01/github-public/` đã được che sạch, giữ nguyên `Account ID` phục vụ minh chứng và giữ nguyên ảnh gốc trong `evidence/week-01/`.

## 5. Trạng thái README, Báo cáo Tuần 1 và Git

- **Trạng thái `README.md`**: Hoàn thiện đầy đủ 20 mục theo cấu trúc chuẩn, không tuyên bố các dịch vụ Tuần 2–4 đã triển khai trên AWS.
- **Trạng thái Báo cáo Tuần 1**: Đầy đủ, thống nhất số liệu và liên kết giữa `week-01.md`, `worklogs/week-01.md`, `aws-foundation-assessment.md` và `evidence-checklist.md`.
- **Trạng thái Git**: Nhánh `develop` giữ nguyên toàn bộ commit cũ (`62874f3` → `f7243ba`), bổ sung 3 commit tài liệu sạch, không tạo commit rỗng, không push tự động và không merge `main`.

## 6. Vấn đề cần người dùng xử lý

1. Kiểm tra lại các commit mới trên nhánh `develop` (`git log origin/develop..develop --oneline` và `git diff origin/develop`).
2. Tự thực hiện `git push origin develop` khi sẵn sàng đồng bộ lên GitHub.
