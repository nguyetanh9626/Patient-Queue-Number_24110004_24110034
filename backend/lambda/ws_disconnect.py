"""pqs-WebSocketDisconnect – route $disconnect của WebSocket API

Màn hình đóng trang / mất mạng -> xóa connectionId khỏi bảng Connections.
"""
import common


def handler(event, context):
    cid = event["requestContext"]["connectionId"]
    common.connections_table.delete_item(Key={"connectionId": cid})
    print(f"Ngắt kết nối {cid}")
    return {"statusCode": 200, "body": "Disconnected"}
