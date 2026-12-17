# Kế hoạch gắn Tag (Tagging Plan)

## 1. Tag bắt buộc

| Key | Value | Ví dụ |
|---|---|---|
| `Project` | `PatientQueueSystem` | `PatientQueueSystem` |
| `Owner` | Tên sinh viên phụ trách tài nguyên đó | `PhanMinhNguyetAnh` hoặc `NguyenBaoNgan` |

**Quy ước viết giá trị:**
- Key viết đúng hoa/thường như bảng trên (`Project`, `Owner`). Tag trên AWS **phân biệt hoa thường**, `project` và `Project` là hai tag khác nhau.
- `Owner` viết **không dấu**, không khoảng trắng (`PhanMinhNguyetAnh`, `NguyenBaoNgan`) để tránh lỗi ký tự và dễ lọc trong Cost Explorer.
- Giá trị `Project` giống hệt nhau trên mọi tài nguyên, không viết tắt.

## 2. Mục đích của từng tag

**`Project = PatientQueueSystem`**
- Biết tài nguyên nào thuộc đồ án, phân biệt với tài nguyên mặc định của Learner Lab (default VPC, LabRole…).
- Lọc chi phí theo dự án trong **Cost Explorer** (yêu cầu Week 4: báo cáo chi phí theo service và tag).
- Tìm nhanh tất cả tài nguyên cần xóa khi dọn dẹp, bằng **Resource Groups & Tag Editor** hoặc lệnh `aws resourcegroupstaggingapi get-resources`.

**`Owner = <tên sinh viên>`**
- Biết ai tạo và ai chịu trách nhiệm tài nguyên – khớp với worklog và phân công.
- Khi có lỗi hoặc chi phí bất thường thì biết hỏi ai.

## 3. Tag khuyến nghị (không bắt buộc)

| Key | Value | Mục đích |
|---|---|---|
| `Name` | ví dụ `pqs-web-bucket` | Tên dễ đọc trên Console (với VPC/EC2, cột Name lấy từ tag này) |
| `Week` | `W1`, `W2`… | Biết tài nguyên tạo ở tuần nào, khớp với worklog |

## 4. Tài nguyên dự kiến và Owner

Cột Owner điền tên sinh viên phụ trách khi tạo tài nguyên.

| Sinh viên | MSSV | Giá trị tag `Owner` |
|---|---|---|
| Phan Minh Nguyệt Anh | 24110004 | `PhanMinhNguyetAnh` |
| Nguyễn Bảo Ngân | 24110034 | `NguyenBaoNgan` |

| Tài nguyên | Tên dự kiến | Tuần | Hỗ trợ tag? | Owner |
|---|---|---|---|---|
| S3 bucket web tĩnh | `pqs-web-<AccountId>-us-east-1` | **W1** | Có |PhanMinhNguyetAnh |
| VPC | Default VPC (chỉ kiểm tra, không tạo mới) | W1 | Có, nhưng không gắn vì không phải tài nguyên của dự án | – |
| IAM LabRole | `LabRole` | W1 | Không gắn – role do Learner Lab quản lý, không được sửa | – |
| DynamoDB table | `pqs-Queues`, `pqs-Tickets`, `pqs-Connections` | W2 | Có | NguyenBaoNgan |
| Lambda function | `pqs-CreateTicket`, `pqs-GetQueue`, `pqs-GetTicket` (W2: đổi tên từ `pqs-TakeNumber`, `pqs-GetQueueStatus`) | W2 | Có | PhanMinhNguyetAnh |
| Lambda function | `pqs-CallNext`, `pqs-WebSocketConnect`, `pqs-WebSocketDisconnect` (W2: tách `pqs-WsConnection` thành 2) | W2 | Có | NguyenBaoNgan |
| API Gateway REST API | `pqs-rest-api` | W2 | Có (API và stage) | PhanMinhNguyetAnh |
| API Gateway WebSocket API | `pqs-ws-api` | W2 | Có (API và stage) | NguyenBaoNgan |
| SNS topic | `pqs-notify` | W2 | Có | NguyenBaoNgan |
| CloudFront distribution + OAC | Dự kiến ở W2 | – | **Không tạo được**: Learner Lab chặn tạo OAC/OAI (16/12/2026) | – |
| CloudWatch Log groups | `/aws/lambda/pqs-*` | W2–W3 | Có, nhưng log group do Lambda tự tạo nên **chưa có tag** | – |
| CloudWatch Alarm / Dashboard | `pqs-*` | W3 | Alarm có; Dashboard không hỗ trợ tag | |
| CloudFormation stack | `pqs-week2` (dùng từ W2) | W2 | Có – stack gắn `Project`, truyền xuống tài nguyên con; `Owner` gắn riêng từng tài nguyên trong template | PhanMinhNguyetAnh |

