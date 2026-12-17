"""pqs-CallNext – POST /queues/{queueId}/call-next

Nhân viên gọi số tiếp theo:
1. Tìm phiếu WAITING có số nhỏ nhất lớn hơn số đang gọi.
2. Trong 1 transaction: cập nhật currentNumber của phòng khám, phiếu mới -> CALLED,
   phiếu đang gọi trước đó -> COMPLETED (hoặc SKIPPED nếu body {"action": "skip"}).
   Điều kiện currentNumber = giá trị cũ giúp 2 nhân viên bấm cùng lúc không gọi trùng.
3. Gửi dữ liệu mới qua WebSocket tới các màn hình đang xem phòng khám này.
4. Phiếu đang chờ trong 3 lượt tới, có đăng ký nhận thông báo -> publish SNS (1 lần / phiếu).
"""
import json
import os

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

import common
from get_queue import queue_summary

WS_ENDPOINT = os.environ.get("WS_ENDPOINT", "")   # https://<api-id>.execute-api.<region>.amazonaws.com/<stage>
TOPIC_ARN = os.environ.get("TOPIC_ARN", "")
NOTIFY_AHEAD = int(os.environ.get("NOTIFY_AHEAD", "3"))
ACTIONS = {"complete": common.COMPLETED, "skip": common.SKIPPED}

sns = boto3.client("sns")


def _transact(queue_id, current, nxt, prev, prev_status):
    t = common.now_iso()
    items = [
        {"Update": {
            "TableName": common.QUEUES_TABLE,
            "Key": {"queueId": queue_id},
            "UpdateExpression": "SET currentNumber = :n, lastCalledAt = :t",
            "ConditionExpression": "currentNumber = :c",
            "ExpressionAttributeValues": {":n": nxt, ":c": current, ":t": t},
        }},
        {"Update": {
            "TableName": common.TICKETS_TABLE,
            "Key": {"queueId": queue_id, "ticketNumber": nxt},
            "UpdateExpression": "SET #s = :called, calledAt = :t",
            "ConditionExpression": "#s = :waiting",
            "ExpressionAttributeNames": {"#s": "status"},
            "ExpressionAttributeValues": {":called": common.CALLED, ":waiting": common.WAITING, ":t": t},
        }},
    ]
    if prev and prev["status"] == common.CALLED:
        items.append({"Update": {
            "TableName": common.TICKETS_TABLE,
            "Key": {"queueId": queue_id, "ticketNumber": current},
            "UpdateExpression": "SET #s = :done, finishedAt = :t",
            "ConditionExpression": "#s = :called",
            "ExpressionAttributeNames": {"#s": "status"},
            "ExpressionAttributeValues": {":done": prev_status, ":called": common.CALLED, ":t": t},
        }})
    # meta.client của resource tự chuyển kiểu Python -> DynamoDB JSON
    common.dynamodb.meta.client.transact_write_items(TransactItems=items)


def broadcast(queue_id, message):
    """Gửi message tới mọi connection của phòng khám queue_id (Query GSI queueId-index).

    Connection đã đóng -> API Gateway trả GoneException (410) -> xóa khỏi bảng Connections.
    """
    if not WS_ENDPOINT:
        print("WS_ENDPOINT chưa cấu hình -> bỏ qua WebSocket")
        return {"sent": 0, "removed": 0}
    api = boto3.client("apigatewaymanagementapi", endpoint_url=WS_ENDPOINT)
    data = json.dumps(message, ensure_ascii=False, default=common._to_json).encode("utf-8")
    sent = removed = 0
    kwargs = {"IndexName": "queueId-index", "KeyConditionExpression": Key("queueId").eq(queue_id)}
    while True:
        page = common.connections_table.query(**kwargs)
        for conn in page.get("Items", []):
            cid = conn["connectionId"]
            try:
                api.post_to_connection(ConnectionId=cid, Data=data)
                sent += 1
            except ClientError as e:
                if e.response["Error"]["Code"] == "GoneException":
                    common.connections_table.delete_item(Key={"connectionId": cid})
                    removed += 1
                else:
                    print(f"ERROR gửi tới {cid}: {e}")
        if "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    return {"sent": sent, "removed": removed}


