"""pqs-CreateTicket – POST /queues/{queueId}/tickets

Cấp số thứ tự mới cho một phòng khám:
1. Kiểm tra queueId và phòng khám có tồn tại.
2. Nếu client gửi requestId đã dùng trước đó (bấm lại / mạng lỗi rồi gửi lại) -> trả lại phiếu cũ.
3. Tăng bộ đếm lastIssued bằng UpdateItem ADD (atomic counter) -> số mới, không bao giờ trùng.
4. Ghi phiếu WAITING vào bảng Tickets (cùng bản ghi chống trùng requestId, trong 1 transaction).
5. Trả số thứ tự, số người đang chờ phía trước, thời gian chờ ước tính.

Body (JSON, không bắt buộc): {"requestId": "<uuid do trình duyệt tạo>", "notify": true|false}
"""
import re
import time

from botocore.exceptions import ClientError

import common

REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9-]{8,64}$")
IDEMPOTENCY_TTL_SECONDS = 24 * 3600


def _request_key(request_id):
    # Bản ghi chống trùng nằm chung bảng Tickets nhưng ở partition riêng "REQ#<requestId>",
    # nên Query theo queueId thật không bao giờ đọc phải nó.
    return {"queueId": f"REQ#{request_id}", "ticketNumber": 0}


def _existing_ticket(request_id):
    req = common.tickets_table.get_item(Key=_request_key(request_id)).get("Item")
    if not req:
        return None
    return common.tickets_table.get_item(
        Key={"queueId": req["ticketQueueId"], "ticketNumber": req["ticketNumberRef"]}
    ).get("Item")


def _result(queue, ticket, duplicate=False):
    current = int(queue.get("currentNumber", 0))
    ahead = common.count_waiting_before(queue["queueId"], current, ticket["ticketNumber"])
    return {
        "ticketId": ticket["ticketId"],
        "queueId": queue["queueId"],
        "queueName": queue["name"],
        "ticketNumber": int(ticket["ticketNumber"]),
        "displayNumber": ticket["displayNumber"],
        "status": ticket["status"],
        "createdAt": ticket["createdAt"],
        "currentNumber": current,
        "currentDisplay": common.display_number(queue, current) if current else None,
        "peopleAhead": ahead,
        "estimatedWaitMinutes": common.estimate_minutes(ahead, queue),
        "avgServiceMinutes": int(queue.get("avgServiceMinutes", 10)),
        "duplicate": duplicate,
        "note": "Thời gian chờ chỉ là ước tính, không phải thời gian chính xác.",
    }


def handler(event, context):
    queue_id = common.path_param(event, "queueId")
    if not queue_id or not common.QUEUE_ID_RE.match(queue_id):
        return common.error(400, "queueId không hợp lệ")
    try:
        body = common.parse_body(event)
    except ValueError:
        return common.error(400, "Body phải là JSON hợp lệ")

    request_id = body.get("requestId")
    if request_id is not None and (not isinstance(request_id, str) or not REQUEST_ID_RE.match(request_id)):
        return common.error(400, "requestId không hợp lệ (8-64 ký tự chữ, số, dấu -)")
    notify = body.get("notify", False)
    if not isinstance(notify, bool):
        return common.error(400, "notify phải là true hoặc false")

    queue = common.get_queue(queue_id)
    if not queue:
        return common.error(404, f"Không tìm thấy phòng khám '{queue_id}'")
    if queue.get("isOpen") is False:
        return common.error(409, "Phòng khám đang tạm ngừng nhận số")

    # Retry với requestId cũ -> trả lại phiếu cũ, không tăng bộ đếm
    if request_id:
        old = _existing_ticket(request_id)
        if old:
            return common.response(200, _result(queue, old, duplicate=True))

    # ATOMIC COUNTER: DynamoDB thực hiện "ADD lastIssued 1" tuần tự trên item,
    # mỗi request nhận một giá trị khác nhau dù gửi cùng lúc.
    try:
        updated = common.queues_table.update_item(
            Key={"queueId": queue_id},
            UpdateExpression="ADD lastIssued :one",
            ConditionExpression="attribute_exists(queueId)",
            ExpressionAttributeValues={":one": 1},
            ReturnValues="UPDATED_NEW",
        )
    except ClientError as e:
        print(f"ERROR tăng bộ đếm queue={queue_id}: {e}")
        return common.error(500, "Không cấp được số, vui lòng thử lại")
    number = int(updated["Attributes"]["lastIssued"])

    ticket = {
        "queueId": queue_id,
        "ticketNumber": number,
        "ticketId": common.ticket_id(queue_id, number),
        "displayNumber": common.display_number(queue, number),
        "status": common.WAITING,
        "notify": notify,
        "createdAt": common.now_iso(),
    }
    writes = [{
        "Put": {
            "TableName": common.TICKETS_TABLE,
            "Item": ticket,
            "ConditionExpression": "attribute_not_exists(ticketNumber)",
        }
    }]
    if request_id:
        writes.append({
            "Put": {
                "TableName": common.TICKETS_TABLE,
                "Item": {
                    **_request_key(request_id),
                    "ticketQueueId": queue_id,
                    "ticketNumberRef": number,
                    "expiresAt": int(time.time()) + IDEMPOTENCY_TTL_SECONDS,  # TTL tự xóa sau 24h
                },
                "ConditionExpression": "attribute_not_exists(queueId)",
            }
        })

    try:
        # meta.client của resource tự chuyển kiểu Python -> DynamoDB JSON, nên truyền giá trị thường
        common.dynamodb.meta.client.transact_write_items(TransactItems=writes)
    except ClientError as e:
        code = e.response["Error"]["Code"]
        # Hai request cùng requestId đến gần như đồng thời: request sau thua ở điều kiện
        # attribute_not_exists -> số vừa tăng bị bỏ trống (gap), trả về phiếu của request trước.
        if code == "TransactionCanceledException" and request_id:
            old = _existing_ticket(request_id)
            if old:
                return common.response(200, _result(queue, old, duplicate=True))
        print(f"ERROR lưu phiếu queue={queue_id} number={number}: {e}")
        # Số `number` đã tăng nhưng không có phiếu -> CallNext bỏ qua số trống này.
        return common.error(500, "Lưu phiếu thất bại, vui lòng thử lại")

    print(f"Cấp số {ticket['displayNumber']} cho queue={queue_id}")
    return common.response(201, _result(queue, ticket))

