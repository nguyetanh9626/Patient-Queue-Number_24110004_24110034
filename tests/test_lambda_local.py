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
                                                       "call_next", "ws_connect", "ws_disconnect")]:
            del sys.modules[name]          # import lại để boto3 trỏ vào moto
        os.environ["TOPIC_ARN"] = self.topic
        os.environ["WS_ENDPOINT"] = ""
        import call_next, create_ticket, get_queue, get_ticket, ws_connect, ws_disconnect
        self.ct, self.gq, self.gt, self.cn = create_ticket, get_queue, get_ticket, call_next
        self.wc, self.wd = ws_connect, ws_disconnect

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

    def test_call_next_flow(self):
        for _ in range(4):
            self.take()
        cn = lambda body=None: call(self.cn.handler, "/queues/{queueId}/call-next",
                                    {"queueId": "noi-tong-quat"}, body or {})
        status, body = cn()
        self.assertEqual((status, body["called"]["ticketNumber"]), (200, 1))
        self.assertEqual(body["queue"]["waitingCount"], 3)
        status, body = cn({"action": "skip"})      # số 1 vắng mặt -> SKIPPED, gọi số 2
        self.assertEqual(body["called"]["ticketNumber"], 2)
        self.assertEqual(body["previous"]["status"], "SKIPPED")

        _, t = call(self.gt.handler, "/tickets/{ticketId}", {"ticketId": "noi-tong-quat-4"})
        self.assertEqual((t["status"], t["peopleAhead"], t["estimatedWaitMinutes"]), ("WAITING", 1, 10))
        _, t = call(self.gt.handler, "/tickets/{ticketId}", {"ticketId": "noi-tong-quat-2"})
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


if __name__ == "__main__":
    unittest.main()
