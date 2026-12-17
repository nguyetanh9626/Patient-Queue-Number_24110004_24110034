# Ghi chú triển khai – Week 1

## 1. Môi trường

| Mục | Giá trị |
|---|---|
| Tài khoản | AWS Academy Learner Lab |
| Region | `us-east-1` (N. Virginia) |
| IAM | Dùng `LabRole` có sẵn, không tạo IAM user/role |
| Công cụ | AWS Console, AWS CloudShell (có sẵn AWS CLI, tự dùng quyền của phiên Lab) |

Dùng **CloudShell** thay vì cài AWS CLI trên máy cá nhân vì không phải copy Access Key / Secret Key / Session Token ra ngoài – tránh lộ credential.

## 2. Các bước thực hiện Week 1

1. Vào AWS Academy → Learner Lab → **Start Lab**, chờ chấm tròn chuyển xanh → bấm **AWS** để mở Console.
2. Góc trên bên phải Console: kiểm tra Region là **N. Virginia (us-east-1)**.
3. Mở **CloudShell** (biểu tượng `>_` trên thanh công cụ).
4. Upload file `aws/week1_setup.sh` (Actions → Upload file).
5. Chạy:
   ```bash
   export OWNER="PhanMinhNguyetAnh"   # hoặc NguyenBaoNgan – người chạy script
   bash week1_setup.sh 2>&1 | tee week1_output_$(date +%Y%m%d_%H%M).txt
   ```
6. Tải file `week1_output_*.txt` về (Actions → Download file), lưu vào `evidence/Week1/`.
7. Chụp ảnh minh chứng theo danh sách ở mục 4.

Script làm gì: in thời gian, Account ID, Region → kiểm tra LabRole → liệt kê VPC → tạo bucket `pqs-web-<AccountId>-us-east-1` (nếu chưa có) → bật Block Public Access + mã hóa SSE-S3 → gắn tag `Project`, `Owner` → in lại trạng thái để kiểm tra.

## 3. Quyết định về VPC

Không tạo VPC mới ở Week 1. Lý do:
- Lambda, API Gateway, DynamoDB, SNS, S3 là dịch vụ được AWS quản lý, hoạt động không cần VPC riêng.
- Nếu đặt Lambda vào VPC thì để gọi DynamoDB/SNS phải có VPC Endpoint hoặc NAT Gateway; NAT Gateway tính tiền theo giờ, dễ làm hết ngân sách Lab.
- Week 1 chỉ kiểm tra **default VPC** để biết môi trường (VPC ID, CIDR, subnet theo AZ).

Nếu giảng viên yêu cầu phải có VPC riêng: chạy lại script với `CREATE_VPC=yes`. Script sẽ tạo `pqs-vpc` (10.20.0.0/16), không có subnet, không có NAT → không phát sinh chi phí.

## 4. Danh sách ảnh minh chứng cần chụp

Mỗi ảnh phải thấy được **Account ID** (menu tài khoản góc phải), **Region** và **thời gian** (đồng hồ Windows ở taskbar). Không cắt, không chỉnh sửa ảnh.

| File ảnh | Chụp ở đâu | Lưu vào |
|---|---|---|
| `01_account_region.png` | Console, mở menu tài khoản góc phải để thấy Account ID + Region | `evidence/Week1/AWS_Account_Region/` |
| `02_cloudshell_identity.png` | CloudShell sau phần “1. THOI GIAN - ACCOUNT ID - REGION” | `evidence/Week1/AWS_Account_Region/` |
| `03_iam_labrole.png` | IAM → Roles → LabRole (thấy ARN, LabInstanceProfile) | `evidence/Week1/IAM/` |
| `03b_labrole_trust.png` | IAM → Roles → LabRole → tab Trust relationships | `evidence/Week1/IAM/` |
| `04_vpc_cidr_default.png` | VPC → Your VPCs (thấy CIDR `172.31.0.0/16`, Default VPC = Yes) | `evidence/Week1/VPC/` |
| `05_s3_bucket.png` | S3 → Buckets (thấy bucket `pqs-web-...`, Region) | `evidence/Week1/S3/` |
| `06a_s3_block_public.png` | Bucket → Permissions → Block public access | `evidence/Week1/S3/` |
| `06b_s3_encryption.png` | Bucket → Properties → Default encryption (SSE-S3) | `evidence/Week1/S3/` |
| `07_s3_tags.png` | Bucket → Properties → Tags (thấy `Project`, `Owner`) | `evidence/Week1/Tags/` |
| `08_tag_filter_cli.png` | CloudShell: `aws resourcegroupstaggingapi get-resources` lọc theo `Project = PatientQueueSystem` | `evidence/Week1/Tags/` |
| `08a_resource_explorer_access_denied.png` | Resource Explorer (Tag Editor) báo lỗi không có quyền | `evidence/Week1/Tags/` |
| `week1_output_*.txt` | Output của script trong CloudShell | `evidence/Week1/` |

