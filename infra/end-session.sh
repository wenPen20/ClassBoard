#!/usr/bin/env bash
# Ends a Learner Lab working session for ClassBoard to save lab budget:
#   1. Scales classboard-asg to min 0 and desired 0 (terminates EC2 instances).
#   2. Deletes classboard-alb so it does not keep charging while the lab is stopped,
#      unless --keep-alb is passed (use --keep-alb after final submission until the viva).
#
# Keeps classboard-tg, classboard-lt, VPC, DynamoDB, S3, SSM and SNS intact.
# Usage:
#   bash infra/end-session.sh
#   bash infra/end-session.sh --keep-alb

set -euo pipefail

REGION="${AWS_DEFAULT_REGION:-us-east-1}"
ALB_NAME="${ALB_NAME:-classboard-alb}"
ASG_NAME="${ASG_NAME:-classboard-asg}"

KEEP_ALB=false
if [ "${1:-}" = "--keep-alb" ]; then
  KEEP_ALB=true
elif [ -n "${1:-}" ]; then
  echo "Usage: bash infra/end-session.sh [--keep-alb]" >&2
  exit 1
fi

echo "Scaling ${ASG_NAME} down to min=0 and desired=0 in ${REGION}..."
aws autoscaling update-auto-scaling-group \
  --region "$REGION" \
  --auto-scaling-group-name "$ASG_NAME" \
  --min-size 0 \
  --desired-capacity 0

if [ "$KEEP_ALB" = "true" ]; then
  echo "Keeping ${ALB_NAME} (--keep-alb set so the viva URL stays the same)."
else
  if ALB_ARN=$(aws elbv2 describe-load-balancers --region "$REGION" \
    --names "$ALB_NAME" --query 'LoadBalancers[0].LoadBalancerArn' --output text 2>/dev/null) \
    && [ -n "$ALB_ARN" ] && [ "$ALB_ARN" != "None" ]; then
    echo "Deleting load balancer ${ALB_NAME} (${ALB_ARN})..."
    aws elbv2 delete-load-balancer --region "$REGION" --load-balancer-arn "$ALB_ARN"
  else
    echo "Load balancer ${ALB_NAME} is already deleted."
  fi
fi

echo ""
echo "Session teardown complete:"
echo "  ASG=${ASG_NAME} set to min=0, desired=0"
echo "  Kept: classboard-tg, classboard-lt, VPC, DynamoDB, S3, SSM and SNS"
echo "  Next: note the total spend shown in Learner Lab and add it to docs/action-plan.md"
