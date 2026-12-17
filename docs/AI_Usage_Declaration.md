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

---

# Khai báo sử dụng AI – Week 2

Công cụ: **Claude Code** (Anthropic), model Claude Opus 5.5, dùng trong VS Code.

| Phần công việc | AI hỗ trợ | Công việc do sinh viên thực hiện và kiểm tra |
| :--- | :--- | :--- |
| Xây dựng hệ thống (`backend/lambda/`) | Hỗ trợ viết bản nháp code 6 Lambda xử lý lấy số, gọi số và cập nhật phiếu khám; sửa lại khi nhóm báo lỗi. | Sinh viên kiểm tra cấu trúc code, triển khai các Lambda lên AWS Learner Lab và trực tiếp chạy thử API. Nhóm đối chiếu kết quả với các trường hợp kiểm thử TC02–TC10 trong `tests/test-results.md`. |
| Triển khai AWS (`backend/template.yaml`, `deploy.sh`) | Hỗ trợ viết template CloudFormation và script triển khai. | Sinh viên tự thực hiện triển khai trên CloudShell, theo dõi quá trình tạo tài nguyên và kiểm tra lại trên AWS Console. Khi gặp lỗi do Learner Lab không hỗ trợ CloudFront OAC, nhóm chủ động chọn phương án giữ bucket riêng tư và triển khai lại. |
| Thiết kế giao diện (`frontend/`) | Hỗ trợ viết HTML, CSS, JavaScript theo yêu cầu của nhóm; ngày 18/12 hỗ trợ viết lại giao diện thành ba khu vực và chạy kiểm thử giao diện tự động bằng Playwright với API thật. | Sinh viên lựa chọn bố cục phù hợp, phân chia thành ba khu vực dành cho người bệnh, nhân viên y tế và màn hình hiển thị. Nhóm trực tiếp kết nối với API thật, chạy thử chức năng, phát hiện lỗi CORS và lỗi hiển thị số thứ tự rồi kiểm tra lại sau khi sửa. |
| Kiểm tra chương trình (`tests/`) | Hỗ trợ viết test chạy trên máy, script `run-aws-tests.sh`, kịch bản kiểm thử; giải thích nguyên nhân lỗi. | Sinh viên trực tiếp chạy `run-aws-tests.sh` trên CloudShell, theo dõi kết quả và xử lý lỗi phát sinh. Trong quá trình chạy, nhóm phát hiện lỗi do `xargs -I{}` thay luôn cặp `{}` trong body JSON, điều chỉnh thành `-I@` và thực hiện kiểm tra lại. |
| Báo cáo và tài liệu | Hỗ trợ viết bản nháp README, báo cáo tuần, API Contract và các tài liệu liên quan. | Sinh viên tổng hợp kết quả thực hiện, lựa chọn ảnh minh chứng, kiểm tra thông tin trong README, API Contract và báo cáo để đảm bảo nội dung phù hợp với hệ thống thực tế. |

Sinh viên tự thực hiện: đăng nhập AWS Learner Lab, triển khai chương trình trên CloudShell, kiểm tra các dịch vụ AWS, xác nhận email SNS, chạy thử các chức năng chính, chụp ảnh minh chứng, xử lý lỗi (CloudFront bị chặn quyền, lỗi kết nối API, lỗi khi dán lệnh vào CloudShell), đọc lại các phần mã nguồn liên quan.

## Kiến thức cần nắm khi vấn đáp (Week 2)

- `ADD lastIssued :1` + `ReturnValues=UPDATED_NEW` vì sao không cấp trùng; vì sao không dùng GetItem rồi PutItem.
- `requestId` + `TransactWriteItems` chống tạo 2 phiếu khi retry; số trống (gap) là gì.
- `CallNext` dùng transaction với điều kiện `currentNumber = giá trị cũ` để 2 nhân viên bấm cùng lúc không gọi trùng.
- GSI `queueId-index` dùng để làm gì; `postToConnection`, lỗi `GoneException` (410).
- CloudFront OAC: vì sao không cần tắt Block Public Access; vì sao cuối cùng không dùng được trong Learner Lab.
- Lỗi CORS: vì sao request GET có `Content-Type` bị trình duyệt gửi preflight `OPTIONS`.
- Vì sao template không tạo IAM role (LabRole); vì sao giới hạn throttling stage.
- Công thức thời gian chờ và vì sao chỉ là ước tính (dữ liệu giả lập).

## Cam kết

Nhóm hiểu và giải thích được mọi phần có AI hỗ trợ. Tài nguyên và minh chứng AWS do sinh viên tự tạo trong tài khoản Learner Lab.

| Sinh viên | MSSV | Xác nhận |
|---|---|---|
| Phan Minh Nguyệt Anh | 24110004 | ☐ |
| Nguyễn Bảo Ngân | 24110034 | ☐ |
