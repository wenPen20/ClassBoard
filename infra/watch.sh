#!/usr/bin/env bash
# Prints one line about every 15 seconds: average CPU, wanted servers, the health of each
# server and the unhealthy-host alarm. It only reads, so it changes nothing. Ctrl+C stops it.
# Used to time the persistence, failover and scaling tests.
#
# Usage (run in AWS CloudShell): bash infra/watch.sh | tee ~/test.log

set -uo pipefail

REGION="${AWS_DEFAULT_REGION:-us-east-1}"
TG_NAME="${TG_NAME:-classboard-tg}"
ASG_NAME="${ASG_NAME:-classboard-asg}"

TG_ARN=$(aws elbv2 describe-target-groups --region "$REGION" --names "$TG_NAME" \
  --query 'TargetGroups[0].TargetGroupArn' --output text) || exit 1

while true; do
  CPU=$(aws cloudwatch get-metric-statistics --region "$REGION" \
    --namespace AWS/EC2 --metric-name CPUUtilization \
    --dimensions "Name=AutoScalingGroupName,Value=${ASG_NAME}" \
    --start-time "$(date -u -d '-5 min' +%FT%TZ)" --end-time "$(date -u +%FT%TZ)" \
    --period 60 --statistics Average \
    --query 'sort_by(Datapoints,&Timestamp)[-1].Average' --output text)
  DESIRED=$(aws autoscaling describe-auto-scaling-groups --region "$REGION" \
    --auto-scaling-group-names "$ASG_NAME" \
    --query 'AutoScalingGroups[0].DesiredCapacity' --output text)
  HEALTH=$(aws elbv2 describe-target-health --region "$REGION" --target-group-arn "$TG_ARN" \
    --query 'TargetHealthDescriptions[].[Target.Id,TargetHealth.State]' --output text | tr '\t\n' ' ;')
  ALARM=$(aws cloudwatch describe-alarms --region "$REGION" --alarm-names classboard-unhealthy-host \
    --query 'MetricAlarms[0].StateValue' --output text)
  echo "$(date -u +%T) UTC | cpu=${CPU} | desired=${DESIRED} | alarm=${ALARM} | ${HEALTH}"
  sleep 12
done