**Kiểm tra trước khi commit:** script không in Access Key/Secret Key, nhưng vẫn nên mở file output ra xem lại một lượt trước khi đưa vào Git.

## 5. Dọn dẹp sau mỗi buổi lab

| Tài nguyên Week 1 | Có tốn tiền khi để nguyên? | Hành động |
|---|---|---|
| S3 bucket rỗng / vài file HTML | Gần như 0 | Giữ lại để dùng ở Week 2 |
| Default VPC | Miễn phí | Không đụng tới |
| `pqs-vpc` (nếu tạo) | Miễn phí (không subnet, không NAT) | Giữ hoặc xóa |

Week 1 không tạo EC2, RDS, NAT Gateway nên không có gì phải tắt. Cuối buổi chỉ cần **End Lab**.

**Xóa hẳn khi kết thúc dự án (Week 4):**

```bash
BUCKET=pqs-web-<AccountId>-us-east-1
aws s3 rm s3://$BUCKET --recursive
aws s3api delete-bucket --bucket $BUCKET
# nếu đã tạo pqs-vpc:
aws ec2 delete-vpc --vpc-id <vpc-id>
```

## 6. Lỗi gặp phải và cách xử lý

| Ngày | Lỗi | Cách xử lý |
|---|---|---|
| 09/12/2026 | Không biết cách lấy file output của script ra khỏi CloudShell | Dùng *Actions → Download file* trong CloudShell, lưu vào `evidence/Week1/` |
| 09/12/2026 | Chụp minh chứng lần đầu trên tài khoản Lab riêng của Ngân (`262570104434`) nên không thấy bucket của dự án | Mỗi sinh viên có tài khoản Learner Lab riêng. Nhóm thống nhất dùng tài khoản `040942503357` của Nguyệt Anh làm tài khoản chung và chụp lại |
| 09/12/2026 | Tag Editor (nay nằm trong AWS Resource Explorer) báo lỗi `not authorized to perform: resource-explorer-2:Search` (ảnh `08a_resource_explorer_access_denied.png`) | Learner Lab không cấp quyền này. Dùng lệnh `aws resourcegroupstaggingapi get-resources` trong CloudShell để lọc theo tag (ảnh `08_tag_filter_cli.png`) |

Script `week1_setup.sh` chạy ngày 09/12/2026 không báo lỗi. Riêng phần mã hóa của bucket có thêm `BlockedEncryptionTypes: SSE-C` dù script không cấu hình mục này. Đây không phải lỗi mà là mặc định mới của AWS cho bucket mới, và không ảnh hưởng vì dự án dùng SSE-S3.

---

# Ghi chú triển khai – Week 2

## 7. Cách triển khai

Toàn bộ tài nguyên Week 2 nằm trong một stack CloudFormation `pqs-week2` ([backend/template.yaml](../backend/template.yaml)), dựng bằng [deployment-scripts/deploy.sh](deployment-scripts/deploy.sh) chạy trong CloudShell. Lý do dùng CloudFormation ngay từ Week 2 thay vì bấm Console: tạo REST API (6 route, CORS), WebSocket API, 6 Lambda và quyền gọi Lambda bằng tay rất dễ sót bước; template giúp dựng lại y hệt sau khi Learner Lab bị reset, và gắn tag đầy đủ.

`deploy.sh` làm theo thứ tự:
1. In thời gian, Account ID, Region, ARN LabRole.
2. Kiểm tra bucket Week 1 `pqs-web-<AccountId>-us-east-1` có tồn tại, in trạng thái Block Public Access.
3. `aws cloudformation package`: nén thư mục `backend/lambda/` thành zip, upload vào `s3://<bucket>/deploy/`.
4. `aws cloudformation deploy`: tạo/cập nhật stack (không cần `CAPABILITY_IAM` vì template không tạo IAM).
5. `aws apigateway create-deployment`: deploy lại stage `prod` của REST API (CloudFormation không tự làm khi định nghĩa API đổi).
6. Nạp dữ liệu mẫu `database/sample-data.json` nếu bảng `pqs-Queues` rỗng.
7. Tạo `frontend/config.js` (URL API), `aws s3 sync frontend/ s3://<bucket>/web/`. Từ 18/12 script bỏ qua thư mục `staff/` (trang nhân viên chưa có xác thực) và xóa bản `staff` cũ trên S3 nếu có. Bản sửa này **chưa chạy** trên AWS.
8. In URL kết quả và danh sách tài nguyên có tag `Project=PatientQueueSystem`.

| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| `NOTIFY_EMAIL` | rỗng | Email nhận thông báo SNS thử nghiệm. Rỗng = không tạo subscription |
| `ENABLE_CLOUDFRONT` | `false` (đổi từ `true` sau lỗi ngày 16/12) | `true` chỉ khi tài khoản cho phép tạo CloudFront OAC |
| `STACK_NAME` | `pqs-week2` | Tên stack |

