"""pqs-GetTicket – GET /tickets/{ticketId}

Xem trạng thái phiếu khám: số thứ tự, trạng thái, số người phía trước, thời gian chờ ước tính.
ticketId có dạng "<queueId>-<số>" (ví dụ noi-tong-quat-12) nên tách ra được khóa của bảng
Tickets (queueId + ticketNumber) -> GetItem trực tiếp, không cần GSI.
"""
import common


def handler(event, context):
    tid = common.path_param(event, "ticketId") or ""
    m = common.TICKET_ID_RE.match(tid)
    if not m:
        return common.error(400, "ticketId không hợp lệ, ví dụ đúng: noi-tong-quat-12")
    queue_id, number = m.group(1), int(m.group(2))

    ticket = common.tickets_table.get_item(Key={"queueId": queue_id, "ticketNumber": number}).get("Item")
    queue = common.get_queue(queue_id) if ticket else None
    if not ticket or not queue:
        return common.error(404, f"Không tìm thấy phiếu '{tid}'")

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
        "note": "Thời gian chờ chỉ là ước tính, không phải thời gian chính xác.",
    })
