"""Kiểm thử logic Lambda trên máy cá nhân bằng moto (giả lập DynamoDB/SNS trong bộ nhớ).

Chỉ để kiểm tra logic code trước khi deploy, KHÔNG thay thế kiểm thử thật trên AWS
(xem tests/test-cases.md). Không cần tài khoản AWS.

Chạy:
    pip install "moto[dynamodb,sns]" boto3
    python -m unittest tests/test_lambda_local.py -v
"""
import json
import os
import sys
import unittest

os.environ.update({
    "AWS_DEFAULT_REGION": "us-east-1",
    "AWS_ACCESS_KEY_ID": "testing",          # khóa giả cho moto, không phải khóa thật
    "AWS_SECRET_ACCESS_KEY": "testing",
    "QUEUES_TABLE": "pqs-Queues",
    "TICKETS_TABLE": "pqs-Tickets",
    "CONNECTIONS_TABLE": "pqs-Connections",
})
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend", "lambda"))

import boto3  # noqa: E402
from moto import mock_aws  # noqa: E402


def api_event(resource, path_params=None, body=None):
    return {"resource": resource, "pathParameters": path_params,
            "body": json.dumps(body) if body is not None else None}


def call(fn, *args, **kw):
    r = fn(api_event(*args, **kw), None)
    return r["statusCode"], json.loads(r["body"])