## 8. Phương án đưa web lên S3 (quyết định Week 2)

Bucket Week 1 bật Block Public Access → **không dùng** S3 static website hosting (phải tắt Block Public Access và mở bucket công khai).

Chọn **CloudFront + Origin Access Control (OAC)**:
- Bucket **vẫn giữ** Block Public Access 4 mục và SSE-S3.
- Template thêm **bucket policy** cho phép đúng distribution của dự án (`AWS:SourceArn`) đọc `web/*`. Policy này không bị Block Public Access chặn vì không cấp quyền công khai. Đây là thay đổi duy nhất trên bucket Week 1; xóa stack sẽ xóa policy này.
- `OriginPath: /web` → CloudFront chỉ thấy thư mục `web/`; zip Lambda ở `deploy/` không lộ ra.
- Chi phí: CloudFront có free tier 1 TB/tháng, lượng truy cập demo gần như 0 USD. Cache tắt (`CachingDisabled`) để sửa web là thấy ngay.

Phương án dự phòng nếu không tạo được CloudFront: `ENABLE_CLOUDFRONT=false`, web vẫn lưu trên S3 (riêng tư) và nhóm mở giao diện từ máy cá nhân (`python -m http.server`) gọi API thật. Không tắt Block Public Access.

**Kết quả thực tế (16/12/2026):** Learner Lab chặn cả `cloudfront:CreateOriginAccessControl` và `cloudfront:CreateCloudFrontOriginAccessIdentity` → không dùng được CloudFront với bucket riêng tư. Nhóm đã cân nhắc 3 cách: (1) tạo bucket web công khai mới, (2) mở công khai `web/` trên bucket Week 1, (3) giữ riêng tư và chạy web trên máy. **Nhóm chọn (3)**: không thay đổi bảo mật bucket, không có dữ liệu nào công khai. Đánh đổi: không có link web công khai để demo; file web trên S3 là bản lưu trữ/triển khai, giao diện được mở bằng `python -m http.server` và gọi REST/WebSocket API thật trên AWS. `deploy.sh` và template đổi mặc định `ENABLE_CLOUDFRONT=false`; bucket policy OAC **không được tạo**.

## 9. Lưu ý giới hạn Learner Lab trong Week 2

| Giới hạn | Cách xử lý |
|---|---|
| Không tạo IAM role | Mọi Lambda dùng `arn:aws:iam::<AccountId>:role/LabRole` |
| Lambda ≤ 10 chạy đồng thời | Không đặt reserved concurrency; stage REST giới hạn 20 request/giây, burst 10; test đồng thời chạy 10 request song song |
| Region | `us-east-1` (script từ chối Region khác ngoài us-west-2) |
| Session Lab hết hạn | Khi Lab dừng, API vẫn còn nhưng phải Start Lab lại để dùng Console/CloudShell |

## 10. Lỗi gặp phải Week 2

| Ngày | Lỗi | Cách xử lý |
|---|---|---|
| 16/12/2026 | (Phan Minh Nguyệt Anh chạy) Lần deploy đầu thất bại: `WebOac` báo `not authorized to perform: cloudfront:CreateOriginAccessControl ... Status Code: 403, AccessDenied`; các resource khác bị hủy theo (`Resource creation cancelled`), stack rollback | Learner Lab không cấp quyền tạo OAC. Xóa stack (`delete-stack`), deploy lại với `ENABLE_CLOUDFRONT=false`; kiểm tra quyền tạo OAI để chọn phương án đưa web lên |
| 16/12/2026 | (Phan Minh Nguyệt Anh chạy) Thử tạo OAI: `AccessDenied ... not authorized to perform: cloudfront:CreateCloudFrontOriginAccessIdentity` (ảnh `evidence/Week2/S3/00_cloudfront_oai_access_denied.png`) | Learner Lab chặn cả OAC lẫn OAI → không thể dùng CloudFront với bucket riêng tư. Chọn phương án thay thế (mục 8) |
| 16/12/2026 | TC03 lần đầu: 20/20 request trả 400 vì `xargs -I{}` thay cả `{}` trong body JSON | Đổi thành `-I@`, upload lại script (sửa bằng `sed` dán vào CloudShell không được). Chạy lại 14:11 đạt |
| 16/12/2026 | Giao diện chạy trên máy báo "Failed to fetch" (lỗi CORS do GET gửi `Content-Type`, route GET không có `OPTIONS`) | Sửa `frontend/assets/api.js` chỉ gửi `Content-Type` khi có body. Không phải sửa backend |
| 18/12/2026 | Lambda Console đổi thành mục "Event Functions", lúc đầu không thấy function | Vào Event Functions để chụp ảnh và Test `pqs-CreateTicket` |

Chi tiết các lỗi khi kiểm thử: `tests/test-results.md` mục 3.

