# Phụ lục Week 1 – Nhật ký công việc, khai báo AI, phân công

## Phụ lục A – Nhật ký công việc hằng tuần

**Tuần: 1 (từ 04/12 đến 11/12/2026)** · **Sinh viên: Phan Minh Nguyệt Anh – 24110004**

| Ngày | Công việc đã thực hiện | Số giờ | Dịch vụ / tài nguyên AWS | Minh chứng (đường dẫn / tệp) | Vấn đề và cách giải quyết |
|---|---|---|---|---|---|
| 07/12 | Đọc Student_Project_Guide_and_Rubric, mục 3 Weekly Plan, quy định Learner Lab (làm chung cả nhóm) | 0,5 | – |  |  |
| 07/12 | Tìm hiểu API Gateway (REST, WebSocket), Lambda, DynamoDB, SNS, S3 (làm chung cả nhóm) | 1 | API Gateway, Lambda, DynamoDB, SNS, S3 | docs/AWS_Services_List.md |  |
| 08/12 | Thiết kế kiến trúc v1, vẽ sơ đồ draw.io, xuất PNG | 2 | Toàn bộ dịch vụ | architecture/PatientQueue_Architecture.drawio, .png |  |
| 09/12 | Start Lab, kiểm tra Account ID, Region, IAM LabRole, VPC trên Console/CloudShell | 0,5 | STS, IAM LabRole, VPC | evidence/Week1/AWS_Account_Region/01_account_region.png (18:18), 02_cloudshell_identity.png |  |
| 09/12 | Chạy aws/week1_setup.sh: tạo S3 bucket, bật Block Public Access + SSE-S3, gắn tag | 0,5 | S3, Tag | evidence/Week1/week1_output_20261209_1123.txt; commit 35c50bb (đẩy lên Git ngày 10/12) | Chưa biết cách lấy file output trong CloudShell → dùng Actions > Download file |
| 09/12 | Viết Week1_Report.md, AI_Usage_Declaration.md, điền worklog (làm chung cả nhóm) | 1 | – | docs/Week1_Report.md |  |
| 10/12 | Khởi tạo Git repository, cấu trúc thư mục, README, .gitignore | 0,5 | – | commit 94389b9 và các commit sau; repo GitHub |  |
| 10/12 | Làm PhuLuc_Worklog_AI_Week1.md, kiểm tra bảng, ảnh sơ đồ (làm chung cả nhóm) | 2 | – | docs/PhuLuc_Worklog_AI_Week1.md |  |
| 10/12 | Đọc lại, rà soát nội dung và trình bày các file .md trước khi nộp (làm chung cả nhóm) | 0,5 | – | |  |
| **Tổng** |  | **8,5** |  |  |  |

*Dòng ghi "làm chung cả nhóm" là việc hai người cùng làm.*

## Phụ lục A – Nhật ký công việc hằng tuần

**Tuần: 1 (từ 04/12 đến 11/12/2026)** · **Sinh viên: Nguyễn Bảo Ngân – 24110034**

