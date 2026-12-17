"""pqs-GetQueue – xem hàng đợi (chỉ đọc)

Một function phục vụ 3 route (cùng là thao tác đọc bảng Queues/Tickets):
- GET /queues                          danh sách phòng khám (cho kiosk)
- GET /queues/{queueId}                số đang gọi, danh sách số đang chờ, thời gian chờ ước tính
- GET /queues/{queueId}/statistics     thống kê số phiếu theo trạng thái
"""
from boto3.dynamodb.conditions import Key

import common

MAX_WAITING_LIST = 50  # chỉ trả tối đa 50 số đang chờ cho màn hình


def queue_summary(queue):
    """Dữ liệu hàng đợi dùng chung cho GET /queues/{id} và cho tin nhắn WebSocket của CallNext."""
    current = int(queue.get("currentNumber", 0))
    waiting = common.waiting_tickets(queue["queueId"], current)
    count = len(waiting)
    return {
        "queueId": queue["queueId"],
        "queueName": queue["name"],
        "room": queue.get("room", ""),
        "currentNumber": current,
        "currentDisplay": common.display_number(queue, current) if current else None,
        "lastIssued": int(queue.get("lastIssued", 0)),
        "waitingCount": count,
        "waiting": [
            {"ticketNumber": int(t["ticketNumber"]), "displayNumber": t["displayNumber"]}
            for t in waiting[:MAX_WAITING_LIST]
        ],
        "avgServiceMinutes": int(queue.get("avgServiceMinutes", 10)),
        # Người lấy số ngay bây giờ sẽ có `count` người phía trước
        "estimatedWaitMinutesForNewTicket": common.estimate_minutes(count, queue),
        "lastCalledAt": queue.get("lastCalledAt"),
    }


def list_queues():
    # Bảng Queues chỉ có vài phòng khám -> Scan chấp nhận được.
    items = common.queues_table.scan().get("Items", [])
    items.sort(key=lambda q: q.get("sortOrder", 99))
    return [
        {
            "queueId": q["queueId"],
            "queueName": q["name"],
            "room": q.get("room", ""),
            "prefix": q.get("prefix", ""),
            "isOpen": q.get("isOpen", True),
            "avgServiceMinutes": int(q.get("avgServiceMinutes", 10)),
        }
        for q in items
    ]


def statistics(queue):
    counts = {s: 0 for s in (common.WAITING, common.CALLED, common.COMPLETED, common.SKIPPED)}
    kwargs = {
        "KeyConditionExpression": Key("queueId").eq(queue["queueId"]),
        "ProjectionExpression": "#s",
        "ExpressionAttributeNames": {"#s": "status"},
    }
    while True:
        page = common.tickets_table.query(**kwargs)
        for t in page.get("Items", []):
            counts[t["status"]] = counts.get(t["status"], 0) + 1
        if "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    return {
        "queueId": queue["queueId"],
        "queueName": queue["name"],
        "totalIssued": int(queue.get("lastIssued", 0)),
        "totalTickets": sum(counts.values()),
        "byStatus": counts,
        "currentNumber": int(queue.get("currentNumber", 0)),
        "avgServiceMinutes": int(queue.get("avgServiceMinutes", 10)),
        "estimatedWaitMinutesForNewTicket": common.estimate_minutes(counts[common.WAITING], queue),
    }


def handler(event, context):
    resource = event.get("resource", "")
    if resource == "/queues":
        return common.response(200, {"queues": list_queues()})

    queue_id = common.path_param(event, "queueId")
    if not queue_id or not common.QUEUE_ID_RE.match(queue_id):
        return common.error(400, "queueId không hợp lệ")
    queue = common.get_queue(queue_id)
    if not queue:
        return common.error(404, f"Không tìm thấy phòng khám '{queue_id}'")

    if resource.endswith("/statistics"):
        return common.response(200, statistics(queue))
    return common.response(200, queue_summary(queue))