class LambdaLogicTest(unittest.TestCase):
    def setUp(self):
        self.mock = mock_aws()
        self.mock.start()
        ddb = boto3.client("dynamodb")
        ddb.create_table(TableName="pqs-Queues", BillingMode="PAY_PER_REQUEST",
                         AttributeDefinitions=[{"AttributeName": "queueId", "AttributeType": "S"}],
                         KeySchema=[{"AttributeName": "queueId", "KeyType": "HASH"}])
        ddb.create_table(TableName="pqs-Tickets", BillingMode="PAY_PER_REQUEST",
                         AttributeDefinitions=[{"AttributeName": "queueId", "AttributeType": "S"},
                                               {"AttributeName": "ticketNumber", "AttributeType": "N"}],
                         KeySchema=[{"AttributeName": "queueId", "KeyType": "HASH"},
                                    {"AttributeName": "ticketNumber", "KeyType": "RANGE"}])
        ddb.create_table(TableName="pqs-Connections", BillingMode="PAY_PER_REQUEST",
                         AttributeDefinitions=[{"AttributeName": "connectionId", "AttributeType": "S"},
                                               {"AttributeName": "queueId", "AttributeType": "S"}],
                         KeySchema=[{"AttributeName": "connectionId", "KeyType": "HASH"}],
                         GlobalSecondaryIndexes=[{"IndexName": "queueId-index",
                                                  "KeySchema": [{"AttributeName": "queueId", "KeyType": "HASH"}],
                                                  "Projection": {"ProjectionType": "ALL"}}])
        # Dùng đúng file dữ liệu mẫu sẽ nạp lên AWS
        path = os.path.join(os.path.dirname(__file__), "..", "database", "sample-data.json")
        with open(path, encoding="utf-8") as f:
            ddb.batch_write_item(RequestItems=json.load(f))

        self.topic = boto3.client("sns").create_topic(Name="pqs-notify")["TopicArn"]
        for name in [m for m in sys.modules if m in ("common", "create_ticket", "get_queue", "get_ticket",
                                                       "call_next", "ws_connect", "ws_disconnect", "staff_auth")]:
            del sys.modules[name]          # import lại để boto3 trỏ vào moto
        os.environ["TOPIC_ARN"] = self.topic
        os.environ["WS_ENDPOINT"] = ""
        os.environ["STAFF_USERNAME"] = "staff"
        os.environ["STAFF_PASSWORD"] = "TestPass123!"
        os.environ["AUTH_SECRET"] = "unit-test-secret"
        import call_next, create_ticket, get_queue, get_ticket, staff_auth, ws_connect, ws_disconnect
        self.ct, self.gq, self.gt, self.cn = create_ticket, get_queue, get_ticket, call_next
        self.wc, self.wd, self.sa = ws_connect, ws_disconnect, staff_auth

    def tearDown(self):
        self.mock.stop()

    def take(self, queue="noi-tong-quat", **body):
        return call(self.ct.handler, "/queues/{queueId}/tickets", {"queueId": queue}, body)

    def test_list_queues(self):
        status, body = call(self.gq.handler, "/queues")
        self.assertEqual(status, 200)
        self.assertEqual([q["queueId"] for q in body["queues"]], ["noi-tong-quat", "nhi", "tai-mui-hong"])

    def test_counter_unique_and_wait_estimate(self):
        numbers = []
        for i in range(5):
            status, body = self.take()
            self.assertEqual(status, 201)
            numbers.append(body["ticketNumber"])
            self.assertEqual(body["peopleAhead"], i)
            self.assertEqual(body["estimatedWaitMinutes"], i * 10)   # Nội tổng quát: 10 phút/lượt (giả lập)
        self.assertEqual(numbers, [1, 2, 3, 4, 5])
        self.assertEqual(body["displayNumber"], "NTQ-005")
        # Mỗi phòng khám có bộ đếm riêng
        status, body = self.take("nhi")
        self.assertEqual(body["ticketNumber"], 1)

    def test_retry_same_request_id_returns_same_ticket(self):
        s1, b1 = self.take(requestId="abc12345-retry")
        s2, b2 = self.take(requestId="abc12345-retry")
        self.assertEqual((s1, s2), (201, 200))
        self.assertEqual(b1["ticketId"], b2["ticketId"])
        self.assertTrue(b2["duplicate"])
        _, q = call(self.gq.handler, "/queues/{queueId}", {"queueId": "noi-tong-quat"})
        self.assertEqual(q["lastIssued"], 1)   # không tăng bộ đếm khi retry

    def test_invalid_input(self):
        self.assertEqual(self.take("KHONG HOP LE")[0], 400)
        self.assertEqual(self.take("khong-ton-tai")[0], 404)
        self.assertEqual(self.take(notify="yes")[0], 400)
        r = self.ct.handler({"pathParameters": {"queueId": "nhi"}, "body": "{not json"}, None)
        self.assertEqual(r["statusCode"], 400)
        self.assertEqual(call(self.gt.handler, "/tickets/{ticketId}", {"ticketId": "abc"})[0], 400)
        self.assertEqual(call(self.gt.handler, "/tickets/{ticketId}", {"ticketId": "nhi-99"})[0], 404)
        self.assertEqual(call(self.cn.handler, "/queues/{queueId}/call-next", {"queueId": "nhi"},
                              {"action": "xoa"})[0], 400)

    def get_t(self, tid, code=None):
        qs = {"code": code} if code is not None else None
        return call_qs(self.gt.handler, "/tickets/{ticketId}", {"ticketId": tid}, qs)

    def test_call_next_flow(self):
        codes = {}
        for _ in range(4):
            _, b = self.take()
            codes[b["ticketId"]] = b["accessCode"]
        cn = lambda body=None: call(self.cn.handler, "/queues/{queueId}/call-next",
                                    {"queueId": "noi-tong-quat"}, body or {})
        status, body = cn()
        self.assertEqual((status, body["called"]["ticketNumber"]), (200, 1))
        self.assertEqual(body["queue"]["waitingCount"], 3)
        status, body = cn({"action": "skip"})      # số 1 vắng mặt -> SKIPPED, gọi số 2
        self.assertEqual(body["called"]["ticketNumber"], 2)
        self.assertEqual(body["previous"]["status"], "SKIPPED")

        _, t = self.get_t("noi-tong-quat-4", codes["noi-tong-quat-4"])
        self.assertEqual((t["status"], t["peopleAhead"], t["estimatedWaitMinutes"]), ("WAITING", 1, 10))
        _, t = self.get_t("noi-tong-quat-2", codes["noi-tong-quat-2"])
        self.assertEqual((t["status"], t["estimatedWaitMinutes"]), ("CALLED", 0))

        cn(); cn()
        self.assertEqual(cn()[0], 409)              # hết người chờ
        _, st = call(self.gq.handler, "/queues/{queueId}/statistics", {"queueId": "noi-tong-quat"})
        self.assertEqual(st["byStatus"], {"WAITING": 0, "CALLED": 1, "COMPLETED": 2, "SKIPPED": 1})

    def test_notify_once_when_within_three_turns(self):
        published = []
        self.cn.sns.publish = lambda **kw: published.append(kw["Message"])
        for i in range(6):
            self.take(notify=(i == 4))              # chỉ số 5 đăng ký nhận thông báo
        cn = lambda: call(self.cn.handler, "/queues/{queueId}/call-next", {"queueId": "noi-tong-quat"}, {})
        self.assertEqual(cn()[1]["notified"], [])         # gọi 1: số 5 còn 3 người phía trước
        self.assertEqual(cn()[1]["notified"], ["NTQ-005"])  # gọi 2: số 5 vào nhóm 3 lượt kế tiếp
        self.assertEqual(cn()[1]["notified"], [])         # không báo lần 2
        self.assertEqual(len(published), 1)
        self.assertIn("Nội tổng quát", published[0])

    def test_websocket_connect_disconnect(self):
        ev = {"requestContext": {"connectionId": "conn-1"}, "queryStringParameters": {"queueId": "nhi"}}
        self.assertEqual(self.wc.handler(ev, None)["statusCode"], 200)
        bad = {"requestContext": {"connectionId": "conn-2"}, "queryStringParameters": {"queueId": "x y"}}
        self.assertEqual(self.wc.handler(bad, None)["statusCode"], 400)
        items = boto3.resource("dynamodb").Table("pqs-Connections").scan()["Items"]
        self.assertEqual([i["connectionId"] for i in items], ["conn-1"])
        self.wd.handler(ev, None)
        self.assertEqual(boto3.resource("dynamodb").Table("pqs-Connections").scan()["Items"], [])

    # ------------------------------------------------------------------ Week 3
    def cn_call(self, body=None, queue="noi-tong-quat"):
        return call(self.cn.handler, "/queues/{queueId}/call-next", {"queueId": queue}, body or {})

    def test_w3_sns_failure_unmarks_and_retries(self):
        """SNS lỗi -> không giữ notifiedAt, CallNext vẫn 200; lần gọi sau gửi lại đúng 1 lần."""
        from botocore.exceptions import ClientError
        def fail(**kw):
            raise ClientError({"Error": {"Code": "InternalError", "Message": "giả lập lỗi"}}, "Publish")
        for i in range(6):
            self.take(notify=(i == 4))                      # số 5 đăng ký
        self.cn_call()                                      # gọi 1
        self.cn.sns.publish = fail
        status, body = self.cn_call()                       # gọi 2: số 5 vào 3 lượt, SNS lỗi
        self.assertEqual((status, body["notified"]), (200, []))
        item = boto3.resource("dynamodb").Table("pqs-Tickets").get_item(
            Key={"queueId": "noi-tong-quat", "ticketNumber": 5})["Item"]
        self.assertNotIn("notifiedAt", item)                # đã gỡ dấu
        sent = []
        self.cn.sns.publish = lambda **kw: sent.append(kw)
        self.assertEqual(self.cn_call()[1]["notified"], ["NTQ-005"])   # gọi 3: gửi lại
        self.assertEqual(self.cn_call()[1]["notified"], [])             # không trùng
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0]["MessageAttributes"]["ticketId"]["StringValue"], "noi-tong-quat-5")

    def test_w3_call_next_survives_websocket_error(self):
        """Lỗi WebSocket sau khi đã ghi DynamoDB không được làm API trả 500."""
        _, b1 = self.take(); self.take()
        def boom(*a, **kw):
            raise RuntimeError("giả lập lỗi API Gateway Management")
        self.cn.broadcast = boom
        status, body = self.cn_call()
        self.assertEqual(status, 200)
        self.assertEqual(body["called"]["displayNumber"], "NTQ-001")
        self.assertEqual(body["websocket"]["failed"], -1)
        _, t = self.get_t("noi-tong-quat-1", b1["accessCode"])
        self.assertEqual(t["status"], "CALLED")

    def test_w3_concurrent_call_next_conflict(self):
        """Hai nhân viên bấm cùng lúc: lần thứ 2 đọc trạng thái cũ -> transaction bị hủy -> 409."""
        for _ in range(3):
            self.take()
        common = sys.modules["common"]
        stale = common.get_queue("noi-tong-quat")          # trạng thái trước khi người 1 gọi
        self.assertEqual(self.cn_call()[0], 200)            # người 1 gọi NTQ-001
        real = common.get_queue
        common.get_queue = lambda qid: stale                 # người 2 vẫn thấy currentNumber = 0
        try:
            status, body = self.cn_call()
        finally:
            common.get_queue = real
        self.assertEqual(status, 409)
        _, q = call(self.gq.handler, "/queues/{queueId}", {"queueId": "noi-tong-quat"})
        self.assertEqual((q["currentNumber"], q["waitingCount"]), (1, 2))   # không gọi trùng/nhảy số

    def test_w3_ticket_list_api(self):
        for _ in range(5):
            self.take()
        self.cn_call()
        lst = lambda qs=None, q="noi-tong-quat": call_qs(self.gq.handler, "/queues/{queueId}/tickets", {"queueId": q}, qs)
        status, body = lst()
        self.assertEqual(status, 200)
        self.assertEqual([t["ticketNumber"] for t in body["tickets"]], [5, 4, 3, 2, 1])   # mới nhất trước
        self.assertEqual(body["tickets"][-1]["status"], "CALLED")
        self.assertEqual([t["ticketNumber"] for t in lst({"status": "WAITING", "limit": "2"})[1]["tickets"]], [5, 4])
        self.assertEqual(lst({"status": "DONE"})[0], 400)
        self.assertEqual(lst({"limit": "0"})[0], 400)
        self.assertEqual(lst({"limit": "abc"})[0], 400)
        self.assertEqual(lst({"limit": "999"})[0], 400)
        self.assertEqual(lst(q="khong-ton-tai")[0], 404)
        self.assertEqual(lst(q="SAI MA")[0], 400)

    def test_w3_cors_headers_and_extra_invalid_input(self):
        r = self.ct.handler(api_event("/queues/{queueId}/tickets", {"queueId": "nhi"}, {}), None)
        self.assertIn("Authorization", r["headers"]["Access-Control-Allow-Headers"])
        self.assertIn("PATCH", r["headers"]["Access-Control-Allow-Methods"])
        self.assertEqual(r["headers"]["Access-Control-Allow-Origin"], "*")
        # body là mảng / null / requestId sai định dạng / action sai kiểu
        self.assertEqual(self.ct.handler({"pathParameters": {"queueId": "nhi"}, "body": "[1,2]"}, None)["statusCode"], 400)
        self.assertEqual(self.take(requestId="x")[0], 400)
        self.assertEqual(self.take(requestId="<script>alert(1)</script>")[0], 400)
        self.assertEqual(self.cn_call({"action": 1})[0], 400)
        self.assertEqual(self.cn_call({"action": ["skip"]})[0], 400)   # trước Week 3: 500
        self.assertEqual(self.cn_call(queue="khong-ton-tai")[0], 404)
        self.assertEqual(call(self.gt.handler, "/tickets/{ticketId}", {"ticketId": "nhi-1234567"})[0], 400)
        self.assertEqual(call(self.gq.handler, "/queues/{queueId}/statistics", {"queueId": "khong-ton-tai"})[0], 404)

    def test_w3_recall_finish_and_toggle_queue_open(self):
        """Gọi lại (recall), Hoàn thành riêng (finish), Tạm dừng / mở lại nhận số (PATCH isOpen)."""
        # Chưa gọi số nào -> recall và finish đều 409
        self.assertEqual(self.cn_call({"action": "recall"})[0], 409)
        self.assertEqual(self.cn_call({"action": "finish"})[0], 409)

        _, b1 = self.take()                                 # NTQ-001
        self.assertEqual(self.cn_call()[0], 200)            # gọi NTQ-001 (hết người chờ)

        # Gọi lại NTQ-001 -> 200, giữ status CALLED
        s, b = self.cn_call({"action": "recall"})
        self.assertEqual((s, b["recalled"], b["called"]["displayNumber"]), (200, True, "NTQ-001"))
        _, t = self.get_t("noi-tong-quat-1", b1["accessCode"])
        self.assertEqual(t["status"], "CALLED")

        # Hoàn thành riêng NTQ-001 (khi không còn người chờ) -> 200, status COMPLETED
        s, b = self.cn_call({"action": "finish"})
        self.assertEqual((s, b["finished"]["status"]), (200, "COMPLETED"))
        _, t = self.get_t("noi-tong-quat-1", b1["accessCode"])
        self.assertEqual(t["status"], "COMPLETED")
        # Đã hoàn thành rồi -> recall/finish lại phải 409
        self.assertEqual(self.cn_call({"action": "recall"})[0], 409)
        self.assertEqual(self.cn_call({"action": "finish"})[0], 409)

        # Tạm dừng nhận số (PATCH /queues/{queueId} {"isOpen": false}) -> lấy số bị 409
        patch = lambda body, q="noi-tong-quat": self.cn.handler(
            {"httpMethod": "PATCH", "resource": "/queues/{queueId}",
             "pathParameters": {"queueId": q}, "body": json.dumps(body)}, None)
        r = patch({"isOpen": False})
        self.assertEqual((r["statusCode"], json.loads(r["body"])["isOpen"]), (200, False))
        self.assertEqual(self.take()[0], 409)               # đang tạm dừng -> từ chối cấp số

        # Mở lại -> lấy số thành công 201
        r = patch({"isOpen": True})
        self.assertEqual((r["statusCode"], json.loads(r["body"])["isOpen"]), (200, True))
        self.assertEqual(self.take()[0], 201)

        # Dữ liệu sai cho PATCH -> 400 / 404
        self.assertEqual(patch({"isOpen": "no"})["statusCode"], 400)
        self.assertEqual(patch({"isOpen": False}, q="khong-ton-tai")["statusCode"], 404)

    def test_w3_recall_skipped_within_10_turns(self):
        """Gọi lại phiếu SKIPPED khi trễ <= 10 lượt -> 200; trễ > 10 lượt -> 409; sau đó gọi tiếp vẫn đúng số chờ."""
        codes = {}
        for _ in range(14):
            _, b = self.take()
            codes[b["ticketId"]] = b["accessCode"]

        # Gọi 1, bỏ qua 1 (gọi 2), bỏ qua 2 (gọi 3), sau đó gọi tiếp tới 12
        self.assertEqual(self.cn_call()[0], 200)                   # gọi 1
        self.assertEqual(self.cn_call({"action": "skip"})[0], 200) # 1 -> SKIPPED, gọi 2
        self.assertEqual(self.cn_call({"action": "skip"})[0], 200) # 2 -> SKIPPED, gọi 3
        for _ in range(9):
            self.assertEqual(self.cn_call()[0], 200)               # gọi 4..12 (current = 12, maxCalled = 12)

        # Phiếu 1 trễ 12 - 1 = 11 lượt (> 10) -> từ chối 409
        s1, _ = self.cn_call({"action": "recall-skipped", "ticketNumber": 1})
        self.assertEqual(s1, 409)

        # Phiếu 2 trễ 12 - 2 = 10 lượt (<= 10) -> cho phép gọi lại (200), phiếu 12 -> COMPLETED, phiếu 2 -> CALLED
        s2, b2 = self.cn_call({"action": "recall-skipped", "ticketNumber": 2})
        self.assertEqual((s2, b2["recalledSkipped"], b2["lateTurns"]), (200, True, 10))
        self.assertEqual(b2["called"]["displayNumber"], "NTQ-002")
        self.assertEqual(b2["previous"], {"ticketNumber": 12, "status": "COMPLETED"})
        self.assertEqual(b2["queue"]["maxCalledNumber"], 12)
        _, t2 = self.get_t("noi-tong-quat-2", codes["noi-tong-quat-2"])
        self.assertEqual(t2["status"], "CALLED")

        # Trong lúc đang phục vụ lại số 2 (current=2, nhưng maxCalled=12), phiếu 1 vẫn trễ 11 lượt -> vẫn 409
        self.assertEqual(self.cn_call({"action": "recall-skipped", "ticketNumber": 1})[0], 409)

        # Gọi tiếp sau khi xong số 2 -> nhảy đúng sang số 13 đang WAITING (không gọi lại 3..12)
        s_next, b_next = self.cn_call()
        self.assertEqual((s_next, b_next["called"]["ticketNumber"]), (200, 13))

        # Validation: phiếu không phải SKIPPED -> 409; ticketNumber sai -> 400; không tồn tại -> 404
        self.assertEqual(self.cn_call({"action": "recall-skipped", "ticketNumber": 3})[0], 409)
        self.assertEqual(self.cn_call({"action": "recall-skipped", "ticketNumber": 0})[0], 400)
        self.assertEqual(self.cn_call({"action": "recall-skipped", "ticketNumber": True})[0], 400)
        self.assertEqual(self.cn_call({"action": "recall-skipped", "ticketNumber": 999})[0], 404)

    def test_w3_sms_phone_validation_and_modes(self):
        """Kiểm tra SĐT Việt Nam (+84 / 0), chế độ test (TEST_MODE_NOT_SENT) và chế độ live (SENT / FAILED)."""
        from botocore.exceptions import ClientError

        # 1. SĐT không hợp lệ -> 400
        for bad in ("12345", "0123456789", "+12025550123", "abc", 912345678):
            self.assertEqual(self.take(phoneNumber=bad)[0], 400)

        # 2. Chuẩn hóa SĐT Việt Nam (0912 345 678 -> +84912345678), lưu DynamoDB với smsStatus=PENDING
        for i in range(4):
            self.take()                                     # NTQ-001..004
        s, b = self.take(phoneNumber="0912 345 678")        # NTQ-005
        self.assertEqual((s, b["phoneMasked"], b["smsStatus"]), (201, "+84912***678", "PENDING"))
        item = boto3.resource("dynamodb").Table("pqs-Tickets").get_item(
            Key={"queueId": "noi-tong-quat", "ticketNumber": 5})["Item"]
        self.assertEqual(item["phoneNumber"], "+84912345678")

        # 3. Chế độ test (mặc định trên Learner Lab): KHÔNG giả lập SENT -> ghi TEST_MODE_NOT_SENT + preview
        self.cn.SMS_MODE = "test"
        self.cn_call()                                      # gọi 1 -> số 5 còn 4 lượt (chưa kích hoạt)
        s, b = self.cn_call()                               # gọi 2 -> số 5 còn 3 lượt -> kích hoạt
        self.assertEqual(s, 200)
        self.assertEqual(len(b["sms"]), 1)
        self.assertEqual(b["sms"][0]["status"], "TEST_MODE_NOT_SENT")
        self.assertIn("NTQ-005", b["sms"][0]["preview"])
        self.assertIn("3 lượt nữa", b["sms"][0]["preview"])
        # Gọi tiếp -> không gửi trùng SMS cho NTQ-005
        self.assertEqual(self.cn_call()[1]["sms"], [])

        # 4. Chế độ live thành công: gọi sns.publish(PhoneNumber=...) thật -> ghi SENT + MessageId
        s, _ = self.take(phoneNumber="+84987654321")        # NTQ-006
        self.assertEqual(s, 201)
        sent_sms = []
        self.cn.SMS_MODE = "live"
        self.cn.sns.publish = lambda **kw: (sent_sms.append(kw) or {"MessageId": "msg-123"}) if "PhoneNumber" in kw else {"MessageId": "email-1"}
        s, b = self.cn_call()                               # gọi 4 -> NTQ-006 còn 2 lượt
        self.assertEqual((s, len(sent_sms)), (200, 1))
        self.assertEqual(sent_sms[0]["PhoneNumber"], "+84987654321")
        self.assertEqual(b["sms"][0]["status"], "SENT")
        self.assertEqual(b["sms"][0]["messageId"], "msg-123")

        # 5. Chế độ live bị AWS Learner Lab từ chối -> ghi FAILED + smsError, KHÔNG giả lập SENT, CallNext vẫn 200
        s, b7 = self.take(phoneNumber="0381112222")         # NTQ-007
        self.assertEqual(s, 201)
        def deny_sms(**kw):
            if "PhoneNumber" in kw:
                raise ClientError({"Error": {"Code": "AuthorizationError", "Message": "sms-voice denied"}}, "Publish")
            return {"MessageId": "email-2"}
        self.cn.sns.publish = deny_sms
        s, b = self.cn_call()                               # gọi 5 -> NTQ-007 còn 2 lượt
        self.assertEqual(s, 200)
        self.assertEqual(b["sms"][0]["status"], "FAILED")
        self.assertIn("AuthorizationError", b["sms"][0]["error"])
        _, t7 = self.get_t("noi-tong-quat-7", b7["accessCode"])
        self.assertEqual(t7["smsStatus"], "FAILED")
        self.assertIn("AuthorizationError", t7["smsError"])

    def test_w3_email_sns_filter_policy(self):
        """Nhập email trên Kiosk -> đăng ký SNS Subscription với FilterPolicy theo đúng ticketId."""
        self.assertEqual(self.take(email="khong-phai-email")[0], 400)
        subs = []
        self.ct.sns.subscribe = lambda **kw: subs.append(kw) or {"SubscriptionArn": "pending confirmation"}
        s, b = self.take(email="TestUser@Gmail.com")
        self.assertEqual((s, b["emailMasked"], b["emailStatus"]), (201, "te***@gmail.com", "PENDING_CONFIRMATION"))
        self.assertEqual(len(subs), 1)
        self.assertEqual(subs[0]["Protocol"], "email")
        self.assertEqual(subs[0]["Endpoint"], "testuser@gmail.com")
        self.assertEqual(json.loads(subs[0]["Attributes"]["FilterPolicy"]), {"ticketId": ["noi-tong-quat-1"]})

        # Nếu sns.subscribe lỗi -> phiếu vẫn cấp 201, emailStatus = SUBSCRIBE_FAILED
        def fail_sub(**kw):
            raise RuntimeError("SNS subscribe denied")
        self.ct.sns.subscribe = fail_sub
        s2, b2 = self.take(email="user2@example.com")
        self.assertEqual((s2, b2["emailStatus"]), (201, "SUBSCRIBE_FAILED"))

        # Dùng lại cùng 1 Gmail đã confirm trước đó -> tự gộp ticketId vào FilterPolicy, trả CONFIRMED
        from botocore.exceptions import ClientError
        sub_arn = "arn:aws:sns:us-east-1:040942503357:pqs-notify:sub-123"
        updated_policies = []

        def dup_sub(**kw):
            raise ClientError(
                {"Error": {"Code": "InvalidParameter", "Message": "Invalid parameter: Attributes Reason: Subscription already exists with different attributes"}},
                "Subscribe",
            )
        self.ct.sns.subscribe = dup_sub
        self.ct.sns.list_subscriptions_by_topic = lambda **kw: {
            "Subscriptions": [{"Protocol": "email", "Endpoint": "testuser@gmail.com", "SubscriptionArn": sub_arn}]
        }
        self.ct.sns.get_subscription_attributes = lambda **kw: {
            "Attributes": {"FilterPolicy": json.dumps({"ticketId": ["noi-tong-quat-1"]})}
        }
        self.ct.sns.set_subscription_attributes = lambda **kw: updated_policies.append(kw)
        s3, b3 = self.take(email="testuser@gmail.com")
        self.assertEqual((s3, b3["emailStatus"]), (201, "CONFIRMED"))
        self.assertEqual(len(updated_policies), 1)
        self.assertEqual(
            json.loads(updated_policies[0]["AttributeValue"]),
            {"ticketId": ["noi-tong-quat-1", "noi-tong-quat-3"]},
        )

    def test_w3_staff_authorizer_and_ticket_access_code(self):
        """Đăng nhập nhân viên, API Gateway Lambda Authorizer và mã xác minh tra cứu phiếu."""
        # 1. Đăng nhập sai / thiếu -> 401 / 400
        self.assertEqual(call(self.sa.handler, "/staff/login", None, {"username": "staff"})[0], 400)
        self.assertEqual(call(self.sa.handler, "/staff/login", None, {"username": "staff", "password": "sai"})[0], 401)

        # 2. Đăng nhập đúng -> 200 + Bearer token
        s, b = call(self.sa.handler, "/staff/login", None, {"username": "staff", "password": "TestPass123!"})
        self.assertEqual((s, b["tokenType"], b["role"]), (200, "Bearer", "staff"))
        token = b["token"]

        # 3. Lambda Authorizer: token hợp lệ -> Allow; thiếu/sai/hết hạn -> Deny
        arn = "arn:aws:execute-api:us-east-1:040942503357:414ygqbd1a/prod/POST/queues/noi-tong-quat/call-next"
        ok = self.sa.handler({"type": "TOKEN", "authorizationToken": f"Bearer {token}", "methodArn": arn}, None)
        self.assertEqual(ok["policyDocument"]["Statement"][0]["Effect"], "Allow")
        self.assertEqual(ok["principalId"], "staff")

        for bad_tok in ("", "Bearer invalid.token", f"Bearer {token}tampered"):
            denied = self.sa.handler({"type": "TOKEN", "authorizationToken": bad_tok, "methodArn": arn}, None)
            self.assertEqual(denied["policyDocument"]["Statement"][0]["Effect"], "Deny")

        expired, _ = self.sa.issue_token("staff", ttl=-10)
        denied_exp = self.sa.handler({"type": "TOKEN", "authorizationToken": f"Bearer {expired}", "methodArn": arn}, None)
        self.assertEqual(denied_exp["policyDocument"]["Statement"][0]["Effect"], "Deny")

        # 4. Mã xác minh tra cứu phiếu (accessCode): thiếu/sai -> 403, đúng -> 200
        _, created = self.take()
        tid, code = created["ticketId"], created["accessCode"]
        self.assertEqual(len(code), 6)
        self.assertEqual(self.get_t(tid)[0], 403)
        self.assertEqual(self.get_t(tid, "WRONG1")[0], 403)
        self.assertEqual(self.get_t(tid, code.lower())[0], 200)

        # 5. Phiếu cũ Week 2 (không có accessCode) vẫn tra cứu được bình thường (200)
        boto3.resource("dynamodb").Table("pqs-Tickets").update_item(
            Key={"queueId": "noi-tong-quat", "ticketNumber": 1},
            UpdateExpression="REMOVE accessCode",
        )
        self.assertEqual(self.get_t(tid)[0], 200)

    def test_w4_ticket_lifecycle_soon_email_and_called(self):
        """Vòng đời phiếu: >3 lượt (WAITING) -> <=3 lượt (nhận Email SNS + peopleAhead<=3) -> tới lượt (CALLED)."""
        published = []
        self.ct.sns.subscribe = lambda **kw: {"SubscriptionArn": "arn:aws:sns:us-east-1:040942503357:pqs-notify:sub-1"}
        self.cn.sns.publish = lambda **kw: published.append(kw) or {"MessageId": "m-1"}

        # Lấy 6 phiếu: phiếu 6 có nhập email (ban đầu có 5 người phía trước -> >3 lượt)
        for _ in range(5):
            self.take()
        s6, b6 = self.take(email="patient6@gmail.com")
        self.assertEqual((s6, b6["emailStatus"], b6["peopleAhead"]), (201, "CONFIRMED", 5))
        tid, code = b6["ticketId"], b6["accessCode"]

        # Gọi số 1 -> phiếu 6 còn 4 người phía trước (>3) -> chưa gửi SNS
        self.assertEqual(self.cn_call()[1]["notified"], [])
        _, t = self.get_t(tid, code)
        self.assertEqual((t["status"], t["peopleAhead"]), ("WAITING", 4))

        # Gọi số 2 -> phiếu 6 còn 3 người phía trước (<=3, Sắp đến lượt) -> vẫn chưa vào top 3 waiting_tickets(limit=3)
        # Gọi số 3 -> phiếu 6 vào top 3 (position=3, peopleAhead=2) -> kích hoạt gửi Email SNS đúng 1 lần!
        self.cn_call()
        _, t_soon3 = self.get_t(tid, code)
        self.assertEqual((t_soon3["status"], t_soon3["peopleAhead"]), ("WAITING", 3))
        r3 = self.cn_call()[1]
        self.assertEqual(r3["notified"], ["NTQ-006"])
        self.assertEqual(len(published), 1)
        self.assertEqual(published[0]["MessageAttributes"]["ticketId"]["StringValue"], tid)
        self.assertIn("NTQ-006", published[0]["Subject"])
        _, t_soon2 = self.get_t(tid, code)
        self.assertEqual((t_soon2["status"], t_soon2["peopleAhead"]), ("WAITING", 2))

        # Gọi tiếp số 4, 5, rồi tới đúng số 6 -> trạng thái chuyển sang CALLED, không gửi trùng email
        self.cn_call(); self.cn_call()
        r6 = self.cn_call()[1]
        self.assertEqual(r6["called"]["displayNumber"], "NTQ-006")
        self.assertEqual(len(published), 1)
        _, t_called = self.get_t(tid, code)
        self.assertEqual((t_called["status"], t_called["peopleAhead"], t_called["estimatedWaitMinutes"]), ("CALLED", 0, 0))


def call_qs(fn, resource, path_params, qs):
    ev = api_event(resource, path_params)
    ev["queryStringParameters"] = qs
    r = fn(ev, None)
    return r["statusCode"], json.loads(r["body"])


if __name__ == "__main__":
    unittest.main()
