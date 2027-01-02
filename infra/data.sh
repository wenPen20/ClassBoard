#!/usr/bin/env bash
# Creates ClassBoard's DynamoDB tables (on-demand + PITR), private S3 exports bucket
# (versioning, SSE-S3, HTTPS-only policy, 30-day lifecycle), SSM SecureString secret key,
# and SNS alarm topic. Never hardcodes the secret key.
#
# Usage:
#   CLASSBOARD_BUCKET=classboard-exports-g15-2026 \
#   TEAM_EMAILS="member1@example.com member2@example.com" \
#   ./infra/data.sh

set -euo pipefail

REGION="${AWS_DEFAULT_REGION:-us-east-1}"
BUCKET="${CLASSBOARD_BUCKET:-classboard-exports-g15-2026}"
TEAM_EMAILS="${TEAM_EMAILS:-}"

echo "Creating DynamoDB tables in ${REGION}..."

aws dynamodb create-table \
  --region "$REGION" \
  --table-name classboard-users \
  --attribute-definitions AttributeName=email,AttributeType=S \
  --key-schema AttributeName=email,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --tags Key=Project,Value=ClassBoard >/dev/null

aws dynamodb create-table \
  --region "$REGION" \
  --table-name classboard-boards \
  --attribute-definitions \
    AttributeName=board_id,AttributeType=S \
    AttributeName=owner_email,AttributeType=S \
    AttributeName=created_at,AttributeType=S \
  --key-schema AttributeName=board_id,KeyType=HASH \
  --global-secondary-indexes '[{
    "IndexName": "owner-index",
    "KeySchema": [
      {"AttributeName": "owner_email", "KeyType": "HASH"},
      {"AttributeName": "created_at", "KeyType": "RANGE"}
    ],
    "Projection": {"ProjectionType": "ALL"}
  }]' \
  --billing-mode PAY_PER_REQUEST \
  --tags Key=Project,Value=ClassBoard >/dev/null

aws dynamodb create-table \
  --region "$REGION" \
  --table-name classboard-notes \
  --attribute-definitions \
    AttributeName=board_id,AttributeType=S \
    AttributeName=note_id,AttributeType=S \
  --key-schema \
    AttributeName=board_id,KeyType=HASH \
    AttributeName=note_id,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST \
  --tags Key=Project,Value=ClassBoard >/dev/null

echo "Waiting for DynamoDB tables to become active and enabling PITR..."
for TABLE in classboard-users classboard-boards classboard-notes; do
  aws dynamodb wait table-exists --region "$REGION" --table-name "$TABLE"
  # A new table can refuse this for a short time after it becomes active, so try for 2 minutes.
  for ATTEMPT in $(seq 12); do
    if aws dynamodb update-continuous-backups \
      --region "$REGION" \
      --table-name "$TABLE" \
      --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true >/dev/null; then
      break
    fi
    if [ "$ATTEMPT" = "12" ]; then
      echo "Stopped: could not turn on point-in-time recovery for ${TABLE}." >&2
      exit 1
    fi
    echo "  ${TABLE} is not ready for backups yet. Trying again in 10 seconds..."
    sleep 10
  done
done

echo "Creating private S3 bucket ${BUCKET}..."
aws s3api create-bucket --bucket "$BUCKET" --region "$REGION" >/dev/null

aws s3api put-bucket-tagging \
  --bucket "$BUCKET" \
  --tagging 'TagSet=[{Key=Project,Value=ClassBoard}]'

aws s3api put-public-access-block \
  --bucket "$BUCKET" \
  --public-access-block-configuration \
    BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

aws s3api put-bucket-versioning \
  --bucket "$BUCKET" \
  --versioning-configuration Status=Enabled

aws s3api put-bucket-encryption \
  --bucket "$BUCKET" \
  --server-side-encryption-configuration \
    '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"},"BucketKeyEnabled":true}]}'

BUCKET_POLICY=$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyNonHTTPSRequests",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": [
        "arn:aws:s3:::${BUCKET}",
        "arn:aws:s3:::${BUCKET}/*"
      ],
      "Condition": {
        "Bool": {
          "aws:SecureTransport": "false"
        }
      }
    }
  ]
}
EOF
)
aws s3api put-bucket-policy --bucket "$BUCKET" --policy "$BUCKET_POLICY"

LIFECYCLE_CFG=$(cat <<'EOF'
{
  "Rules": [
    {
      "ID": "expire-exports-30d",
      "Status": "Enabled",
      "Filter": {},
      "Expiration": { "Days": 30 },
      "NoncurrentVersionExpiration": { "NoncurrentDays": 1 }
    }
  ]
}
EOF
)
aws s3api put-bucket-lifecycle-configuration \
  --bucket "$BUCKET" \
  --lifecycle-configuration "$LIFECYCLE_CFG"

echo "Generating random secret key at runtime and storing in SSM Parameter Store..."
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
aws ssm put-parameter \
  --region "$REGION" \
  --name /classboard/secret-key \
  --type SecureString \
  --tier Standard \
  --value "$SECRET_KEY" \
  --tags Key=Project,Value=ClassBoard >/dev/null
unset SECRET_KEY

echo "Creating SNS alarm topic classboard-alarms..."
TOPIC_ARN=$(aws sns create-topic \
  --region "$REGION" \
  --name classboard-alarms \
  --tags Key=Project,Value=ClassBoard \
  --query 'TopicArn' --output text)

if [ -n "$TEAM_EMAILS" ]; then
  for EMAIL in $TEAM_EMAILS; do
    aws sns subscribe \
      --region "$REGION" \
      --topic-arn "$TOPIC_ARN" \
      --protocol email \
      --notification-endpoint "$EMAIL" >/dev/null
    echo "Subscribed ${EMAIL} (check inbox to confirm)."
  done
fi

echo ""
echo "Data and secrets setup complete:"
echo "  TABLES=classboard-users, classboard-boards (owner-index), classboard-notes (PITR on)"
echo "  BUCKET=${BUCKET}"
echo "  SSM_PARAM=/classboard/secret-key (SecureString)"
echo "  SNS_TOPIC_ARN=${TOPIC_ARN}"
