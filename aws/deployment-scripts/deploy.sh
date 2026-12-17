#!/usr/bin/env bash
# =====================================================================
# Week 2 - Triển khai Patient Queue System lên AWS Learner Lab
# Chạy trong AWS CloudShell, tại THƯ MỤC GỐC của repository:
#
#   git clone https://github.com/nguyetanh9626/Patient-Queue-Number_24110004_24110034.git
#   cd Patient-Queue-Number_24110004_24110034
#   export NOTIFY_EMAIL="email-thu-nghiem@example.com"   # tùy chọn, KHÔNG ghi vào Git
#   bash aws/deployment-scripts/deploy.sh 2>&1 | tee deploy_output_$(date +%Y%m%d_%H%M).txt
#
# Tùy chọn:
#   ENABLE_CLOUDFRONT=true    thử CloudFront + OAC (Learner Lab hiện chặn quyền này)
#   STACK_NAME=pqs-week2      tên stack CloudFormation
#
# Script KHÔNG tạo IAM user/role (Lambda dùng LabRole), KHÔNG tạo EC2,
# KHÔNG tắt Block Public Access của bucket. Chạy lại nhiều lần vẫn an toàn.
# =====================================================================
set -euo pipefail

REGION="${REGION:-us-east-1}"
STACK_NAME="${STACK_NAME:-pqs-week2}"
ENABLE_CLOUDFRONT="${ENABLE_CLOUDFRONT:-false}"   # Learner Lab chặn OAC/OAI (16/12/2026)
NOTIFY_EMAIL="${NOTIFY_EMAIL:-}"
export AWS_DEFAULT_REGION="$REGION"

case "$REGION" in us-east-1|us-west-2) ;; *) echo "LOI: chi dung us-east-1 hoac us-west-2"; exit 1 ;; esac
[ -f backend/template.yaml ] || { echo "LOI: hay chay script tai thu muc goc cua repo"; exit 1; }

line() { echo; echo "=================== $* ==================="; }

line "1. THOI GIAN - ACCOUNT ID - REGION"
echo "UTC      : $(date -u '+%Y-%m-%d %H:%M:%S')"
echo "Viet Nam : $(TZ=Asia/Ho_Chi_Minh date '+%Y-%m-%d %H:%M:%S')"
echo "Region   : $REGION"
aws sts get-caller-identity --output table
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
aws iam get-role --role-name LabRole --query 'Role.Arn' --output text

line "2. KIEM TRA BUCKET WEEK 1"
BUCKET="pqs-web-${ACCOUNT_ID}-${REGION}"
aws s3api head-bucket --bucket "$BUCKET" || { echo "LOI: chua co bucket $BUCKET (chay aws/week1_setup.sh truoc)"; exit 1; }
aws s3api get-public-access-block --bucket "$BUCKET" --output json

line "3. DONG GOI LAMBDA (upload zip vao s3://$BUCKET/deploy/)"
find backend/lambda -name '__pycache__' -type d -prune -exec rm -rf {} +
aws cloudformation package \
  --template-file backend/template.yaml \
  --s3-bucket "$BUCKET" --s3-prefix deploy \
  --output-template-file /tmp/pqs-packaged.yaml

line "4. TAO / CAP NHAT STACK $STACK_NAME (co the mat 5-15 phut neu tao CloudFront)"
aws cloudformation deploy \
  --stack-name "$STACK_NAME" \
  --template-file /tmp/pqs-packaged.yaml \
  --parameter-overrides WebBucketName="$BUCKET" NotifyEmail="$NOTIFY_EMAIL" EnableCloudFront="$ENABLE_CLOUDFRONT" \
  --tags Project=PatientQueueSystem \
  --no-fail-on-empty-changeset

out() { aws cloudformation describe-stacks --stack-name "$STACK_NAME" \
          --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
REST_URL=$(out RestApiUrl); REST_ID=$(out RestApiId); WS_URL=$(out WebSocketUrl)
WEB_URL=$(out WebsiteUrl); TOPIC_ARN=$(out TopicArn)

# CloudFormation không tự deploy lại REST API khi định nghĩa API thay đổi -> deploy lại stage
aws apigateway create-deployment --rest-api-id "$REST_ID" --stage-name prod \
  --description "deploy.sh $(date -u '+%Y-%m-%dT%H:%M:%SZ')" --query id --output text

line "5. NAP DU LIEU MAU (chi khi bang pqs-Queues dang rong)"
COUNT=$(aws dynamodb scan --table-name pqs-Queues --select COUNT --query Count --output text)
if [ "$COUNT" = "0" ]; then
  aws dynamodb batch-write-item --request-items file://database/sample-data.json
  echo "Da nap 3 phong kham mau."
else
  echo "Bang da co $COUNT phong kham -> khong ghi de (giu bo dem so)."
fi
aws dynamodb scan --table-name pqs-Queues \
  --query 'Items[].{queueId:queueId.S,name:name.S,lastIssued:lastIssued.N,current:currentNumber.N}' --output table

line "6. UPLOAD GIAO DIEN WEB vao s3://$BUCKET/web/"
cat > frontend/config.js <<EOF
// Tu dong tao boi deploy.sh $(date -u '+%Y-%m-%dT%H:%M:%SZ') - khong chua bi mat
window.PQS_CONFIG = { API_URL: "$REST_URL", WS_URL: "$WS_URL" };
EOF
# Trang nhan vien KHONG dua len S3: API quan ly chua co xac thuc (Week 3 them Cognito/authorizer roi moi dua len)
aws s3 sync frontend/ "s3://$BUCKET/web/" --delete --exclude "config.example.js" --exclude "staff/*" --exclude "staff.html"
# sync --delete bo qua file bi exclude -> xoa rieng ban staff cu (neu co) da upload ngay 16/12
aws s3 rm "s3://$BUCKET/web/" --recursive --exclude "*" --include "staff/*" --include "staff.html"
aws s3 ls "s3://$BUCKET/web/" --recursive

line "7. KET QUA"
echo "REST API     : $REST_URL"
echo "WebSocket    : $WS_URL"
echo "SNS topic    : $TOPIC_ARN"
echo "Website      : ${WEB_URL:-'(khong dung CloudFront - xem README muc chay giao dien tren may)'}"
[ -n "$NOTIFY_EMAIL" ] && echo "Nho mo email va bam 'Confirm subscription' cua AWS Notifications."
echo "Tai nguyen co tag Project=PatientQueueSystem:"
aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=PatientQueueSystem \
  --query 'ResourceTagMappingList[].ResourceARN' --output text | tr '\t' '\n'
line "XONG - $(TZ=Asia/Ho_Chi_Minh date '+%Y-%m-%d %H:%M:%S') (gio VN)"