## 5. Cách gắn tag

**Console:** khi tạo tài nguyên, mục *Tags* → *Add tag* → nhập `Project` và `Owner`. Với tài nguyên đã có: vào tab *Properties/Tags* để sửa.

**CLI (ví dụ với S3):**

```bash
aws s3api put-bucket-tagging --bucket <ten-bucket> \
  --tagging '{"TagSet":[{"Key":"Project","Value":"PatientQueueSystem"},{"Key":"Owner","Value":"PhanMinhNguyetAnh"}]}'
```

Lưu ý: `put-bucket-tagging` **ghi đè toàn bộ** tag cũ của bucket, nên phải gửi đủ cả hai tag trong một lệnh.

**Kiểm tra:**

```bash
aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=PatientQueueSystem --region us-east-1
```

**Từ Week 2 (IaC):** tag được khai báo trong `backend/template.yaml` cho từng tài nguyên (`Project` và `Owner`), nên tạo lại stack thì tag cũng có lại.

## 6. Kích hoạt Cost Allocation Tags

Để Cost Explorer lọc được theo tag, tag phải được bật trong *Billing → Cost allocation tags*. Trong Learner Lab, quyền vào Billing có thể bị giới hạn – nhóm sẽ thử ở Week 4 và ghi lại kết quả.

## 7. Tình trạng gắn tag Week 1

| Tài nguyên | Đã gắn tag? | Minh chứng |
|---|---|---|
| S3 bucket `pqs-web-040942503357-us-east-1` | **Đã gắn** ngày 09/12/2026: `Project=PatientQueueSystem`, `Owner=PhanMinhNguyetAnh`. Đã kiểm tra lại bằng `get-bucket-tagging` và `resourcegroupstaggingapi get-resources` | `evidence/Week1/week1_output_20261209_1123.txt` (mục 5, 6), `evidence/Week1/Tags/07_s3_tags.png`, `08_tag_filter_cli.png` |

Kết quả `get-resources` với `Project=PatientQueueSystem` trả về đúng 1 tài nguyên là bucket trên, nghĩa là tag đã được AWS ghi nhận và có thể lọc theo tag.


**Ghi chú:** Tag Editor trên Console nay nằm trong AWS Resource Explorer, nhưng Learner Lab không cấp quyền `resource-explorer-2:Search` (ảnh `evidence/Week1/Tags/08a_resource_explorer_access_denied.png`). Vì vậy nhóm dùng lệnh `aws resourcegroupstaggingapi get-resources` để lọc theo tag.

## 8. Tình trạng gắn tag Week 2

Sau khi deploy stack `pqs-week2` ngày 16/12/2026, script `deploy.sh` chạy lệnh `aws resourcegroupstaggingapi get-resources` với `Project=PatientQueueSystem` và trả về 16 tài nguyên: 3 bảng DynamoDB, 6 Lambda, REST API và stage `prod`, WebSocket API và stage `prod`, SNS topic, bucket S3 Week 1, stack CloudFormation (file `evidence/Week2/deploy_output_nocf_20261216_0652.txt`, mục 7).

| Owner trong template | Tài nguyên |
|---|---|
| `PhanMinhNguyetAnh` | `pqs-CreateTicket`, `pqs-GetQueue`, `pqs-GetTicket`, `pqs-rest-api` |
| `NguyenBaoNgan` | 3 bảng DynamoDB, `pqs-CallNext`, `pqs-WebSocketConnect`, `pqs-WebSocketDisconnect`, `pqs-ws-api`, `pqs-notify` |

Chưa gắn tag: các log group `/aws/lambda/pqs-*` (Lambda tự tạo khi chạy lần đầu). Chưa chụp ảnh lọc tag riêng cho Week 2 trên Console [CHƯA CÓ MINH CHỨNG]; kết quả hiện chỉ có trong file output trên.

