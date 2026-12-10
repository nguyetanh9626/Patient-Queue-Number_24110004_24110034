# Danh sách tài nguyên AWS (Resource Inventory)

Cập nhật mỗi khi tạo hoặc xóa tài nguyên. Chỉ ghi giá trị **thật** lấy từ Console/CLI.

Account ID: `040942503357` (tài khoản Learner Lab của Phan Minh Nguyệt Anh – 24110004)  Region: `us-east-1`

## Tài nguyên đang có

| # | Loại | Tên / ID | Region | Tag Project | Tag Owner | Ngày tạo | Người tạo | Trạng thái | Minh chứng |
|---|---|---|---|---|---|---|---|---|---|
| 1 | S3 bucket | `pqs-web-040942503357-us-east-1` (ARN `arn:aws:s3:::pqs-web-040942503357-us-east-1`) | us-east-1 | PatientQueueSystem | PhanMinhNguyetAnh | 09/12/2026 18:23 | Phan Minh Nguyệt Anh | **Đang hoạt động** – Block Public Access bật cả 4 mục, mã hóa SSE-S3 (AES256), bucket rỗng | `evidence/Week1/week1_output_20261209_1123.txt`, `evidence/Week1/S3/` |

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
