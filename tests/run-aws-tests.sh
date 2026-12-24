#!/usr/bin/env bash
# =====================================================================
# Week 3 - Kiểm thử REST API, Lambda Authorizer (Bearer token), accessCode,
# Atomic Counter, SNS, CloudWatch trên AWS CloudShell sau deploy.sh:
#   export STAFF_USERNAME="staff"
#   export STAFF_PASSWORD="mat-khau-nhan-vien-da-deploy"   # KHÔNG ghi vào Git
#   bash tests/run-aws-tests.sh 2>&1 | tee test_output_w3_$(date +%Y%m%d_%H%M).txt
# Lưu ý: KHÔNG in mật khẩu hay Bearer token ra stdout/file log.
# =====================================================================
set -uo pipefail
export AWS_DEFAULT_REGION="${REGION:-us-east-1}"
STACK_NAME="${STACK_NAME:-pqs-week2}"
STAFF_USERNAME="${STAFF_USERNAME:-staff}"
STAFF_PASSWORD="${STAFF_PASSWORD:-}"

out() { aws cloudformation describe-stacks --stack-name "$STACK_NAME" \
        --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
API=$(out RestApiUrl)
TOPIC_ARN=$(out TopicArn)
CONC_QUEUE="${CONC_QUEUE:-tai-mui-hong}"
CONC_N="${CONC_N:-20}"      # tổng số request lấy số đồng thời
CONC_P="${CONC_P:-10}"      # số request chạy song song (Learner Lab: Lambda tối đa 10 đồng thời)

line() { echo; echo "=================== $* ==================="; }
req() {  # req METHOD PATH [BODY] (route người bệnh - không gửi Authorization)
  echo "> $1 $2 ${3:-}"
  curl -s -w '\n< HTTP %{http_code}\n' -X "$1" ${3:+-H 'Content-Type: application/json' -d "$3"} "$API$2"
}
staff_req() {  # staff_req METHOD PATH [BODY] (route nhân viên - có Bearer token)
  echo "> [STAFF] $1 $2 ${3:-}"
  curl -s -w '\n< HTTP %{http_code}\n' -X "$1" -H "Authorization: Bearer $STAFF_TOKEN" ${3:+-H 'Content-Type: application/json' -d "$3"} "$API$2"
}

line "THOI GIAN / ACCOUNT"
echo "Viet Nam: $(TZ=Asia/Ho_Chi_Minh date '+%Y-%m-%d %H:%M:%S')  API: $API"
aws sts get-caller-identity --query Account --output text

line "W3-LOGIN - Dang nhap nhan vien (sai -> 401, dung -> 200 lay Bearer token)"
req POST /staff/login "{\"username\":\"$STAFF_USERNAME\",\"password\":\"sai-mat-khau\"}"

STAFF_TOKEN=""
if [ -n "$STAFF_PASSWORD" ]; then
  LOGIN_RESP=$(curl -s -w '\n%{http_code}' -X POST -H 'Content-Type: application/json' \
    -d "{\"username\":\"$STAFF_USERNAME\",\"password\":\"$STAFF_PASSWORD\"}" "$API/staff/login")
  LOGIN_CODE=$(echo "$LOGIN_RESP" | tail -n1)
  LOGIN_BODY=$(echo "$LOGIN_RESP" | sed '$d')
  echo "> POST /staff/login (tai khoan dung, khong in mat khau/token)"
  echo "< HTTP $LOGIN_CODE"
  STAFF_TOKEN=$(python3 -c "import json,sys; print(json.loads(sys.stdin.read()).get('token',''))" <<< "$LOGIN_BODY" 2>/dev/null || true)
  [ -n "$STAFF_TOKEN" ] && echo "Da nhan Bearer token thanh cong (an gia tri)." || echo "LOI: khong lay duoc Bearer token."
else
  echo "BO QUA dang nhap dung: chua dat bien moi truong STAFF_PASSWORD."
fi

line "W3-AUTH - Kiem tra phan quyen: route nhan vien KHONG co token phai tra 401/403"
req POST /queues/noi-tong-quat/call-next '{"action":"complete"}'
req PATCH /queues/noi-tong-quat '{"isOpen":true}'
req GET /queues/noi-tong-quat/statistics
req GET "/queues/noi-tong-quat/tickets?limit=5"

line "TC05 - REST: lay so (POST /queues/noi-tong-quat/tickets) + kiem tra accessCode"
T_RESP=$(curl -s -w '\n%{http_code}' -X POST -H 'Content-Type: application/json' -d '{"notify":true}' "$API/queues/noi-tong-quat/tickets")
T_CODE=$(echo "$T_RESP" | tail -n1)
T_BODY=$(echo "$T_RESP" | sed '$d')
echo "$T_BODY"
echo "< HTTP $T_CODE"
NEW_TID=$(python3 -c "import json,sys; print(json.loads(sys.stdin.read()).get('ticketId',''))" <<< "$T_BODY" 2>/dev/null || true)
NEW_VCODE=$(python3 -c "import json,sys; print(json.loads(sys.stdin.read()).get('accessCode',''))" <<< "$T_BODY" 2>/dev/null || true)
if [ -n "$NEW_TID" ] && [ -n "$NEW_VCODE" ]; then
  echo "-- Tra cuu phieu moi THIEU ma xac minh (mong doi 403):"
  req GET "/tickets/$NEW_TID"
  echo "-- Tra cuu phieu moi DUNG ma xac minh (mong doi 200):"
  req GET "/tickets/$NEW_TID?code=$NEW_VCODE"
fi

line "TC05b - Retry cung requestId -> tra lai phieu cu (duplicate=true)"
RID="test-$(date +%s)"
req POST /queues/noi-tong-quat/tickets "{\"requestId\":\"$RID\"}"
req POST /queues/noi-tong-quat/tickets "{\"requestId\":\"$RID\"}"

line "TC06 - REST: danh sach phong kham + hang doi (cong khai)"
req GET /queues
req GET /queues/noi-tong-quat

line "TC06b - Route nhan vien CO Bearer token (/statistics, /tickets)"
staff_req GET /queues/noi-tong-quat/statistics
staff_req GET "/queues/noi-tong-quat/tickets?limit=5"

line "TC04b - Du lieu khong hop le (mong doi 400/404)"
req POST /queues/KHONG-HOP-LE/tickets '{}'
req POST /queues/khong-ton-tai/tickets '{}'
req POST /queues/nhi/tickets '{not json'
req GET /tickets/abc
staff_req POST /queues/nhi/call-next '{"action":"xoa"}'
staff_req GET "/queues/noi-tong-quat/tickets?status=SAI"
staff_req GET "/queues/noi-tong-quat/tickets?limit=999"

line "TC08a - Goi so tiep theo co Bearer token (POST /queues/noi-tong-quat/call-next)"
staff_req POST /queues/noi-tong-quat/call-next '{"action":"complete"}'

line "TC03 - ATOMIC COUNTER: $CONC_N request lay so dong thoi ($CONC_P song song) vao $CONC_QUEUE"
TMP=$(mktemp -d)
seq "$CONC_N" | xargs -P "$CONC_P" -I@ sh -c \
  "curl -s -o $TMP/@.json -w '%{http_code}\n' -X POST -H 'Content-Type: application/json' -d '{}' '$API/queues/$CONC_QUEUE/tickets' > $TMP/@.code"
OK=$(grep -l '^201$' "$TMP"/*.code | wc -l)
echo "HTTP 201: $OK / $CONC_N   (cac ma khac: $(cat "$TMP"/*.code | grep -v '^201$' | sort | uniq -c | tr '\n' ' '))"
grep -h -o '"ticketNumber": [0-9]*' "$TMP"/*.json | awk '{print $2}' | sort -n > "$TMP/numbers.txt"
echo "So da cap: $(tr '\n' ' ' < "$TMP/numbers.txt")"
DUP=$(uniq -d "$TMP/numbers.txt" | wc -l)
echo "So bi trung: $DUP"
[ "$DUP" -eq 0 ] && [ "$OK" -gt 0 ] && echo "KET QUA TC03: PASS (khong trung so)" || echo "KET QUA TC03: FAIL"
rm -rf "$TMP"

line "W3-SNS - Kiem tra SNS subscription"
aws sns list-subscriptions-by-topic --topic-arn "$TOPIC_ARN" \
  --query 'Subscriptions[].{Protocol:Protocol,Status:SubscriptionArn}' --output table

line "W3-CW - Kiem tra CloudWatch Alarms va Dashboard"
aws cloudwatch describe-alarms --alarm-name-prefix pqs- \
  --query 'MetricAlarms[].{Alarm:AlarmName,State:StateValue,Metric:MetricName}' --output table
aws cloudwatch list-dashboards --dashboard-name-prefix pqs- \
  --query 'DashboardEntries[].DashboardName' --output table

line "XONG - $(TZ=Asia/Ho_Chi_Minh date '+%Y-%m-%d %H:%M:%S') (gio VN)"
