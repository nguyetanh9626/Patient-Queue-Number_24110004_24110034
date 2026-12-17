# Báo cáo Week 1 – Tìm hiểu dịch vụ, thiết kế kiến trúc, tạo nền tảng

| | |
|---|---|
| Đề tài | Real-Time Patient Queue Number System for Medical Consultations |
| Nhóm | Phan Minh Nguyệt Anh – 24110004; Nguyễn Bảo Ngân – 24110034 |
| Thời gian Week 1 | từ 04/12/2026 đến 11/12/2026 |
| GVHD | Huỳnh Xuân Phụng |

## 1. Mục tiêu tuần 1

Theo mục 3 (Weekly Plan) của tài liệu hướng dẫn, cuối Week 1 cần nộp:
1. Sơ đồ kiến trúc v1 và danh sách dịch vụ AWS kèm lý do.
2. Git repository và kế hoạch gắn tag (`Project`, `Owner`).
3. Tài nguyên đầu tiên trên AWS (ví dụ VPC, S3, sử dụng IAM LabRole).
4. Worklog Week 1.

## 2. Dịch vụ AWS đã tìm hiểu

| Dịch vụ | Dùng để làm gì |
|---|---|
| API Gateway REST API | Lấy số, xem trạng thái, gọi số |
| API Gateway WebSocket API | Đẩy số đang gọi tới màn hình theo thời gian thực |
| AWS Lambda | Logic xử lý: `TakeNumber`, `GetQueueStatus`, `CallNext`, `WsConnection` |
| Amazon DynamoDB | Bảng `Queues`, `Tickets`, `Connections` |
| Amazon SNS | Thông báo bệnh nhân còn ≤ 3 lượt |
| Amazon S3 | Lưu web tĩnh |
| IAM LabRole, VPC | Kiểm tra môi trường Learner Lab |

Chi tiết và lý do chọn: [AWS_Services_List.md](AWS_Services_List.md).

## 3. Kiến trúc hệ thống

Sơ đồ v1: [architecture/PatientQueue_Architecture.drawio](../architecture/PatientQueue_Architecture.drawio), bản ảnh [PatientQueue_Architecture.png](../architecture/PatientQueue_Architecture.png).

![Kiến trúc v1](../architecture/PatientQueue_Architecture.png)
 Mô tả luồng ① → ⑦: [Architecture_Description.md](Architecture_Description.md).

Tóm tắt: người dùng tải web từ S3 → gọi REST API để lấy số/gọi số → Lambda đọc ghi DynamoDB → khi gọi số, Lambda đẩy số mới qua WebSocket tới màn hình và publish SNS cho bệnh nhân sắp đến lượt. Toàn bộ là serverless, không có máy phải tắt sau mỗi buổi lab.

## 4. Tài nguyên AWS đã tạo

Thực hiện ngày **09/12/2026, 18:23 (giờ VN)** trên tài khoản Learner Lab `040942503357`, Region `us-east-1`, bằng script `aws/week1_setup.sh` chạy trong CloudShell. Người chạy: Phan Minh Nguyệt Anh.

| Tài nguyên | Kết quả | Minh chứng |
|---|---|---|
| Account ID, Region | `040942503357`, `us-east-1`, đăng nhập bằng role `voclabs` | `evidence/Week1/AWS_Account_Region/01_account_region.png`, `02_cloudshell_identity.png` |
| IAM LabRole | Có sẵn: `arn:aws:iam::040942503357:role/LabRole`, kèm instance profile `LabInstanceProfile`. Không tạo role mới | output mục 2 |
| VPC | Chỉ có default VPC `vpc-0086653603a1bb696` (`172.31.0.0/16`, 6 subnet ở 6 AZ). Không tạo VPC mới – lý do ở `aws/deployment_notes.md` mục 3 | output mục 3 |
| S3 bucket `pqs-web-040942503357-us-east-1` | **Đã tạo**. Block Public Access bật đủ 4 mục, mã hóa mặc định SSE-S3 (AES256), tag `Project`/`Owner` | output mục 4–6 |

Output đầy đủ: [evidence/Week1/week1_output_20261209_1123.txt](../evidence/Week1/week1_output_20261209_1123.txt). Tên file mang giờ UTC (11:23) vì CloudShell dùng múi giờ UTC; giờ Việt Nam là 18:23.

Giá trị thật đã ghi vào [aws/resource_inventory.md](../aws/resource_inventory.md).

## 5. Tagging Plan

