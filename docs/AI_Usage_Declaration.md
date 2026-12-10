# Khai báo sử dụng AI – Week 1

Công cụ: **Claude Code** (Anthropic), dùng trong VS Code.

| Phần công việc | Dùng AI để làm gì | Sinh viên kiểm tra thế nào |
|---|---|---|
| Sơ đồ kiến trúc (`architecture/`) | Gợi ý bố cục, sinh file draw.io ban đầu | Chỉnh sửa lại draw.io những phần chưa hoàn chỉnh về logic, sửa theo đúng với yêu cầu đề tài, kiểm tra luồng ① → ⑦, sửa biểu tượng DynamoDB và đường nối, xuất lại PNG|
| Tài liệu trong `docs/` | Viết bản nháp | Chỉnh sửa và viết lại hoàn chỉnh|
| Script `aws/week1_setup.sh` | Gợi ý các lệnh AWS CLI | Đọc từng lệnh, chạy trong CloudShell, đối chiếu kết quả trên Console |

Sinh viên tự thực hiện: đăng nhập Learner Lab, chạy script, tạo và kiểm tra tài nguyên, chụp ảnh minh chứng, xử lý lỗi (chụp nhầm tài khoản, Resource Explorer bị chặn quyền), tạo repo GitHub, điền số giờ nhật ký công việc.

## Kiến thức cần nắm khi vấn đáp

- Vì sao chọn serverless thay vì EC2 + RDS; REST API khác WebSocket API thế nào.
- Đi theo luồng ① → ⑦ trên sơ đồ; `connectionId` lưu ở đâu, `postToConnection` để làm gì.
- Khóa của bảng `Tickets`; vì sao `ADD lastIssued :1` không cấp trùng số.
- Công thức ước tính thời gian chờ.
- SNS topic/subscription/publish; vì sao SMS có thể bị giới hạn trong Learner Lab.
- S3: Block Public Access, SSE-S3, vì sao tên bucket có Account ID.
- LabRole là gì, vì sao Lambda dùng được (trust policy có `lambda.amazonaws.com`).
- Vì sao không tạo VPC riêng, NAT Gateway tốn tiền thế nào.
- Tag `Project`/`Owner` dùng để làm gì; lọc tài nguyên theo tag bằng `resourcegroupstaggingapi`.

## Cam kết

Nhóm hiểu và giải thích được mọi phần có AI hỗ trợ. Tài nguyên và minh chứng AWS do sinh viên tự tạo trong tài khoản Learner Lab.

| Sinh viên | MSSV | Xác nhận |
|---|---|---|
| Phan Minh Nguyệt Anh | 24110004 | ☑|
| Nguyễn Bảo Ngân | 24110034 | ☑ |
