"""Hàm dùng chung cho mọi Lambda của Patient Queue System.

Tất cả Lambda dùng chung một gói code (thư mục backend/lambda), mỗi function
chỉ khác handler (ví dụ create_ticket.handler). Cấu hình lấy từ biến môi trường,
không có access key hay mật khẩu nào trong code: Lambda chạy bằng LabRole.
"""
import json
import os
import re
import time
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Attr, Key

QUEUES_TABLE = os.environ.get("QUEUES_TABLE", "pqs-Queues")
# Week 3: CORS đọc từ biến môi trường (tham số AllowedOrigin của template), mặc định "*"
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")
TICKETS_TABLE = os.environ.get("TICKETS_TABLE", "pqs-Tickets")
CONNECTIONS_TABLE = os.environ.get("CONNECTIONS_TABLE", "pqs-Connections")

dynamodb = boto3.resource("dynamodb")
queues_table = dynamodb.Table(QUEUES_TABLE)
tickets_table = dynamodb.Table(TICKETS_TABLE)
connections_table = dynamodb.Table(CONNECTIONS_TABLE)

# queueId: chữ thường, số, dấu gạch ngang, ví dụ "noi-tong-quat"
QUEUE_ID_RE = re.compile(r"^[a-z0-9-]{2,40}$")
# ticketId = "<queueId>-<số thứ tự>", ví dụ "noi-tong-quat-12"
TICKET_ID_RE = re.compile(r"^([a-z0-9-]{2,40})-(\d{1,6})$")
# Số điện thoại di động Việt Nam chuẩn E.164 sau khi chuẩn hóa: +84 + đầu số 3/5/7/8/9 + 8 chữ số
VN_PHONE_E164_RE = re.compile(r"^\+84[35789]\d{8}$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

WAITING, CALLED, COMPLETED, SKIPPED = "WAITING", "CALLED", "COMPLETED", "SKIPPED"


def normalize_email(raw):
    """Kiểm tra và chuẩn hóa địa chỉ email (chữ thường, tối đa 120 ký tự)."""
    if not isinstance(raw, str):
        return None
    val = raw.strip().lower()
    if not val or len(val) > 120:
        return None
    return val if EMAIL_RE.match(val) else None


def mask_email(email):
    """Che phần đầu email để hiển thị/ghi log an toàn (ví dụ ng***@gmail.com)."""
    if not email or "@" not in email:
        return None
    local, domain = email.split("@", 1)
    prefix = local[:2] if len(local) >= 2 else local[:1]
    return f"{prefix}***@{domain}"


def normalize_vn_phone(raw):
    """Chuẩn hóa số điện thoại Việt Nam (0xxxxxxxxx, 84xxxxxxxxx, +84xxxxxxxxx) sang E.164 (+84...).

    Trả về chuỗi '+84...' nếu hợp lệ, ngược lại trả None.
    """
    if not isinstance(raw, str):
        return None
    cleaned = re.sub(r"[\s.\-()]+", "", raw.strip())
    if not cleaned:
        return None
    if cleaned.startswith("0"):
        cleaned = "+84" + cleaned[1:]
    elif cleaned.startswith("84"):
        cleaned = "+" + cleaned
    return cleaned if VN_PHONE_E164_RE.match(cleaned) else None


def mask_phone(phone):
    """Che phần giữa số điện thoại để hiển thị/ghi log an toàn (ví dụ +84912***678)."""
    if not phone or len(phone) < 7:
        return None
    return f"{phone[:6]}***{phone[-3:]}"


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _to_json(value):
    # DynamoDB trả số dạng Decimal -> đổi sang int/float để json.dumps được
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    raise TypeError(f"Không chuyển được {type(value)} sang JSON")


def response(status, body):
    """Trả về đúng định dạng Lambda proxy integration của API Gateway REST API."""
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json; charset=utf-8",
            # CORS: trang web nằm ở domain CloudFront, API ở domain execute-api
            "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
            # Authorization: Bearer token cho route nhân viên (API Gateway Lambda Authorizer)
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,PATCH,OPTIONS",
        },
        "body": json.dumps(body, ensure_ascii=False, default=_to_json),
    }


