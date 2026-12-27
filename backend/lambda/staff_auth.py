"""pqs-StaffAuthorizer – Đăng nhập nhân viên (POST /staff/login) & API Gateway Lambda Authorizer.

Kiến trúc gọn nhẹ cho AWS Academy Learner Lab (dùng LabRole, không tạo IAM Role/User,
không cần Cognito User Pool hay thư viện ngoài):
- POST /staff/login: kiểm tra username/password (lấy từ biến môi trường của Lambda,
  truyền qua tham số CloudFormation NoEcho=true, không lưu mật khẩu thật trong Git).
  Nếu đúng -> cấp token ký HMAC-SHA256 có hạn dùng (mặc định 8 giờ).
- Lambda Authorizer (type=TOKEN, header Authorization: Bearer <token>):
  API Gateway gọi function này TRƯỚC khi chuyển request tới các Lambda quản lý
  (call-next, PATCH /queues/{id}, statistics, danh sách phiếu).
  Token hợp lệ -> Allow; thiếu/sai/hết hạn -> Deny (hoặc Unauthorized 401).
"""
import base64
import hashlib
import hmac
import json
import os
import time

import common

STAFF_USERNAME = os.environ.get("STAFF_USERNAME", "staff")
STAFF_PASSWORD = os.environ.get("STAFF_PASSWORD", "")
AUTH_SECRET = os.environ.get("AUTH_SECRET", "")
TOKEN_TTL_SECONDS = int(os.environ.get("TOKEN_TTL_SECONDS", str(8 * 3600)))


def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def _signing_key() -> bytes:
    # Dùng AUTH_SECRET riêng; nếu chưa đặt thì suy ra từ STAFF_PASSWORD (vẫn không hardcode bí mật)
    secret = AUTH_SECRET or STAFF_PASSWORD
    if not secret:
        raise RuntimeError("AUTH_SECRET/STAFF_PASSWORD chưa được cấu hình")
    return secret.encode("utf-8")


def issue_token(username: str, ttl: int = TOKEN_TTL_SECONDS) -> tuple[str, int]:
    """Tạo token dạng <payload_b64>.<sig_b64> ký bằng HMAC-SHA256."""
    exp = int(time.time()) + ttl
    payload = _b64_encode(json.dumps({"sub": username, "role": "staff", "exp": exp}, separators=(",", ":")).encode("utf-8"))
    sig = _b64_encode(hmac.new(_signing_key(), payload.encode("ascii"), hashlib.sha256).digest())
    return f"{payload}.{sig}", exp


def verify_token(token: str):
    """Xác minh chữ ký và hạn dùng của token. Hợp lệ -> payload dict, sai -> None."""
    if not token or "." not in token:
        return None
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    parts = token.split(".")
    if len(parts) != 2:
        return None
    payload_b64, sig_b64 = parts
    try:
        expected = _b64_encode(hmac.new(_signing_key(), payload_b64.encode("ascii"), hashlib.sha256).digest())
        if not hmac.compare_digest(sig_b64, expected):
            return None
        payload = json.loads(_b64_decode(payload_b64).decode("utf-8"))
        if payload.get("role") != "staff" or int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def _policy(principal_id: str, effect: str, method_arn: str, context: dict | None = None):
    # Cấp quyền trên toàn bộ stage của REST API hiện tại (arn:aws:execute-api:region:acct:apiId/stage/*)
    parts = method_arn.split("/")
    resource = "/".join(parts[:2]) + "/*" if len(parts) >= 2 else method_arn
    doc = {
        "principalId": principal_id,
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [{"Action": "execute-api:Invoke", "Effect": effect, "Resource": resource}],
        },
    }
    if context:
        doc["context"] = context
    return doc


def login_handler(event, context):
    """POST /staff/login – xác thực tài khoản nhân viên, trả Bearer token."""
    if not STAFF_PASSWORD:
        common.log("ERROR", "STAFF_AUTH_NOT_CONFIGURED")
        return common.error(500, "Hệ thống chưa cấu hình mật khẩu nhân viên")
    try:
        body = common.parse_body(event)
    except ValueError:
        return common.error(400, "Body phải là JSON hợp lệ")

    username = body.get("username")
    password = body.get("password")
    if not isinstance(username, str) or not isinstance(password, str) or not username.strip() or not password:
        return common.error(400, "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu")

    ok_user = hmac.compare_digest(username.strip().encode("utf-8"), STAFF_USERNAME.encode("utf-8"))
    ok_pass = hmac.compare_digest(password.encode("utf-8"), STAFF_PASSWORD.encode("utf-8"))
    if not (ok_user and ok_pass):
        common.log("WARN", "STAFF_LOGIN_FAILED", username=username.strip()[:40])
        return common.error(401, "Tên đăng nhập hoặc mật khẩu không đúng")

    token, exp = issue_token(STAFF_USERNAME)
    common.log("INFO", "STAFF_LOGIN_OK", username=STAFF_USERNAME)
    return common.response(200, {
        "token": token,
        "tokenType": "Bearer",
        "username": STAFF_USERNAME,
        "role": "staff",
        "expiresAt": exp,
    })


def authorizer_handler(event, context):
    """API Gateway TOKEN Authorizer (header Authorization: Bearer <token>)."""
    method_arn = event.get("methodArn", "*")
    raw_token = event.get("authorizationToken") or ""
    payload = verify_token(raw_token)
    if not payload:
        common.log("WARN", "STAFF_AUTH_DENIED", methodArn=method_arn)
        return _policy("unauthorized", "Deny", method_arn)
    return _policy(payload["sub"], "Allow", method_arn, {"username": payload["sub"], "role": "staff"})


def handler(event, context):
    """Điểm vào dùng chung: phân biệt event của Authorizer (có authorizationToken/methodArn) và POST /staff/login."""
    common.set_request_id(context)
    if "authorizationToken" in event or (event.get("type") == "TOKEN" and "methodArn" in event):
        return authorizer_handler(event, context)
    return login_handler(event, context)
