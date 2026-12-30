#!/usr/bin/env bash
# Starts a Learner Lab working session for ClassBoard:
#   1. Re-creates classboard-alb on the existing classboard-tg (if deleted).
#   2. Scales classboard-asg back to min 2 and desired 2.
#   3. Runs infra/monitoring.sh so the alarms and dashboard point to the new ALB ID.
#
# Run in AWS CloudShell after clicking Start Lab.
# Usage: bash infra/start-session.sh

set -euo pipefail

REGION="${AWS_DEFAULT_REGION:-us-east-1}"
ALB_NAME="${ALB_NAME:-classboard-alb}"
TG_NAME="${TG_NAME:-classboard-tg}"
ASG_NAME="${ASG_NAME:-classboard-asg}"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "Looking up classboard-vpc, public subnets, alb-sg and ${TG_NAME} in ${REGION}..."

VPC_ID=$(aws ec2 describe-vpcs --region "$REGION" \
  --filters "Name=tag:Name,Values=classboard-vpc" \
  --query 'Vpcs[0].VpcId' --output text)
if [ -z "$VPC_ID" ] || [ "$VPC_ID" = "None" ]; then
  echo "Stopped: VPC classboard-vpc not found." >&2
  exit 1
fi

SUBNET_A=$(aws ec2 describe-subnets --region "$REGION" \
  --filters "Name=vpc-id,Values=${VPC_ID}" "Name=availability-zone,Values=${REGION}a" \
  --query 'Subnets[0].SubnetId' --output text)
SUBNET_B=$(aws ec2 describe-subnets --region "$REGION" \
  --filters "Name=vpc-id,Values=${VPC_ID}" "Name=availability-zone,Values=${REGION}b" \
  --query 'Subnets[0].SubnetId' --output text)
ALB_SG=$(aws ec2 describe-security-groups --region "$REGION" \
  --filters "Name=vpc-id,Values=${VPC_ID}" "Name=group-name,Values=alb-sg" \
  --query 'SecurityGroups[0].GroupId' --output text)
TG_ARN=$(aws elbv2 describe-target-groups --region "$REGION" \
  --names "$TG_NAME" \
  --query 'TargetGroups[0].TargetGroupArn' --output text)

# Re-create the load balancer if end-session.sh deleted it; reuse it if it is already up.
if ALB_ARN=$(aws elbv2 describe-load-balancers --region "$REGION" \
  --names "$ALB_NAME" --query 'LoadBalancers[0].LoadBalancerArn' --output text 2>/dev/null) \
  && [ -n "$ALB_ARN" ] && [ "$ALB_ARN" != "None" ]; then
  echo "Load balancer ${ALB_NAME} already exists; reusing it."
else
  echo "Creating load balancer ${ALB_NAME} on existing target group ${TG_NAME}..."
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

  aws elbv2 create-listener \
    --region "$REGION" \
    --load-balancer-arn "$ALB_ARN" \
    --protocol HTTP \
    --port 80 \
    --default-actions "Type=forward,TargetGroupArn=${TG_ARN}" \
    --tags Key=Project,Value=ClassBoard >/dev/null
fi

ALB_DNS=$(aws elbv2 describe-load-balancers --region "$REGION" \
  --load-balancer-arns "$ALB_ARN" \
  --query 'LoadBalancers[0].DNSName' --output text)

echo "Scaling ${ASG_NAME} back to min=2 and desired=2..."
aws autoscaling update-auto-scaling-group \
  --region "$REGION" \
  --auto-scaling-group-name "$ASG_NAME" \
  --min-size 2 \
  --desired-capacity 2

# A re-created ALB has a new ID, so re-run monitoring.sh to re-point alarms and graphs.
if [ -f "${SCRIPT_DIR}/monitoring.sh" ]; then
  echo "Updating CloudWatch alarms and dashboard for the active load balancer..."
  ALB_NAME="$ALB_NAME" TG_NAME="$TG_NAME" ASG_NAME="$ASG_NAME" bash "${SCRIPT_DIR}/monitoring.sh"
else
  echo "Note: ${SCRIPT_DIR}/monitoring.sh not found; update CloudWatch alarms manually."
fi

echo ""
echo "Session started:"
echo "  ALB_URL=http://${ALB_DNS}"
echo "  ASG=${ASG_NAME} (min=2, desired=2)"
echo ""
echo "Wait 3 to 4 minutes for both instances to register as healthy in ${TG_NAME}."