def error(status, message):
    return response(status, {"error": message})


def parse_body(event):
    """Đọc body JSON. Body rỗng -> {}. Body sai định dạng -> ValueError."""
    raw = event.get("body") or "{}"
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("body phải là JSON object")
    return data


def path_param(event, name):
    return (event.get("pathParameters") or {}).get(name)


def get_queue(queue_id):
    return queues_table.get_item(Key={"queueId": queue_id}).get("Item")


def display_number(queue, number):
    """Số hiển thị cho người bệnh, ví dụ NTQ-007."""
    return f"{queue.get('prefix', 'S')}-{int(number):03d}"


def ticket_id(queue_id, number):
    return f"{queue_id}-{int(number)}"


def waiting_tickets(queue_id, after_number, limit=None):
    """Các phiếu WAITING có số > after_number, sắp xếp tăng dần theo số.

    Query theo partition key queueId + điều kiện sort key ticketNumber > after_number.
    Đọc hết các trang (LastEvaluatedKey) vì FilterExpression lọc sau khi đọc.
    """
    items, kwargs = [], {
        "KeyConditionExpression": Key("queueId").eq(queue_id) & Key("ticketNumber").gt(int(after_number)),
        "FilterExpression": Attr("status").eq(WAITING),
    }
    while True:
        page = tickets_table.query(**kwargs)
        items.extend(page.get("Items", []))
        if (limit and len(items) >= limit) or "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    return items[:limit] if limit else items


def count_waiting_before(queue_id, current_number, ticket_number):
    """Số người đang chờ phía trước phiếu ticket_number."""
    kwargs = {
        "KeyConditionExpression": Key("queueId").eq(queue_id)
        & Key("ticketNumber").between(int(current_number) + 1, int(ticket_number) - 1),
        "FilterExpression": Attr("status").eq(WAITING),
        "Select": "COUNT",
    }
    if int(ticket_number) - 1 < int(current_number) + 1:
        return 0
    total = 0
    while True:
        page = tickets_table.query(**kwargs)
        total += page["Count"]
        if "LastEvaluatedKey" not in page:
            return total
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


_CURRENT_REQUEST_ID = ""


def set_request_id(context):
    """Lưu aws_request_id của lượt gọi Lambda hiện tại để gắn vào mọi dòng log JSON."""
    global _CURRENT_REQUEST_ID
    _CURRENT_REQUEST_ID = getattr(context, "aws_request_id", "") if context else ""


def log(level, event, **fields):
    """Ghi log dạng JSON 1 dòng để lọc bằng CloudWatch Logs Insights.

    Ví dụ truy vấn: fields @timestamp, requestId, event, queueId | filter level = "ERROR"
    Không ghi thông tin cá nhân (phiếu không có tên/SĐT/email).
    """
    entry = {"level": level, "event": event}
    if _CURRENT_REQUEST_ID:
        entry["requestId"] = _CURRENT_REQUEST_ID
    entry.update(fields)
    print(json.dumps(entry, ensure_ascii=False, default=str))


def metric(name, value=1, unit="Count", function=""):
    """Đẩy số liệu tùy chỉnh bằng CloudWatch Embedded Metric Format (EMF).

    Lambda chỉ in 1 dòng JSON có khóa "_aws"; CloudWatch Logs tự tách thành metric trong
    namespace PatientQueue. Không gọi thêm API nào (không tốn request, không cần quyền mới).
    """
    print(json.dumps({
        "_aws": {
            "Timestamp": int(time.time() * 1000),
            "CloudWatchMetrics": [{
                "Namespace": "PatientQueue",
                "Dimensions": [["Function"]],
                "Metrics": [{"Name": name, "Unit": unit}],
            }],
        },
        "Function": function or os.environ.get("AWS_LAMBDA_FUNCTION_NAME", "local"),
        name: value,
    }))


def estimate_minutes(people_ahead, queue):
    """Thời gian chờ ước tính = số người phía trước × thời gian khám trung bình.

    avgServiceMinutes là dữ liệu mẫu (giả lập) trong bảng Queues, không phải số đo thực tế.
    """
    return int(people_ahead) * int(queue.get("avgServiceMinutes", 10))
