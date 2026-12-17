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

WAITING, CALLED, COMPLETED, SKIPPED = "WAITING", "CALLED", "COMPLETED", "SKIPPED"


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
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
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


def estimate_minutes(people_ahead, queue):
    """Thời gian chờ ước tính = số người phía trước × thời gian khám trung bình.

    avgServiceMinutes là dữ liệu mẫu (giả lập) trong bảng Queues, không phải số đo thực tế.
    """
    return int(people_ahead) * int(queue.get("avgServiceMinutes", 10))
