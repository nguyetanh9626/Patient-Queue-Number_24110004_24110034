# Danh sách tài nguyên AWS (Resource Inventory)

Cập nhật mỗi khi tạo hoặc xóa tài nguyên. Chỉ ghi giá trị **thật** lấy từ Console/CLI.

Account ID: `040942503357` (tài khoản Learner Lab của Phan Minh Nguyệt Anh – 24110004)  Region: `us-east-1`

## Tài nguyên đang có

| # | Loại | Tên / ID | Region | Tag Project | Tag Owner | Ngày tạo | Người tạo | Trạng thái | Minh chứng |
|---|---|---|---|---|---|---|---|---|---|
| 1 | S3 bucket | `pqs-web-040942503357-us-east-1` (ARN `arn:aws:s3:::pqs-web-040942503357-us-east-1`) | us-east-1 | PatientQueueSystem | PhanMinhNguyetAnh | 09/12/2026 18:23 | Phan Minh Nguyệt Anh | **Đang hoạt động** – Block Public Access bật cả 4 mục, mã hóa SSE-S3 (AES256). Rỗng ở Week 1; từ 16/12 có thư mục `web/` và `deploy/` (dòng 9) | `evidence/Week1/week1_output_20261209_1123.txt`, `evidence/Week1/S3/` |
| 2 | CloudFormation stack | `pqs-week2` (`arn:aws:cloudformation:us-east-1:040942503357:stack/pqs-week2/4b4c3790-f91d-11f1-9be5-0e3535c62795`), `EnableCloudFront=false` | us-east-1 | PatientQueueSystem | (theo từng tài nguyên) | 16/12/2026 13:54 | Phan Minh Nguyệt Anh | **Đang hoạt động** | `evidence/Week2/deploy_output_nocf_*.txt` |
| 3 | DynamoDB table | `pqs-Queues`, `pqs-Tickets`, `pqs-Connections` (On-Demand) | us-east-1 | PatientQueueSystem | NguyenBaoNgan | 16/12/2026 13:54 | Phan Minh Nguyệt Anh | **Đang hoạt động** | như trên |
| 4 | Lambda function | `pqs-CreateTicket`, `pqs-GetQueue`, `pqs-GetTicket` | us-east-1 | PatientQueueSystem | PhanMinhNguyetAnh | 16/12/2026 13:54 | Phan Minh Nguyệt Anh | **Đang hoạt động** | như trên |
| 5 | Lambda function | `pqs-CallNext`, `pqs-WebSocketConnect`, `pqs-WebSocketDisconnect` | us-east-1 | PatientQueueSystem | NguyenBaoNgan | 16/12/2026 13:54 | Phan Minh Nguyệt Anh | **Đang hoạt động** | như trên |
| 6 | API Gateway REST API | `pqs-rest-api` id `414ygqbd1a`, stage `prod`: `https://414ygqbd1a.execute-api.us-east-1.amazonaws.com/prod` | us-east-1 | PatientQueueSystem | PhanMinhNguyetAnh | 16/12/2026 13:54 | Phan Minh Nguyệt Anh | **Đang hoạt động** | như trên |
| 7 | API Gateway WebSocket API | `pqs-ws-api` id `08zltz3wki`, stage `prod`: `wss://08zltz3wki.execute-api.us-east-1.amazonaws.com/prod` | us-east-1 | PatientQueueSystem | NguyenBaoNgan | 16/12/2026 13:54 | Phan Minh Nguyệt Anh | **Đang hoạt động** | như trên |
| 8 | SNS topic | `arn:aws:sns:us-east-1:040942503357:pqs-notify` | us-east-1 | PatientQueueSystem | NguyenBaoNgan | 16/12/2026 13:54 | Phan Minh Nguyệt Anh | **Đang hoạt động** – email subscription đã **Confirmed** (`evidence/Week2/SNS/02_subscription_confirmed.png`) | như trên |
| 9 | S3 objects | `s3://pqs-web-040942503357-us-east-1/web/` (8 file web bản 16/12: 5 trang html, `config.js`, `assets/api.js`, `assets/style.css`), `deploy/` (zip Lambda) | us-east-1 | (theo bucket) | PhanMinhNguyetAnh | 16/12/2026 13:54 | Phan Minh Nguyệt Anh | Đã upload | như trên |

Ghi chú Week 2: lần deploy đầu (có CloudFront) thất bại vì Learner Lab không cho `cloudfront:CreateOriginAccessControl`; stack đã xóa và tạo lại không có CloudFront (xem `aws/deployment_notes.md` mục 10). Giao diện tách 3 khu vực ngày 18/12 **chưa** được upload lên S3; bản trong `web/` vẫn là bản 16/12 (có `staff.html`).

## Tài nguyên có sẵn của Learner Lab (chỉ kiểm tra, không thuộc dự án)

| Loại | Tên / ID | Ghi chú | Minh chứng |
|---|---|---|---|
| IAM Role | `LabRole` | ARN `arn:aws:iam::040942503357:role/LabRole` (đã kiểm tra bằng `aws iam get-role`, 09/12/2026) – sẽ dùng làm execution role cho Lambda ở Week 2 | `evidence/Week1/week1_output_20261209_1123.txt`, `evidence/Week1/IAM/` |
| Instance profile | `LabInstanceProfile` | Gắn với LabRole (đã kiểm tra). Chỉ dùng nếu có EC2 – dự án không dùng EC2 | `evidence/Week1/week1_output_20261209_1123.txt` |
| VPC | Default VPC `vpc-0086653603a1bb696` | CIDR `172.31.0.0/16`, state `available`, 6 subnet mặc định ở us-east-1a → 1f (mỗi subnet /20). Dự án không tạo VPC riêng | `evidence/Week1/week1_output_20261209_1123.txt`, `evidence/Week1/VPC/` |

## Tài nguyên đã xóa

| Loại | Tên / ID | Ngày xóa | Người xóa | Minh chứng |
|---|---|---|---|---|
| | | | | |
