"""pqs-CreateTicket – POST /queues/{queueId}/tickets

Cấp số thứ tự mới cho một phòng khám:
1. Kiểm tra queueId và phòng khám có tồn tại.
2. Nếu client gửi requestId đã dùng trước đó (bấm lại / mạng lỗi rồi gửi lại) -> trả lại phiếu cũ.
3. Tăng bộ đếm lastIssued bằng UpdateItem ADD (atomic counter) -> số mới, không bao giờ trùng.
4. Ghi phiếu WAITING vào bảng Tickets (cùng bản ghi chống trùng requestId, trong 1 transaction).
5. Trả số thứ tự, số người đang chờ phía trước, thời gian chờ ước tính.

Body (JSON, không bắt buộc): {"requestId": "<uuid do trình duyệt tạo>", "notify": true|false}
"""
import json
import os
import re
import secrets
import time

import boto3
from botocore.exceptions import ClientError

import common

REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9-]{8,64}$")
IDEMPOTENCY_TTL_SECONDS = 24 * 3600
TOPIC_ARN = os.environ.get("TOPIC_ARN", "")
sns = boto3.client("sns")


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
        "accessCode": ticket.get("accessCode"),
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
        "phoneMasked": common.mask_phone(ticket.get("phoneNumber")),
        "smsStatus": ticket.get("smsStatus"),
        "emailMasked": ticket.get("emailMasked"),
        "emailStatus": ticket.get("emailStatus"),
        "duplicate": duplicate,
        "note": "Thời gian chờ chỉ là ước tính, không phải thời gian chính xác.",
    }


def _find_email_subscription(email_norm):
    """Tìm subscription theo email trong TOPIC_ARN (hỗ trợ phân trang NextToken)."""
    token = None
    while True:
        params = {"TopicArn": TOPIC_ARN}
        if token:
            params["NextToken"] = token
        resp = sns.list_subscriptions_by_topic(**params)
        for sub in resp.get("Subscriptions", []):
            if sub.get("Protocol") == "email" and (sub.get("Endpoint") or "").lower() == email_norm:
                return sub.get("SubscriptionArn", "")
        token = resp.get("NextToken")
        if not token:
            return None


def _subscribe_email(email_norm, ticket_id):
    """Đăng ký SNS email kèm FilterPolicy theo ticketId.

    Nếu email đã từng đăng ký trên topic (dùng lại cùng 1 Gmail không cần +1):
    - Đã xác nhận (ARN thật): tự gộp thêm ticketId vào FilterPolicy -> trả "CONFIRMED".
    - Đang chờ xác nhận (PendingConfirmation): giữ "PENDING_CONFIRMATION".
    """
    try:
        resp = sns.subscribe(
            TopicArn=TOPIC_ARN,
            Protocol="email",
            Endpoint=email_norm,
            Attributes={"FilterPolicy": json.dumps({"ticketId": [ticket_id]})},
        )
        arn = resp.get("SubscriptionArn", "")
        return "CONFIRMED" if arn.startswith("arn:aws:sns:") else "PENDING_CONFIRMATION"
    except ClientError as e:
        if "different attributes" not in str(e).lower():
            raise
        sub_arn = _find_email_subscription(email_norm)
        if not sub_arn:
            raise
        if not sub_arn.startswith("arn:aws:sns:"):
            return "PENDING_CONFIRMATION"
        attrs = sns.get_subscription_attributes(SubscriptionArn=sub_arn).get("Attributes", {})
        raw_policy = attrs.get("FilterPolicy")
        if raw_policy:
            try:
                policy = json.loads(raw_policy)
            except ValueError:
                policy = {}
            ids = policy.get("ticketId")
            if not isinstance(ids, list):
                ids = []
            if ticket_id not in ids:
                ids.append(ticket_id)
            policy["ticketId"] = ids[-20:]
            sns.set_subscription_attributes(
                SubscriptionArn=sub_arn,
                AttributeName="FilterPolicy",
                AttributeValue=json.dumps(policy),
            )
        return "CONFIRMED"