| Ngày | Công việc đã thực hiện | Số giờ | Dịch vụ / tài nguyên AWS | Minh chứng (đường dẫn / tệp) | Vấn đề và cách giải quyết |
|---|---|---|---|---|---|
| 07/12 | Đọc Student_Project_Guide_and_Rubric, mục 3 Weekly Plan, quy định Learner Lab (làm chung cả nhóm) | 0,5 | – |  |  |
| 07/12 | Tìm hiểu API Gateway (REST, WebSocket), Lambda, DynamoDB, SNS, S3 (làm chung cả nhóm) | 1 | API Gateway, Lambda, DynamoDB, SNS, S3 | docs/AWS_Services_List.md |  |
| 08/12 | Viết mô tả kiến trúc, thiết kế sơ bộ bảng DynamoDB và API | 1 | DynamoDB, API Gateway | docs/Architecture_Description.md |  |
| 09/12 | Lập Tagging Plan (Project, Owner) | 0,5 | Tag | docs/Tagging_Plan.md |  |
| 09/12 | Đăng nhập Learner Lab, kiểm tra LabRole (trust policy) và default VPC; chụp minh chứng IAM, VPC, S3 (Block Public Access, encryption), tag trên tài khoản chung | 1 | IAM LabRole, VPC, S3, Tag | evidence/Week1/IAM, VPC, S3, Tags | Lần đầu chụp trên tài khoản Lab riêng nên không thấy bucket → thống nhất dùng tài khoản của Nguyệt Anh làm tài khoản chung |
| 09/12 | Đọc lại toàn bộ tài liệu, chỉnh sửa, ôn câu hỏi vấn đáp | 0,5 | – |  |  |
| 09/12 | Viết Week1_Report.md, AI_Usage_Declaration.md, điền worklog (làm chung cả nhóm) | 1 | – | docs/Week1_Report.md |  |
| 09/12 | Lọc tài nguyên theo tag Project=PatientQueueSystem | 0,5 | Resource Explorer, Resource Groups Tagging API | evidence/Week1/Tags/08_tag_filter_cli.png, 08a_resource_explorer_access_denied.png | Tag Editor (Resource Explorer) báo lỗi không có quyền resource-explorer-2:Search trong Learner Lab → dùng lệnh aws resourcegroupstaggingapi get-resources trong CloudShell |
| 10/12 | Làm PhuLuc_Worklog_AI_Week1.md, kiểm tra bảng, ảnh sơ đồ (làm chung cả nhóm) | 2 | – | docs/PhuLuc_Worklog_AI_Week1.md |  |
| 10/12 | Đọc lại, rà soát nội dung và trình bày các file .md trước khi nộp (làm chung cả nhóm) | 0,5 | – |  |  |
| **Tổng** |  | **8,5** |  |  |  |

## Phụ lục B – Bản khai sử dụng AI

| Phần công việc | Công cụ AI | Bạn đã yêu cầu / sử dụng AI để làm gì? | Bạn đã kiểm tra và điều chỉnh kết quả như thế nào? |
|---|---|---|---|
| Sơ đồ kiến trúc v1 (architecture/) | Claude Code | Gợi ý bố cục, sinh file draw.io ban đầu | Chỉnh sửa lại draw.io những phần chưa hoàn chỉnh về logic, sửa theo đúng với yêu cầu đề tài, kiểm tra luồng ① → ⑦, sửa biểu tượng DynamoDB và đường nối, xuất lại PNG |
| Tài liệu trong docs/ | Claude Code | Viết bản nháp | Chỉnh sửa và viết lại hoàn chỉnh |
| Script aws/week1_setup.sh | Claude Code | Gợi ý các lệnh AWS CLI | Đọc từng lệnh, chạy trong CloudShell, đối chiếu kết quả trên Console |

*Sinh viên tự thực hiện: đăng nhập Learner Lab, chạy script, tạo và kiểm tra tài nguyên, chụp ảnh minh chứng, xử lý lỗi (chụp nhầm tài khoản, Resource Explorer bị chặn quyền), tạo repo GitHub, điền số giờ nhật ký công việc.*

### Phân công đóng góp của nhóm

| Sinh viên | Trách nhiệm chính | Tổng số giờ (4 tuần) | Chữ ký |
|---|---|---|---|
| Phan Minh Nguyệt Anh<br>24110004 | Thiết kế kiến trúc, vẽ sơ đồ; thiết lập Git/GitHub; triển khai AWS (kiểm tra môi trường, tạo S3, gắn tag); viết README.md, docs/Project_Overview.md, aws/deployment_notes.md, aws/resource_inventory.md; viết chung với Ngân: docs/Week1_Report.md, docs/AI_Usage_Declaration.md, docs/PhuLuc_Worklog_AI_Week1.md | Week 1: 8,5 |  |
| Nguyễn Bảo Ngân<br>24110034 | Mô tả kiến trúc, thiết kế bảng DynamoDB và API; Tagging Plan; kiểm tra và chụp minh chứng AWS; viết docs/AWS_Services_List.md, docs/Architecture_Description.md, docs/Tagging_Plan.md; viết chung với Nguyệt Anh: docs/Week1_Report.md, docs/AI_Usage_Declaration.md, docs/PhuLuc_Worklog_AI_Week1.md | Week 1: 8,5 |  |

Chúng tôi cam kết rằng dự án này là sản phẩm do chính chúng tôi thực hiện trong tài khoản AWS Learner Lab của nhóm và mọi hỗ trợ từ AI cũng như các nguồn bên ngoài đều đã được khai báo ở trên.
