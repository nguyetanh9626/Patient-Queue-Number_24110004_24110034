#!/usr/bin/env bash
# =====================================================================
# Week 1 - Kiểm tra môi trường Learner Lab và tạo S3 bucket cho dự án
# Chạy trong AWS CloudShell (mở từ AWS Console của Learner Lab).
#
# Cách dùng:
#   export OWNER="PhanMinhNguyetAnh"   # hoac NguyenBaoNgan - nguoi chay script
#   bash week1_setup.sh 2>&1 | tee week1_output_$(date +%Y%m%d_%H%M).txt
#
# Tùy chọn:
#   REGION=us-west-2     (mặc định us-east-1)
#   CREATE_VPC=yes       (mặc định no - kiến trúc serverless không cần VPC riêng)
#
# Script chạy lại nhiều lần vẫn an toàn: tài nguyên đã có thì không tạo trùng.
# Script KHÔNG tạo IAM user/role, KHÔNG tạo EC2/NAT Gateway.
# =====================================================================
set -uo pipefail

OWNER="${OWNER:?Chua dat OWNER. Vi du: export OWNER=PhanMinhNguyetAnh}"
REGION="${REGION:-us-east-1}"
CREATE_VPC="${CREATE_VPC:-no}"
PROJECT="PatientQueueSystem"

case "$REGION" in
  us-east-1|us-west-2) ;;
  *) echo "LOI: Learner Lab chi cho phep us-east-1 hoac us-west-2"; exit 1 ;;
esac
export AWS_DEFAULT_REGION="$REGION"

TAGS_JSON="[{\"Key\":\"Project\",\"Value\":\"$PROJECT\"},{\"Key\":\"Owner\",\"Value\":\"$OWNER\"}]"

line() { echo; echo "=================== $* ==================="; }

line "1. THOI GIAN - ACCOUNT ID - REGION"
echo "UTC        : $(date -u '+%Y-%m-%d %H:%M:%S')"
echo "Viet Nam   : $(TZ=Asia/Ho_Chi_Minh date '+%Y-%m-%d %H:%M:%S')"
echo "Region     : $REGION"
aws sts get-caller-identity --output table || { echo "LOI: khong doc duoc credential. Lab da Start chua?"; exit 1; }
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "Account ID : $ACCOUNT_ID"

line "2. IAM LabRole (chi kiem tra, khong tao role moi)"
aws iam get-role --role-name LabRole \
  --query 'Role.{RoleName:RoleName,Arn:Arn,CreateDate:CreateDate}' --output table \
  || echo "Khong doc duoc LabRole (co the bi gioi han quyen) - chup man hinh IAM > Roles tren Console."
echo "Instance profile gan voi LabRole:"
aws iam list-instance-profiles-for-role --role-name LabRole \
  --query 'InstanceProfiles[].InstanceProfileName' --output text || true

line "3. VPC HIEN CO"
aws ec2 describe-vpcs \
  --query 'Vpcs[].{VpcId:VpcId,Cidr:CidrBlock,IsDefault:IsDefault,State:State,Name:Tags[?Key==`Name`]|[0].Value}' \
  --output table
aws ec2 describe-subnets --filters Name=default-for-az,Values=true \
  --query 'Subnets[].{SubnetId:SubnetId,AZ:AvailabilityZone,Cidr:CidrBlock}' --output table

if [ "$CREATE_VPC" = "yes" ]; then
  line "3b. TAO VPC pqs-vpc (khong subnet, khong NAT - khong ton phi)"
  VPC_ID=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=pqs-vpc Name=tag:Project,Values=$PROJECT \
           --query 'Vpcs[0].VpcId' --output text)
  if [ "$VPC_ID" = "None" ] || [ -z "$VPC_ID" ]; then
    VPC_ID=$(aws ec2 create-vpc --cidr-block 10.20.0.0/16 \
      --tag-specifications "ResourceType=vpc,Tags=[{Key=Name,Value=pqs-vpc},{Key=Project,Value=$PROJECT},{Key=Owner,Value=$OWNER}]" \
      --query 'Vpc.VpcId' --output text)
    echo "Da tao VPC: $VPC_ID"
  else
    echo "VPC pqs-vpc da ton tai: $VPC_ID (khong tao trung)"
  fi
  aws ec2 describe-vpcs --vpc-ids "$VPC_ID" --query 'Vpcs[0].{VpcId:VpcId,Cidr:CidrBlock,State:State,Tags:Tags}' --output json
else
  echo "Khong tao VPC moi (CREATE_VPC=no): Lambda/API Gateway/DynamoDB/SNS/S3 khong can VPC rieng."
fi

line "4. S3 BUCKET CHO DU AN"
BUCKET="pqs-web-${ACCOUNT_ID}-${REGION}"
echo "Ten bucket : $BUCKET"
if aws s3api head-bucket --bucket "$BUCKET" 2>/dev/null; then
  echo "Bucket da ton tai -> khong tao trung."
else
  if [ "$REGION" = "us-east-1" ]; then
    aws s3api create-bucket --bucket "$BUCKET" --output json
  else
    aws s3api create-bucket --bucket "$BUCKET" \
      --create-bucket-configuration LocationConstraint="$REGION" --output json
  fi
  aws s3api wait bucket-exists --bucket "$BUCKET"
  echo "Da tao bucket."
fi

echo "- Bat Block Public Access"
aws s3api put-public-access-block --bucket "$BUCKET" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
echo "- Bat ma hoa mac dinh SSE-S3 (AES256)"
aws s3api put-bucket-encryption --bucket "$BUCKET" \
  --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'

line "5. GAN TAG Project / Owner"
aws s3api put-bucket-tagging --bucket "$BUCKET" --tagging "{\"TagSet\":$TAGS_JSON}"
echo "Da gan tag cho bucket."

line "6. KIEM TRA TRANG THAI SAU KHI TAO"
echo "-- Location";            aws s3api get-bucket-location --bucket "$BUCKET" --output json
echo "-- Tags";                aws s3api get-bucket-tagging --bucket "$BUCKET" --output table
echo "-- Encryption";          aws s3api get-bucket-encryption --bucket "$BUCKET" --output json
echo "-- Public access block"; aws s3api get-public-access-block --bucket "$BUCKET" --output json
echo "-- Tai nguyen co tag Project=$PROJECT:"
aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=$PROJECT \
  --query 'ResourceTagMappingList[].{ARN:ResourceARN,Tags:Tags}' --output json

line "XONG - $(TZ=Asia/Ho_Chi_Minh date '+%Y-%m-%d %H:%M:%S') (gio VN)"
echo "Nho: Actions > Download file de tai file output ve, luu vao evidence/Week1/"
