"""pqs-WebSocketConnect – route $connect của WebSocket API

Màn hình gọi số kết nối: wss://<api-id>.execute-api.us-east-1.amazonaws.com/prod?queueId=noi-tong-quat
Lưu connectionId + queueId vào bảng Connections để CallNext biết gửi cho màn hình nào.
Trả statusCode khác 200 -> API Gateway từ chối kết nối.
"""
import time

import common

# API Gateway tự đóng WebSocket sau tối đa 2 giờ -> TTL dọn bản ghi còn sót (nếu $disconnect không chạy)
CONNECTION_TTL_SECONDS = 3 * 3600


def handler(event, context):
    common.set_request_id(context)
    cid = event["requestContext"]["connectionId"]
    queue_id = (event.get("queryStringParameters") or {}).get("queueId", "")
    if not common.QUEUE_ID_RE.match(queue_id) or not common.get_queue(queue_id):
        common.log("WARN", "WS_CONNECT_REJECTED", connectionId=cid, queueId=queue_id[:60])
        return {"statusCode": 400, "body": "queueId không hợp lệ"}

    common.connections_table.put_item(Item={
        "connectionId": cid,
        "queueId": queue_id,
        "connectedAt": common.now_iso(),
        "expiresAt": int(time.time()) + CONNECTION_TTL_SECONDS,
    })
    common.log("INFO", "WS_CONNECT", connectionId=cid, queueId=queue_id)
    return {"statusCode": 200, "body": "Connected"}
