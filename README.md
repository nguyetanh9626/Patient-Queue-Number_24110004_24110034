# Real-Time Patient Queue Number System for Medical Consultations

Đồ án môn **Cloud Computing** (đợt 2 – HK1 2026-2027) – GVHD: **Huỳnh Xuân Phụng**.

| Thông tin | Nội dung |
|---|---|
| Sinh viên 1 | Phan Minh Nguyệt Anh – 24110004 |
| Sinh viên 2 | Nguyễn Bảo Ngân – 24110034 |
| Môi trường | AWS Academy Learner Lab, Region `us-east-1` |
| Thời gian | 4 tuần – hiện tại: **Week 1** |

## Đề tài làm gì?

Hệ thống lấy số thứ tự và gọi bệnh nhân cho phòng khám:

- Bệnh nhân lấy số tại kiosk hoặc trên điện thoại, xem mình đang ở vị trí bao nhiêu và phải chờ khoảng bao lâu.
- Nhân viên y tế bấm “Gọi số tiếp theo” trên trang quản lý quầy.
- Màn hình ở phòng chờ tự cập nhật số đang gọi ngay lập tức (WebSocket), không cần tải lại trang.
- Bệnh nhân nhận thông báo SNS khi chỉ còn vài lượt nữa là đến mình.

## Dịch vụ AWS sử dụng

API Gateway (REST + WebSocket), AWS Lambda, Amazon DynamoDB, Amazon SNS, Amazon S3. IAM dùng role có sẵn **LabRole**. Lý do chọn từng dịch vụ: xem [docs/AWS_Services_List.md](docs/AWS_Services_List.md).

![Sơ đồ kiến trúc v1](architecture/PatientQueue_Architecture.png)

## Cấu trúc thư mục

```
├── README.md
├── docs/                 Tài liệu: tổng quan, dịch vụ, kiến trúc, tagging, báo cáo tuần, khai báo AI
├── architecture/         Sơ đồ kiến trúc (.drawio + .png)
├── aws/                  Danh sách tài nguyên, ghi chú triển khai, script CLI
├── worklog/              Worklog từng tuần (.xlsx)
└── evidence/Week1/       Ảnh chụp / output CLI làm minh chứng
```

## Tiến độ

| Tuần | Nội dung | Trạng thái |
|---|---|---|
| Week 1 | Tìm hiểu dịch vụ, thiết kế kiến trúc, Git, tagging plan, tạo tài nguyên đầu tiên | Đang làm – xem [docs/Week1_Report.md](docs/Week1_Report.md) |
| Week 2 | Xây dựng chức năng chính (API, Lambda, DynamoDB, WebSocket, SNS) | Chưa bắt đầu |
| Week 3 | Tích hợp, bảo mật, CloudWatch, IaC | Chưa bắt đầu |
| Week 4 | Kiểm thử, chi phí, dọn dẹp, báo cáo, demo | Chưa bắt đầu |

## Triển khai và dọn dẹp

Week 1 chỉ tạo tài nguyên nền tảng (S3 bucket, kiểm tra VPC và LabRole). Cách chạy script và cách xóa tài nguyên: xem [aws/deployment_notes.md](aws/deployment_notes.md). Hướng dẫn triển khai đầy đủ sẽ bổ sung từ Week 2.

## Lưu ý bảo mật

Không commit AWS Access Key, Secret Key, Session Token, file `labsuser.pem`/`.ppk` hay mật khẩu vào repository. File `.gitignore` đã chặn các file này.
