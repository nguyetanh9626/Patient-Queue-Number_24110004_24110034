"""pqs-CallNext – POST /queues/{queueId}/call-next

Nhân viên gọi số tiếp theo:
1. Tìm phiếu WAITING có số nhỏ nhất lớn hơn số đang gọi.
2. Trong 1 transaction: cập nhật currentNumber của phòng khám, phiếu mới -> CALLED,
   phiếu đang gọi trước đó -> COMPLETED (hoặc SKIPPED nếu body {"action": "skip"}).
   Điều kiện currentNumber = giá trị cũ giúp 2 nhân viên bấm cùng lúc không gọi trùng.
3. Gửi dữ liệu mới qua WebSocket tới các màn hình đang xem phòng khám này.
4. Phiếu đang chờ trong 3 lượt tới, có đăng ký nhận thông báo -> publish SNS (1 lần / phiếu).

Week 3:
- Bước 3, 4 chạy SAU khi transaction đã ghi. Lỗi WebSocket/SNS không được làm API trả 500
  (số đã gọi thật trong DynamoDB) -> bắt lỗi, ghi log ERROR + metric để CloudWatch cảnh báo.
- SNS publish thất bại -> xóa dấu notifiedAt để lần gọi số sau gửi lại (trước đây phiếu bị
  đánh dấu "đã báo" dù email chưa được gửi).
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
# SMS_MODE: "live" (goi sns.publish PhoneNumber that) hoac "test" (che do kiem thu khi Learner Lab chan sms-voice:*)
SMS_MODE = os.environ.get("SMS_MODE", "test").lower()
ACTIONS = {"complete": common.COMPLETED, "skip": common.SKIPPED}
ALL_ACTIONS = {"complete", "skip", "recall", "finish", "recall-skipped"}
MAX_RECALL_SKIPPED_TURNS = int(os.environ.get("MAX_RECALL_SKIPPED_TURNS", "10"))

sns = boto3.client("sns")


def _transact(queue_id, current, nxt, prev, prev_status, max_called=None):
    t = common.now_iso()
    high = max(int(max_called or 0), int(current or 0), int(nxt))
    items = [
        {"Update": {
            "TableName": common.QUEUES_TABLE,
            "Key": {"queueId": queue_id},
            "UpdateExpression": "SET currentNumber = :n, maxCalledNumber = :m, lastCalledAt = :t",
            "ConditionExpression": "currentNumber = :c",
            "ExpressionAttributeValues": {":n": nxt, ":m": high, ":c": current, ":t": t},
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
        common.log("WARN", "WS_SKIPPED", reason="WS_ENDPOINT chưa cấu hình")
        return {"sent": 0, "removed": 0, "failed": 0}
    api = boto3.client("apigatewaymanagementapi", endpoint_url=WS_ENDPOINT)
    data = json.dumps(message, ensure_ascii=False, default=common._to_json).encode("utf-8")
    sent = removed = failed = 0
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
                    # Màn hình đã đóng/hết hạn mà $disconnect không chạy -> dọn bản ghi
                    common.connections_table.delete_item(Key={"connectionId": cid})
                    removed += 1
                else:
                    failed += 1
                    common.log("ERROR", "WS_POST_FAILED", queueId=queue_id, connectionId=cid,
                               code=e.response["Error"]["Code"])
        if "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    return {"sent": sent, "removed": removed, "failed": failed}


def _sms_message(ticket, queue, turns_left):
    return (
        f"Thông báo: Quý khách có số thứ tự {ticket['displayNumber']}, "
        f"còn {turns_left} lượt nữa sẽ đến lượt khám tại {queue['name']}. Vui lòng chuẩn bị."
    )


def _send_sms_for_ticket(ticket, queue, turns_left):
    """Gửi SMS qua Amazon SNS tới số điện thoại đã đăng ký trên phiếu (chống trùng bằng smsNotifiedAt).

    - SMS_MODE="live": gọi sns.publish(PhoneNumber=...). Chỉ ghi smsStatus="SENT" khi AWS trả MessageId thật.
      Nếu AWS từ chối (ví dụ Learner Lab chặn PinpointSmsVoiceV2 / Sandbox) -> ghi smsStatus="FAILED" + smsError.
    - SMS_MODE="test": chế độ kiểm thử không giả lập thành công -> ghi smsStatus="TEST_MODE_NOT_SENT" + smsPreview.
    """
    phone = ticket.get("phoneNumber")
    if not phone or ticket.get("smsNotifiedAt"):
        return None
    key = {"queueId": ticket["queueId"], "ticketNumber": ticket["ticketNumber"]}
    mark = common.now_iso()
    try:
        # Chống gửi trùng SMS cho cùng 1 phiếu
        common.tickets_table.update_item(
            Key=key,
            UpdateExpression="SET smsNotifiedAt = :t",
            ConditionExpression="attribute_not_exists(smsNotifiedAt)",
            ExpressionAttributeValues={":t": mark},
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return None
        raise

    text = _sms_message(ticket, queue, turns_left)
    masked = common.mask_phone(phone)

    if SMS_MODE == "test":
        common.tickets_table.update_item(
            Key=key,
            UpdateExpression="SET smsStatus = :st, smsPreview = :p, smsCheckedAt = :t",
            ExpressionAttributeValues={":st": "TEST_MODE_NOT_SENT", ":p": text, ":t": mark},
        )
        common.log("INFO", "SMS_TEST_MODE", ticketId=ticket["ticketId"], phone=masked, turnsLeft=turns_left)
        return {
            "displayNumber": ticket["displayNumber"],
            "phoneMasked": masked,
            "status": "TEST_MODE_NOT_SENT",
            "preview": text,
        }

    try:
        resp = sns.publish(
            PhoneNumber=phone,
            Message=text,
            MessageAttributes={
                "AWS.SNS.SMS.SMSType": {"DataType": "String", "StringValue": "Transactional"},
            },
        )
        mid = resp.get("MessageId", "")
        common.tickets_table.update_item(
            Key=key,
            UpdateExpression="SET smsStatus = :st, smsMessageId = :m, smsSentAt = :t REMOVE smsError",
            ExpressionAttributeValues={":st": "SENT", ":m": mid, ":t": common.now_iso()},
        )
        common.metric("SmsSent")
        common.log("INFO", "SMS_SENT", ticketId=ticket["ticketId"], phone=masked, messageId=mid)
        return {
            "displayNumber": ticket["displayNumber"],
            "phoneMasked": masked,
            "status": "SENT",
            "messageId": mid,
        }
    except Exception as e:
        err_text = str(e)[:240]
        common.metric("SmsFailed")
        common.log("ERROR", "SMS_PUBLISH_FAILED", ticketId=ticket["ticketId"], phone=masked, error=err_text)
        # Không giả lập thành công: ghi rõ FAILED + mã lỗi AWS để kiểm tra trong DynamoDB
        try:
            common.tickets_table.update_item(
                Key=key,
                UpdateExpression="SET smsStatus = :st, smsError = :e, smsPreview = :p",
                ExpressionAttributeValues={":st": "FAILED", ":e": err_text, ":p": text},
            )
        except ClientError as e2:
            common.log("ERROR", "SMS_STATUS_SAVE_FAILED", ticketId=ticket["ticketId"], error=str(e2))
        return {
            "displayNumber": ticket["displayNumber"],
            "phoneMasked": masked,
            "status": "FAILED",
            "error": err_text,
        }


def notify_soon(queue, current):
    """Thông báo cho các phiếu còn <= NOTIFY_AHEAD lượt:
    - Nếu phiếu có phoneNumber: gửi SMS qua Amazon SNS (theo SMS_MODE: live hoặc test).
    - Nếu có TOPIC_ARN và phiếu bật notify (không chỉ riêng SMS): giữ nguyên gửi Email Topic.
    """
    notified = []
    sms_results = []
    for position, t in enumerate(common.waiting_tickets(queue["queueId"], current, limit=NOTIFY_AHEAD), start=1):
        # 1. SMS cho phiếu có đăng ký số điện thoại
        if t.get("phoneNumber") and not t.get("smsNotifiedAt"):
            res = _send_sms_for_ticket(t, queue, position)
            if res:
                sms_results.append(res)

        # 2. Giữ nguyên thông báo Email Topic (nếu TOPIC_ARN được cấu hình và phiếu không chỉ gửi SMS)
        if not TOPIC_ARN or not t.get("notify") or t.get("notifiedAt"):
            continue
        key = {"queueId": t["queueId"], "ticketNumber": t["ticketNumber"]}
        mark = common.now_iso()
        try:
            common.tickets_table.update_item(
                Key=key,
                UpdateExpression="SET notifiedAt = :t",
                ConditionExpression="attribute_not_exists(notifiedAt)",
                ExpressionAttributeValues={":t": mark},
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
            sns.publish(
                TopicArn=TOPIC_ARN,
                Subject=f"Sắp đến lượt: {t['displayNumber']}",
                Message=text,
                MessageAttributes={
                    "ticketId": {"DataType": "String", "StringValue": t["ticketId"]},
                    "queueId": {"DataType": "String", "StringValue": t["queueId"]},
                },
            )
            notified.append(t["displayNumber"])
            common.metric("SnsPublished")
        except Exception as e:
            common.metric("SnsPublishFailed")
            common.log("ERROR", "SNS_PUBLISH_FAILED", ticketId=t["ticketId"], error=str(e))
            try:
                common.tickets_table.update_item(
                    Key=key,
                    UpdateExpression="REMOVE notifiedAt",
                    ConditionExpression="notifiedAt = :t",
                    ExpressionAttributeValues={":t": mark},
                )
            except ClientError as e2:
                common.log("ERROR", "SNS_UNMARK_FAILED", ticketId=t["ticketId"], error=str(e2))
    return notified, sms_results


def _safe_broadcast(queue_id, message):
    try:
        push = broadcast(queue_id, message)
    except Exception as e:
        push = {"sent": 0, "removed": 0, "failed": -1}
        common.log("ERROR", "WS_BROADCAST_FAILED", queueId=queue_id, error=str(e))
    if push["sent"]:
        common.metric("WsMessagesSent", push["sent"])
    if push["failed"]:
        common.metric("WsBroadcastErrors", abs(push["failed"]))
    return push


def _handle_patch_queue(queue_id, body):
    """PATCH /queues/{queueId} – tạm dừng hoặc mở lại nhận số ({"isOpen": true|false})."""
    if "isOpen" not in body or not isinstance(body["isOpen"], bool):
        return common.error(400, "isOpen phải là true hoặc false")
    is_open = body["isOpen"]
    try:
        common.queues_table.update_item(
            Key={"queueId": queue_id},
            UpdateExpression="SET isOpen = :o",
            ConditionExpression="attribute_exists(queueId)",
            ExpressionAttributeValues={":o": is_open},
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return common.error(404, f"Không tìm thấy phòng khám '{queue_id}'")
        common.log("ERROR", "QUEUE_STATUS_UPDATE_FAILED", queueId=queue_id, error=str(e))
        return common.error(500, "Không cập nhật được trạng thái phòng khám")

    queue = common.get_queue(queue_id)
    summary = queue_summary(queue)
    push = _safe_broadcast(queue_id, {"type": "QUEUE_UPDATE", **summary})
    common.log("INFO", "QUEUE_STATUS_CHANGED", queueId=queue_id, isOpen=is_open, websocket=push)
    return common.response(200, {"queue": summary, "isOpen": is_open, "websocket": push})


def _handle_recall(queue_id, queue, current):
    """Gọi lại số đang phục vụ (không đổi trạng thái phiếu, cập nhật lastCalledAt và đẩy WebSocket)."""
    if not current:
        return common.error(409, "Chưa có số nào đang phục vụ để gọi lại")
    prev = common.tickets_table.get_item(Key={"queueId": queue_id, "ticketNumber": current}).get("Item")
    if not prev or prev.get("status") != common.CALLED:
        return common.error(409, "Hiện không có số nào đang phục vụ để gọi lại")

    t = common.now_iso()
    try:
        common.queues_table.update_item(
            Key={"queueId": queue_id},
            UpdateExpression="SET lastCalledAt = :t",
            ConditionExpression="currentNumber = :c",
            ExpressionAttributeValues={":t": t, ":c": current},
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return common.error(409, "Số đang gọi vừa thay đổi, vui lòng tải lại")
        common.log("ERROR", "RECALL_FAILED", queueId=queue_id, error=str(e))
        return common.error(500, "Không gọi lại được số")

    queue = common.get_queue(queue_id)
    summary = queue_summary(queue)
    called = {
        "ticketId": prev["ticketId"],
        "ticketNumber": current,
        "displayNumber": prev["displayNumber"],
    }
    push = _safe_broadcast(queue_id, {"type": "QUEUE_UPDATE", "recall": True, "called": called, **summary})
    common.log("INFO", "RECALL", queueId=queue_id, called=called["displayNumber"], websocket=push)
    return common.response(200, {
        "called": called,
        "recalled": True,
        "queue": summary,
        "websocket": push,
        "notified": [],
    })


def _handle_finish(queue_id, queue, current):
    """Hoàn thành lượt đang phục vụ mà không gọi số tiếp theo."""
    if not current:
        return common.error(409, "Chưa có số nào đang phục vụ để hoàn thành")
    prev = common.tickets_table.get_item(Key={"queueId": queue_id, "ticketNumber": current}).get("Item")
    if not prev or prev.get("status") != common.CALLED:
        return common.error(409, "Hiện không có số nào đang phục vụ để hoàn thành")

    t = common.now_iso()
    try:
        common.tickets_table.update_item(
            Key={"queueId": queue_id, "ticketNumber": current},
            UpdateExpression="SET #s = :done, finishedAt = :t",
            ConditionExpression="#s = :called",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":done": common.COMPLETED, ":called": common.CALLED, ":t": t},
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return common.error(409, "Phiếu vừa được cập nhật bởi người khác, vui lòng tải lại")
        common.log("ERROR", "FINISH_FAILED", queueId=queue_id, error=str(e))
        return common.error(500, "Không hoàn thành được lượt khám")

    queue = common.get_queue(queue_id)
    summary = queue_summary(queue)
    finished = {
        "ticketId": prev["ticketId"],
        "ticketNumber": current,
        "displayNumber": prev["displayNumber"],
        "status": common.COMPLETED,
    }
    push = _safe_broadcast(queue_id, {"type": "QUEUE_UPDATE", "finished": finished, **summary})
    common.log("INFO", "FINISH_TICKET", queueId=queue_id, finished=finished["displayNumber"], websocket=push)
    return common.response(200, {
        "finished": finished,
        "queue": summary,
        "websocket": push,
        "notified": [],
    })


def _handle_recall_skipped(queue_id, queue, current, body):
    """Gọi lại một phiếu đã bị SKIPPED (bệnh nhân đến trễ, không quá MAX_RECALL_SKIPPED_TURNS lượt)."""
    raw_num = body.get("ticketNumber")
    if isinstance(raw_num, bool) or not isinstance(raw_num, int) or raw_num < 1:
        return common.error(400, "ticketNumber phải là số nguyên dương")

    target = common.tickets_table.get_item(Key={"queueId": queue_id, "ticketNumber": raw_num}).get("Item")
    if not target:
        return common.error(404, f"Không tìm thấy phiếu số {raw_num} trong phòng khám '{queue_id}'")
    if target.get("status") != common.SKIPPED:
        return common.error(409, f"Phiếu {target['displayNumber']} không ở trạng thái Bỏ qua nên không thể gọi lại")

    ref = max(current, int(queue.get("maxCalledNumber", current)))
    late_turns = max(0, ref - raw_num)
    if late_turns > MAX_RECALL_SKIPPED_TURNS:
        return common.error(
            409,
            f"Phiếu {target['displayNumber']} đã trễ {late_turns} lượt (vượt quá {MAX_RECALL_SKIPPED_TURNS} lượt), "
            "không thể gọi lại. Vui lòng hướng dẫn người bệnh lấy số mới",
        )

    prev = None
    if current and current != raw_num:
        prev = common.tickets_table.get_item(Key={"queueId": queue_id, "ticketNumber": current}).get("Item")

    t = common.now_iso()
    items = [
        {"Update": {
            "TableName": common.QUEUES_TABLE,
            "Key": {"queueId": queue_id},
            "UpdateExpression": "SET currentNumber = :n, maxCalledNumber = :m, lastCalledAt = :t",
            "ConditionExpression": "currentNumber = :c",
            "ExpressionAttributeValues": {":n": raw_num, ":m": ref, ":c": current, ":t": t},
        }},
        {"Update": {
            "TableName": common.TICKETS_TABLE,
            "Key": {"queueId": queue_id, "ticketNumber": raw_num},
            "UpdateExpression": "SET #s = :called, calledAt = :t, recalledFromSkipped = :yes REMOVE finishedAt",
            "ConditionExpression": "#s = :skipped",
            "ExpressionAttributeNames": {"#s": "status"},
            "ExpressionAttributeValues": {":called": common.CALLED, ":skipped": common.SKIPPED, ":t": t, ":yes": True},
        }},
    ]
    if prev and prev.get("status") == common.CALLED:
        items.append({"Update": {
            "TableName": common.TICKETS_TABLE,
            "Key": {"queueId": queue_id, "ticketNumber": current},
            "UpdateExpression": "SET #s = :done, finishedAt = :t",
            "ConditionExpression": "#s = :called",
            "ExpressionAttributeNames": {"#s": "status"},
            "ExpressionAttributeValues": {":done": common.COMPLETED, ":called": common.CALLED, ":t": t},
        }})

    try:
        common.dynamodb.meta.client.transact_write_items(TransactItems=items)
    except ClientError as e:
        if e.response["Error"]["Code"] == "TransactionCanceledException":
            return common.error(409, "Trạng thái hàng đợi hoặc phiếu vừa thay đổi, vui lòng tải lại")
        common.log("ERROR", "RECALL_SKIPPED_FAILED", queueId=queue_id, ticketNumber=raw_num, error=str(e))
        return common.error(500, "Không gọi lại được phiếu đã bỏ qua")

    queue = common.get_queue(queue_id)
    summary = queue_summary(queue)
    called = {
        "ticketId": target["ticketId"],
        "ticketNumber": raw_num,
        "displayNumber": target["displayNumber"],
    }
    push = _safe_broadcast(queue_id, {"type": "QUEUE_UPDATE", "recalledSkipped": True, "called": called, **summary})
    common.metric("CallsMade")
    common.log("INFO", "RECALL_SKIPPED", queueId=queue_id, called=called["displayNumber"],
               lateTurns=late_turns, previous=current, websocket=push)
    return common.response(200, {
        "called": called,
        "recalledSkipped": True,
        "lateTurns": late_turns,
        "previous": {"ticketNumber": current, "status": common.COMPLETED} if (prev and prev.get("status") == common.CALLED) else None,
        "queue": summary,
        "websocket": push,
        "notified": [],
        "sms": [],
    })


def handler(event, context):
    common.set_request_id(context)
    queue_id = common.path_param(event, "queueId")
    if not queue_id or not common.QUEUE_ID_RE.match(queue_id):
        return common.error(400, "queueId không hợp lệ")
    try:
        body = common.parse_body(event)
    except ValueError:
        return common.error(400, "Body phải là JSON hợp lệ")

    if (event.get("httpMethod") or "").upper() == "PATCH":
        return _handle_patch_queue(queue_id, body)

    action = body.get("action", "complete")
    if not isinstance(action, str) or action not in ALL_ACTIONS:
        return common.error(400, "action phải là 'complete', 'skip', 'recall', 'finish' hoặc 'recall-skipped'")

    queue = common.get_queue(queue_id)
    if not queue:
        return common.error(404, f"Không tìm thấy phòng khám '{queue_id}'")
    current = int(queue.get("currentNumber", 0))

    if action == "recall":
        return _handle_recall(queue_id, queue, current)
    if action == "finish":
        return _handle_finish(queue_id, queue, current)
    if action == "recall-skipped":
        return _handle_recall_skipped(queue_id, queue, current, body)

    nxt = common.waiting_tickets(queue_id, current, limit=1)
    if not nxt:
        return common.error(409, "Không còn người bệnh nào đang chờ")
    nxt_number = int(nxt[0]["ticketNumber"])
    prev = None
    if current:
        prev = common.tickets_table.get_item(Key={"queueId": queue_id, "ticketNumber": current}).get("Item")

    try:
        _transact(queue_id, current, nxt_number, prev, ACTIONS[action], queue.get("maxCalledNumber"))
    except ClientError as e:
        if e.response["Error"]["Code"] == "TransactionCanceledException":
            common.log("WARN", "CALL_NEXT_CONFLICT", queueId=queue_id, current=current, next=nxt_number)
            return common.error(409, "Số vừa được gọi bởi người khác, vui lòng bấm lại")
        common.log("ERROR", "CALL_NEXT_FAILED", queueId=queue_id, error=str(e))
        return common.error(500, "Không gọi được số tiếp theo")

    # Từ đây số đã được gọi thật trong DynamoDB -> mọi lỗi phía sau chỉ ghi log, vẫn trả 200
    queue = common.get_queue(queue_id)
    summary = queue_summary(queue)
    called = {
        "ticketId": nxt[0]["ticketId"],
        "ticketNumber": nxt_number,
        "displayNumber": nxt[0]["displayNumber"],
    }
    push = _safe_broadcast(queue_id, {"type": "QUEUE_UPDATE", "called": called, **summary})
    try:
        notified, sms_results = notify_soon(queue, nxt_number)
    except Exception as e:
        notified, sms_results = [], []
        common.metric("SnsPublishFailed")
        common.log("ERROR", "NOTIFY_FAILED", queueId=queue_id, error=str(e))
    common.metric("CallsMade")
    common.metric("WaitingCount", summary["waitingCount"])
    common.log("INFO", "CALL_NEXT", queueId=queue_id, called=called["displayNumber"], action=action,
               previous=current, websocket=push, notified=notified, sms=sms_results)
    return common.response(200, {
        "called": called,
        "previous": {"ticketNumber": current, "status": ACTIONS[action]} if prev else None,
        "queue": summary,
        "websocket": push,
        "notified": notified,
        "sms": sms_results,
    })