def handler(event, context):
    common.set_request_id(context)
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

    raw_phone = body.get("phoneNumber")
    phone_e164 = None
    if raw_phone is not None and raw_phone != "":
        phone_e164 = common.normalize_vn_phone(raw_phone)
        if not phone_e164:
            return common.error(400, "Số điện thoại Việt Nam không hợp lệ (ví dụ: 0912345678 hoặc +84912345678)")
        notify = True

    raw_email = body.get("email")
    email_norm = None
    if raw_email is not None and raw_email != "":
        email_norm = common.normalize_email(raw_email)
        if not email_norm:
            return common.error(400, "Địa chỉ email không hợp lệ (ví dụ: tenban@gmail.com)")
        notify = True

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
        common.log("ERROR", "COUNTER_FAILED", queueId=queue_id, error=str(e))
        return common.error(500, "Không cấp được số, vui lòng thử lại")
    number = int(updated["Attributes"]["lastIssued"])

    ticket = {
        "queueId": queue_id,
        "ticketNumber": number,
        "ticketId": common.ticket_id(queue_id, number),
        "accessCode": secrets.token_hex(3).upper(),   # mã xác minh 6 ký tự khi tra cứu phiếu (Week 3)
        "displayNumber": common.display_number(queue, number),
        "status": common.WAITING,
        "notify": notify,
        "createdAt": common.now_iso(),
    }
    if phone_e164:
        ticket["phoneNumber"] = phone_e164
        ticket["smsStatus"] = "PENDING"
    if email_norm:
        ticket["emailMasked"] = common.mask_email(email_norm)
        ticket["emailStatus"] = "PENDING_CONFIRMATION" if TOPIC_ARN else "NO_TOPIC"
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
        common.log("ERROR", "TICKET_SAVE_FAILED", queueId=queue_id, number=number, error=str(e))
        # Số `number` đã tăng nhưng không có phiếu -> CallNext bỏ qua số trống này.
        return common.error(500, "Lưu phiếu thất bại, vui lòng thử lại")

    # Nếu người bệnh nhập email -> đăng ký SNS Subscription kèm FilterPolicy theo đúng ticketId
    # (hoặc tự cập nhật FilterPolicy nếu email này đã từng đăng ký trước đó)
    if email_norm and TOPIC_ARN:
        try:
            new_status = _subscribe_email(email_norm, ticket["ticketId"])
            if new_status != ticket["emailStatus"]:
                ticket["emailStatus"] = new_status
                try:
                    common.tickets_table.update_item(
                        Key={"queueId": queue_id, "ticketNumber": number},
                        UpdateExpression="SET emailStatus = :st",
                        ExpressionAttributeValues={":st": new_status},
                    )
                except ClientError:
                    pass
            common.log("INFO", "EMAIL_SUBSCRIBED", ticketId=ticket["ticketId"],
                       email=ticket["emailMasked"], status=ticket["emailStatus"])
        except Exception as e:
            err_msg = str(e)[:200]
            ticket["emailStatus"] = "SUBSCRIBE_FAILED"
            common.log("ERROR", "EMAIL_SUBSCRIBE_FAILED", ticketId=ticket["ticketId"], email=ticket["emailMasked"], error=err_msg)
            try:
                common.tickets_table.update_item(
                    Key={"queueId": queue_id, "ticketNumber": number},
                    UpdateExpression="SET emailStatus = :st, emailError = :e",
                    ExpressionAttributeValues={":st": "SUBSCRIBE_FAILED", ":e": err_msg},
                )
            except ClientError:
                pass

    res = _result(queue, ticket)
    common.log("INFO", "TICKET_CREATED", queueId=queue_id, displayNumber=ticket["displayNumber"], notify=notify)
    common.metric("TicketsIssued")
    common.metric("WaitingCount", res["peopleAhead"] + 1)
    return common.response(201, res)

