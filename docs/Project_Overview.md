# Tổng quan đề tài

## 1. Vấn đề

Ở nhiều phòng khám, bệnh nhân lấy số giấy rồi phải ngồi nhìn bảng hoặc nghe loa gọi. Họ không biết còn bao nhiêu người phía trước, không dám đi đâu xa vì sợ lỡ lượt. Nhân viên thì phải gọi tay, dễ nhầm và khó thống kê.

## 2. Mục tiêu

Xây dựng hệ thống lấy số và gọi bệnh nhân chạy trên AWS, gồm:

1. **Lấy số:** bệnh nhân bấm lấy số ở kiosk hoặc trên điện thoại, nhận số thứ tự theo từng phòng khám/quầy.
2. **Gọi số:** nhân viên y tế bấm “Gọi số tiếp theo”, hệ thống chuyển phiếu sang trạng thái “đang gọi”.
3. **Hiển thị thời gian thực:** màn hình phòng chờ cập nhật ngay số đang gọi qua WebSocket.
4. **Ước tính thời gian chờ:** số người phía trước × thời gian khám trung bình của quầy.
5. **Thông báo:** gửi SNS (SMS hoặc email) khi bệnh nhân còn ≤ 3 lượt.

## 3. Phạm vi

| Trong phạm vi | Ngoài phạm vi |
|---|---|
| Nhiều hàng đợi (mỗi phòng khám một hàng đợi) | Đặt lịch hẹn trước theo giờ |
| Trạng thái phiếu: chờ, đang gọi, đã khám, bỏ qua | Hồ sơ bệnh án, thanh toán |
| Trang web đơn giản cho kiosk, nhân viên, màn hình | Ứng dụng di động riêng |
| Thông báo SNS sắp đến lượt | Đăng nhập bằng tài khoản bệnh viện thật |

## 4. Người dùng

| Người dùng | Làm gì |
|---|---|
| Bệnh nhân | Lấy số, xem vị trí và thời gian chờ, nhận thông báo |
| Nhân viên y tế | Gọi số tiếp theo, bỏ qua số vắng mặt |
| Màn hình phòng chờ | Hiển thị số đang gọi của từng phòng |

## 5. Ràng buộc

- Chạy trên **AWS Academy Learner Lab**: chỉ dùng `us-east-1`/`us-west-2`, không tạo IAM user/role, dùng **LabRole**.
- Lambda tối đa 10 lần chạy đồng thời → phù hợp quy mô demo một phòng khám.
- Ngân sách có hạn → chọn dịch vụ serverless, tính tiền theo lượt dùng, không có máy chạy liên tục.

## 6. Kế hoạch 4 tuần

| Tuần | Công việc chính |
|---|---|
| 1 | Tìm hiểu dịch vụ, vẽ kiến trúc v1, tạo Git repo, tagging plan, tạo S3 bucket, kiểm tra VPC/LabRole |
| 2 | Tạo bảng DynamoDB, viết Lambda, tạo REST API và WebSocket API, SNS topic, trang web cơ bản |
| 3 | Kết nối toàn bộ luồng, bảo mật (mã hóa, quyền), CloudWatch, script/IaC để dựng lại |
| 4 | Kiểm thử, báo cáo chi phí, dọn dẹp tài nguyên, viết báo cáo, quay demo |
