# \# Nhật ký công việc Tuần 1 (04/12/2026 – 11/12/2026)

# 

# \* \*\*Sinh viên thực hiện:\*\* Châu Hữu Nghị (MSSV: 24110036)

# \* \*\*Vai trò:\*\* Thiết kế kiến trúc, cấu hình môi trường phát triển, quản lý mã nguồn và triển khai hạ tầng nền tảng AWS.

# 

# \## Bảng phân bổ thời gian thực hiện

# 

# | Ngày | Khung giờ | Thời lượng | Nội dung công việc thực hiện | Kết quả đạt được |

# |---|---|---|---|---|

# | 08/12/2026 | 19:30 – 21:30 | 2.0 giờ | Phân tích yêu cầu đề tài cuối kỳ, đối chiếu các yêu cầu nâng cao (Multi-source, DQ, Monitoring, Step Functions, Cost) và quy định AWS Learner Lab. | Chốt phạm vi đề tài \*\*WeatherCloud Analytics\*\* và kế hoạch 4 tuần. |

# | 09/12/2026 | 22:10 – 00:30 | 2 giờ 20 phút | Cài đặt AWS CLI v2, tạo môi trường ảo Python 3.11, khởi tạo cấu trúc thư mục dự án, cấu hình `.gitignore`, tạo repo GitHub công khai và đăng ký API Key (OpenWeather, Visual Crossing). | Hoàn thiện bộ khung dự án trên GitHub; bảo mật `.env` và cấu hình API. |

# | 10/12/2026 | 09:30 – 11:00 | 1.5 giờ | Rà soát tài liệu kiến trúc (`architecture.md`, `data-schema.md`, `aws-resources.md`), thiết lập quy trình quản lý nhánh `develop` theo từng mốc tuần. | Công bố tài liệu kiến trúc và Data Schema lên nhánh `develop`. |

# | 10/12/2026 | 14:15 – 16:45 | 2.5 giờ | Khởi động AWS Learner Lab, cấu hình AWS CLI profile `learnerlab`, xác minh `LabRole` và Default VPC (`us-east-1`), tạo S3 Bucket `weathercloud-analytics-hcm-20261210`, cấu hình bảo mật/tags, chụp 8 ảnh minh chứng và hoàn thiện báo cáo Tuần 1. | Hạ tầng nền tảng S3 hoạt động an toàn; đầy đủ 8 minh chứng và báo cáo tuần. |

# 

# \## Tổng kết Tuần 1

# \* \*\*Số giờ yêu cầu tối thiểu:\*\* 8 giờ.

# \* \*\*Số giờ sinh viên trực tiếp thực hiện:\*\* \*\*8 giờ 20 phút\*\*.

# \* \*\*Khó khăn \& Hướng xử lý:\*\* AWS CLI ban đầu chưa nhận diện profile riêng cho Learner Lab và PowerShell tự lược bỏ dấu ngoặc kép khi truyền chuỗi JSON cấu hình SSE-S3. Đã xử lý bằng cách cấu hình riêng profile `learnerlab` trong `\~/.aws/` và escape chuỗi JSON chuẩn xác.

