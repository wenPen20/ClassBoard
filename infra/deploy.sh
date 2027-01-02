#!/usr/bin/env bash
# Creates ClassBoard's Launch Template, Target Group, internet-facing Application Load
# Balancer (HTTP 80 -> HTTP 8000), and Multi-AZ Auto Scaling Group (2 to 4 t3.micro,
# target 50% CPU). Run in AWS CloudShell after infra/network.sh and infra/data.sh.
#
# Usage (change only what differs from the defaults):
#   CLASSBOARD_BUCKET=classboard-exports-g15-2026 bash infra/deploy.sh

set -euo pipefail

REGION="${AWS_DEFAULT_REGION:-us-east-1}"
LT_NAME="${LT_NAME:-classboard-lt}"
TG_NAME="${TG_NAME:-classboard-tg}"
ALB_NAME="${ALB_NAME:-classboard-alb}"
ASG_NAME="${ASG_NAME:-classboard-asg}"
KEY_NAME="${KEY_NAME:-vockey}"
INSTANCE_PROFILE="${INSTANCE_PROFILE:-LabInstanceProfile}"
BUCKET="${CLASSBOARD_BUCKET:-}"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
USER_DATA_FILE="${SCRIPT_DIR}/../deploy/user-data.sh"

if [ ! -f "$USER_DATA_FILE" ]; then
  echo "Stopped: could not find ${USER_DATA_FILE}." >&2
  exit 1
fi

# ---------- 1. Look up existing network resources ----------

echo "Looking up classboard-vpc, public subnets and security groups in ${REGION}..."

VPC_ID=$(aws ec2 describe-vpcs --region "$REGION" \
  --filters "Name=tag:Name,Values=classboard-vpc" \
  --query 'Vpcs[0].VpcId' --output text)
if [ -z "$VPC_ID" ] || [ "$VPC_ID" = "None" ]; then
  echo "Stopped: VPC classboard-vpc not found. Run infra/network.sh first." >&2
  exit 1
fi

SUBNET_A=$(aws ec2 describe-subnets --region "$REGION" \
  --filters "Name=vpc-id,Values=${VPC_ID}" "Name=availability-zone,Values=${REGION}a" \
  --query 'Subnets[0].SubnetId' --output text)
SUBNET_B=$(aws ec2 describe-subnets --region "$REGION" \
  --filters "Name=vpc-id,Values=${VPC_ID}" "Name=availability-zone,Values=${REGION}b" \
  --query 'Subnets[0].SubnetId' --output text)
if [ -z "$SUBNET_A" ] || [ "$SUBNET_A" = "None" ] || [ -z "$SUBNET_B" ] || [ "$SUBNET_B" = "None" ]; then
  echo "Stopped: could not find subnets in ${REGION}a and ${REGION}b inside ${VPC_ID}." >&2
  exit 1
fi

ALB_SG=$(aws ec2 describe-security-groups --region "$REGION" \
  --filters "Name=vpc-id,Values=${VPC_ID}" "Name=group-name,Values=alb-sg" \
  --query 'SecurityGroups[0].GroupId' --output text)
APP_SG=$(aws ec2 describe-security-groups --region "$REGION" \
  --filters "Name=vpc-id,Values=${VPC_ID}" "Name=group-name,Values=app-sg" \
  --query 'SecurityGroups[0].GroupId' --output text)
if [ -z "$ALB_SG" ] || [ "$ALB_SG" = "None" ] || [ -z "$APP_SG" ] || [ "$APP_SG" = "None" ]; then
  echo "Stopped: alb-sg or app-sg not found in ${VPC_ID}." >&2
  exit 1
fi

# ---------- 2. Resolve latest Amazon Linux 2023 AMI and encode user-data ----------

if [ -z "${AMI_ID:-}" ]; then
  AMI_ID=$(aws ssm get-parameter --region "$REGION" \
    --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 \
    --query 'Parameter.Value' --output text)
fi

if [ -n "$BUCKET" ]; then
  USER_DATA_B64=$(sed "s|^Environment=CLASSBOARD_BUCKET=.*|Environment=CLASSBOARD_BUCKET=${BUCKET}|" "$USER_DATA_FILE" | base64 | tr -d '\r\n')
else
  USER_DATA_B64=$(base64 < "$USER_DATA_FILE" | tr -d '\r\n')
fi

# ---------- 3. Create Launch Template ----------

echo "Creating launch template ${LT_NAME} using AMI ${AMI_ID}..."

LT_DATA=$(cat <<JSON
{
  "ImageId": "${AMI_ID}",
  "InstanceType": "t3.micro",
  "KeyName": "${KEY_NAME}",
  "SecurityGroupIds": ["${APP_SG}"],
  "IamInstanceProfile": {"Name": "${INSTANCE_PROFILE}"},
  "Monitoring": {"Enabled": true},
  "MetadataOptions": {
    "HttpEndpoint": "enabled",
    "HttpTokens": "required",
    "HttpPutResponseHopLimit": 2
  },
  "BlockDeviceMappings": [
    {
      "DeviceName": "/dev/xvda",
      "Ebs": {
        "VolumeSize": 8,
        "VolumeType": "gp3",
        "DeleteOnTermination": true
      }
    }
  ],
  "TagSpecifications": [
    {
      "ResourceType": "instance",
      "Tags": [{"Key": "Project", "Value": "ClassBoard"}]
    },
    {
      "ResourceType": "volume",
      "Tags": [{"Key": "Project", "Value": "ClassBoard"}]
    }
  ],
  "UserData": "${USER_DATA_B64}"
}
JSON
)

