#!/usr/bin/env bash
# =====================================================================
# Week 2 - Kiểm thử REST API + Atomic Counter trên AWS (chạy trong CloudShell sau deploy.sh)
#   bash tests/run-aws-tests.sh 2>&1 | tee test_output_$(date +%Y%m%d_%H%M).txt
# Mỗi bước in HTTP status + body để đối chiếu với tests/test-cases.md.
# Lưu ý: script tạo thêm phiếu thử nghiệm (dữ liệu giả lập) trong pqs-Tickets.
# =====================================================================
set -uo pipefail
export AWS_DEFAULT_REGION="${REGION:-us-east-1}"
STACK_NAME="${STACK_NAME:-pqs-week2}"
API=$(aws cloudformation describe-stacks --stack-name "$STACK_NAME" \
      --query "Stacks[0].Outputs[?OutputKey=='RestApiUrl'].OutputValue" --output text)
CONC_QUEUE="${CONC_QUEUE:-tai-mui-hong}"
CONC_N="${CONC_N:-20}"      # tổng số request lấy số đồng thời
CONC_P="${CONC_P:-10}"      # số request chạy song song (Learner Lab: Lambda tối đa 10 đồng thời)

line() { echo; echo "=================== $* ==================="; }
req() {  # req METHOD PATH [BODY]
  echo "> $1 $2 ${3:-}"
  curl -s -w '\n< HTTP %{http_code}\n' -X "$1" -H 'Content-Type: application/json' ${3:+-d "$3"} "$API$2"
}

line "THOI GIAN / ACCOUNT"
echo "Viet Nam: $(TZ=Asia/Ho_Chi_Minh date '+%Y-%m-%d %H:%M:%S')  API: $API"
aws sts get-caller-identity --query Account --output text

line "TC05 - REST: lay so (POST /queues/noi-tong-quat/tickets)"
req POST /queues/noi-tong-quat/tickets '{"notify":true}'
line "TC05b - Retry cung requestId -> tra lai phieu cu (duplicate=true)"
RID="test-$(date +%s)"
req POST /queues/noi-tong-quat/tickets "{\"requestId\":\"$RID\"}"
req POST /queues/noi-tong-quat/tickets "{\"requestId\":\"$RID\"}"
line "TC06 - REST: danh sach phong kham + hang doi"
req GET /queues
req GET /queues/noi-tong-quat
line "TC06b - GET /tickets/{ticketId} va /statistics"
req GET /tickets/noi-tong-quat-1
req GET /queues/noi-tong-quat/statistics
line "TC04b - Du lieu khong hop le (mong doi 400/404)"
req POST /queues/KHONG-HOP-LE/tickets
req POST /queues/khong-ton-tai/tickets
req POST /queues/nhi/tickets '{not json'
req GET /tickets/abc
req POST /queues/nhi/call-next '{"action":"xoa"}'
line "TC08a - Goi so tiep theo (POST /queues/noi-tong-quat/call-next)"
req POST /queues/noi-tong-quat/call-next '{"action":"complete"}'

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

line "XONG - $(TZ=Asia/Ho_Chi_Minh date '+%Y-%m-%d %H:%M:%S') (gio VN)"