Hai tag bắt buộc `Project = PatientQueueSystem` và `Owner = <tên SV>`; giá trị viết không dấu. Danh sách tài nguyên dự kiến gắn tag từ Week 1 đến Week 3: [Tagging_Plan.md](Tagging_Plan.md).

## 6. Kết quả đạt được

- Hiểu yêu cầu đề tài và giới hạn Learner Lab.
- Có kiến trúc v1 serverless với đủ 5 dịch vụ bắt buộc.
- Có thiết kế sơ bộ các bảng DynamoDB và các API.
- Có Git repository, tagging plan, script tạo tài nguyên Week 1, nhật ký công việc (Phụ lục A).

## 7. Trạng thái GitHub và các tuần tiếp theo

- Đã tạo repository GitHub `nguyetanh9626/Patient-Queue-Number_24110004_24110034` và push đầy đủ lịch sử commit của cả hai thành viên lên nhánh `main`.
- Các mục Week 1 đã hoàn thành; phần triển khai dịch vụ ứng dụng (DynamoDB, Lambda, API Gateway, SNS, giao diện S3) thực hiện từ Week 2.

## 8. Bảng đối chiếu Rubric Week 1

| STT | Yêu cầu Week 1 | Trạng thái | File / minh chứng |
|---|---|---|---|
| 1 | Architecture Diagram v1 | Hoàn thành | `architecture/PatientQueue_Architecture.drawio`, `architecture/PatientQueue_Architecture.png` |
| 2 | AWS Services List with Reasons | Hoàn thành | `docs/AWS_Services_List.md` |
| 3 | Git Repository Created | Hoàn thành | Repo GitHub `nguyetanh9626/Patient-Queue-Number_24110004_24110034`, commit đầu tiên `94389b9` |
| 4 | Tagging Plan | Hoàn thành | `docs/Tagging_Plan.md` |
| 5 | First Resources Created | Hoàn thành | Bucket `pqs-web-040942503357-us-east-1`; `evidence/Week1/week1_output_20261209_1123.txt`, `evidence/Week1/AWS_Account_Region/` |
| 6 | VPC | Hoàn thành (kiểm tra, không tạo mới) | Output mục 3: default VPC `vpc-0086653603a1bb696`; ảnh Console `evidence/Week1/VPC/04_vpc_cidr_default.png` |
| 7 | S3 | Hoàn thành | Output mục 4–6; ảnh Console `evidence/Week1/S3/05_s3_bucket.png`, `06a_s3_block_public.png`, `06b_s3_encryption.png`, `evidence/Week1/Tags/07_s3_tags.png`, `08_tag_filter_cli.png` (lọc tài nguyên theo tag bằng CLI) |
| 8 | IAM LabRole Usage | Hoàn thành (đã kiểm tra) | Output mục 2: ARN LabRole + LabInstanceProfile; dùng thực tế làm execution role cho Lambda ở Week 2; ảnh Console `evidence/Week1/IAM/03_iam_labrole.png`, `03b_labrole_trust.png` |
| 9 | Worklog Week 1 | Hoàn thành | `docs/PhuLuc_Worklog_AI_Week1.md`: Phụ lục A, mỗi sinh viên một bảng, mỗi người 8,5 giờ |

## 9. Vấn đề gặp phải

| Vấn đề | Cách xử lý |
|---|---|
| Không có lỗi khi chạy script ngày 09/12/2026 | – |
| Tag Editor nay nằm trong AWS Resource Explorer; tìm theo tag báo lỗi `not authorized to perform: resource-explorer-2:Search` (ảnh `evidence/Week1/Tags/08a_resource_explorer_access_denied.png`) | Learner Lab không cấp quyền Resource Explorer. Dùng lệnh CLI `aws resourcegroupstaggingapi get-resources` trong CloudShell để lọc tài nguyên theo tag thay thế |
| Ngân chụp ảnh lần đầu trên tài khoản Lab riêng (262570104434), không thấy bucket của dự án | Mỗi sinh viên có tài khoản Learner Lab riêng. Nhóm thống nhất dùng tài khoản `040942503357` của Nguyệt Anh làm tài khoản chung và chụp lại |
| Bucket mới có thêm `BlockedEncryptionTypes: SSE-C` dù script không cấu hình | Đây là mặc định mới của AWS cho bucket mới: chặn kiểu mã hóa SSE-C (khóa do client tự cung cấp). Không ảnh hưởng vì dự án dùng SSE-S3 |
