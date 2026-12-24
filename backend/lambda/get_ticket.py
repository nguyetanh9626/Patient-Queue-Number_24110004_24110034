"""pqs-GetTicket – GET /tickets/{ticketId}

Xem trạng thái phiếu khám: số thứ tự, trạng thái, số người phía trước, thời gian chờ ước tính.
ticketId có dạng "<queueId>-<số>" (ví dụ noi-tong-quat-12) nên tách ra được khóa của bảng
Tickets (queueId + ticketNumber) -> GetItem trực tiếp, không cần GSI.
"""
import hmac

import common


def handler(event, context):
    common.set_request_id(context)
    tid = common.path_param(event, "ticketId") or ""
    m = common.TICKET_ID_RE.match(tid)
    if not m:
        return common.error(400, "ticketId không hợp lệ, ví dụ đúng: noi-tong-quat-12")
    queue_id, number = m.group(1), int(m.group(2))

    ticket = common.tickets_table.get_item(Key={"queueId": queue_id, "ticketNumber": number}).get("Item")
    queue = common.get_queue(queue_id) if ticket else None
    if not ticket or not queue:
        return common.error(404, f"Không tìm thấy phiếu '{tid}'")

    # Week 3: phiếu mới có accessCode -> yêu cầu khớp ?code=... (phiếu cũ Week 2 không có accessCode vẫn xem được)
    expected_code = ticket.get("accessCode")
    if expected_code:
        qs = event.get("queryStringParameters") or {}
        provided = (qs.get("code") or "").strip().upper()
        if not provided or not hmac.compare_digest(provided, expected_code.upper()):
            return common.error(403, "Cần nhập đúng mã xác minh (6 ký tự in trên phiếu) để tra cứu phiếu này")

    current = int(queue.get("currentNumber", 0))
    ahead = 0
    if ticket["status"] == common.WAITING:
        ahead = common.count_waiting_before(queue_id, current, number)
    return common.response(200, {
        "ticketId": ticket["ticketId"],
        "queueId": queue_id,
        "queueName": queue["name"],
        "room": queue.get("room", ""),
        "ticketNumber": number,
        "displayNumber": ticket["displayNumber"],
        "status": ticket["status"],
        "createdAt": ticket["createdAt"],
        "calledAt": ticket.get("calledAt"),
        "currentNumber": current,
        "currentDisplay": common.display_number(queue, current) if current else None,
        "peopleAhead": ahead,
        "estimatedWaitMinutes": common.estimate_minutes(ahead, queue) if ticket["status"] == common.WAITING else 0,
        "phoneMasked": common.mask_phone(ticket.get("phoneNumber")),
        "smsStatus": ticket.get("smsStatus"),
        "smsSentAt": ticket.get("smsSentAt"),
        "smsError": ticket.get("smsError"),
        "smsPreview": ticket.get("smsPreview"),
        "emailMasked": ticket.get("emailMasked"),
        "emailStatus": ticket.get("emailStatus"),
        "note": "Thời gian chờ chỉ là ước tính, không phải thời gian chính xác.",
    })