def notify_soon(queue, current):
    """Publish SNS cho các phiếu còn <= NOTIFY_AHEAD lượt, có notify=true, chưa được báo.

    Nội dung chỉ có tên phòng khám và số thứ tự (dữ liệu giả lập), không có thông tin cá nhân.
    """
    if not TOPIC_ARN:
        return []
    notified = []
    for position, t in enumerate(common.waiting_tickets(queue["queueId"], current, limit=NOTIFY_AHEAD), start=1):
        if not t.get("notify") or t.get("notifiedAt"):
            continue
        try:
            # Điều kiện attribute_not_exists -> mỗi phiếu chỉ được báo 1 lần
            common.tickets_table.update_item(
                Key={"queueId": t["queueId"], "ticketNumber": t["ticketNumber"]},
                UpdateExpression="SET notifiedAt = :t",
                ConditionExpression="attribute_not_exists(notifiedAt)",
                ExpressionAttributeValues={":t": common.now_iso()},
            )
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                continue
            raise
        ahead = position - 1
        text = (
            f"Số {t['displayNumber']}: bạn sắp đến lượt khám tại phòng khám {queue['name']}"
            f"{' (' + queue['room'] + ')' if queue.get('room') else ''}. "
            f"Còn khoảng {ahead} người phía trước. "
            "Vui lòng chuẩn bị và theo dõi màn hình gọi số.\n\n"
            "(Thông báo thử nghiệm của đồ án Patient Queue System – dữ liệu giả lập.)"
        )
        try:
            sns.publish(TopicArn=TOPIC_ARN, Subject=f"Sắp đến lượt: {t['displayNumber']}", Message=text)
            notified.append(t["displayNumber"])
        except ClientError as e:
            print(f"ERROR publish SNS cho {t['displayNumber']}: {e}")
    return notified


def handler(event, context):
    queue_id = common.path_param(event, "queueId")
    if not queue_id or not common.QUEUE_ID_RE.match(queue_id):
        return common.error(400, "queueId không hợp lệ")
    try:
        body = common.parse_body(event)
    except ValueError:
        return common.error(400, "Body phải là JSON hợp lệ")
    action = body.get("action", "complete")
    if action not in ACTIONS:
        return common.error(400, "action phải là 'complete' hoặc 'skip'")

    queue = common.get_queue(queue_id)
    if not queue:
        return common.error(404, f"Không tìm thấy phòng khám '{queue_id}'")
    current = int(queue.get("currentNumber", 0))

    nxt = common.waiting_tickets(queue_id, current, limit=1)
    if not nxt:
        return common.error(409, "Không còn người bệnh nào đang chờ")
    nxt_number = int(nxt[0]["ticketNumber"])
    prev = None
    if current:
        prev = common.tickets_table.get_item(Key={"queueId": queue_id, "ticketNumber": current}).get("Item")

    try:
        _transact(queue_id, current, nxt_number, prev, ACTIONS[action])
    except ClientError as e:
        if e.response["Error"]["Code"] == "TransactionCanceledException":
            return common.error(409, "Số vừa được gọi bởi người khác, vui lòng bấm lại")
        print(f"ERROR CallNext queue={queue_id}: {e}")
        return common.error(500, "Không gọi được số tiếp theo")

    queue = common.get_queue(queue_id)
    summary = queue_summary(queue)
    called = {
        "ticketId": nxt[0]["ticketId"],
        "ticketNumber": nxt_number,
        "displayNumber": nxt[0]["displayNumber"],
    }
    push = broadcast(queue_id, {"type": "QUEUE_UPDATE", "called": called, **summary})
    notified = notify_soon(queue, nxt_number)
    print(f"Gọi {called['displayNumber']} queue={queue_id} ws={push} sns={notified}")
    return common.response(200, {
        "called": called,
        "previous": {"ticketNumber": current, "status": ACTIONS[action]} if prev else None,
        "queue": summary,
        "websocket": push,
        "notified": notified,
    })