LT_ID=$(aws ec2 create-launch-template \
  --region "$REGION" \
  --launch-template-name "$LT_NAME" \
  --version-description "v1 initial ClassBoard app" \
  --launch-template-data "$LT_DATA" \
  --tag-specifications "ResourceType=launch-template,Tags=[{Key=Project,Value=ClassBoard}]" \
  --query 'LaunchTemplate.LaunchTemplateId' --output text)

# ---------- 4. Create Target Group ----------

echo "Creating target group ${TG_NAME} (HTTP 8000, health check /health every 15s)..."

TG_ARN=$(aws elbv2 create-target-group \
  --region "$REGION" \
  --name "$TG_NAME" \
  --protocol HTTP \
  --port 8000 \
  --target-type instance \
  --vpc-id "$VPC_ID" \
  --health-check-protocol HTTP \
  --health-check-path /health \
  --health-check-interval-seconds 15 \
  --health-check-timeout-seconds 5 \
  --healthy-threshold-count 2 \
  --unhealthy-threshold-count 2 \
  --matcher HttpCode=200 \
  --tags Key=Project,Value=ClassBoard \
  --query 'TargetGroups[0].TargetGroupArn' --output text)

# ---------- 5. Create Application Load Balancer and HTTP 80 Listener ----------

echo "Creating internet-facing Application Load Balancer ${ALB_NAME}..."

ALB_ARN=$(aws elbv2 create-load-balancer \
  --region "$REGION" \
  --name "$ALB_NAME" \
  --type application \
  --scheme internet-facing \
  --ip-address-type ipv4 \
  --subnets "$SUBNET_A" "$SUBNET_B" \
  --security-groups "$ALB_SG" \
  --tags Key=Project,Value=ClassBoard \
  --query 'LoadBalancers[0].LoadBalancerArn' --output text)

ALB_DNS=$(aws elbv2 describe-load-balancers \
  --region "$REGION" \
  --load-balancer-arns "$ALB_ARN" \
  --query 'LoadBalancers[0].DNSName' --output text)

aws elbv2 create-listener \
  --region "$REGION" \
  --load-balancer-arn "$ALB_ARN" \
  --protocol HTTP \
  --port 80 \
  --default-actions "Type=forward,TargetGroupArn=${TG_ARN}" \
  --tags Key=Project,Value=ClassBoard >/dev/null

# ---------- 6. Create Multi-AZ Auto Scaling Group ----------

echo "Creating Auto Scaling group ${ASG_NAME} (min 2, desired 2, max 4, target 50% CPU)..."

aws autoscaling create-auto-scaling-group \
  --region "$REGION" \
  --auto-scaling-group-name "$ASG_NAME" \
  --launch-template "LaunchTemplateName=${LT_NAME},Version=\$Latest" \
  --min-size 2 \
  --max-size 4 \
  --desired-capacity 2 \
  --vpc-zone-identifier "${SUBNET_A},${SUBNET_B}" \
  --target-group-arns "$TG_ARN" \
  --health-check-type ELB \
  --health-check-grace-period 300 \
  --tags "Key=Project,Value=ClassBoard,PropagateAtLaunch=true"

aws autoscaling enable-metrics-collection \
  --region "$REGION" \
  --auto-scaling-group-name "$ASG_NAME" \
  --granularity 1Minute

# In a new account, AWS first has to create the role that Auto Scaling uses. Until it is
# ready, this command fails with ServiceLinkedRoleFailure, so try for 2 minutes.
for ATTEMPT in $(seq 12); do
  if aws autoscaling put-scaling-policy \
    --region "$REGION" \
    --auto-scaling-group-name "$ASG_NAME" \
    --policy-name cpu-target-50 \
    --policy-type TargetTrackingScaling \
    --estimated-instance-warmup 300 \
    --target-tracking-configuration '{
      "PredefinedMetricSpecification": {
        "PredefinedMetricType": "ASGAverageCPUUtilization"
      },
      "TargetValue": 50.0
    }' >/dev/null; then
    break
  fi
  if [ "$ATTEMPT" = "12" ]; then
    echo "Stopped: could not add the scaling policy to ${ASG_NAME}." >&2
    exit 1
  fi
  echo "  Auto Scaling is not ready yet. Trying again in 10 seconds..."
  sleep 10
done

echo ""
echo "Deployment setup complete:"
echo "  LAUNCH_TEMPLATE=${LT_NAME} (${LT_ID})"
echo "  TARGET_GROUP_ARN=${TG_ARN}"
echo "  ALB_ARN=${ALB_ARN}"
echo "  ALB_URL=http://${ALB_DNS}"
echo "  ASG=${ASG_NAME} (min=2, desired=2, max=4)"
echo ""
echo "Wait 3 to 4 minutes for both targets in ${REGION}a and ${REGION}b to turn healthy,"
echo "then run: bash infra/monitoring.sh"
