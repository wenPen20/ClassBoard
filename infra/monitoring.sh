#!/usr/bin/env bash
# Creates ClassBoard's three CloudWatch alarms, its dashboard and the Auto Scaling emails.
# Run in AWS CloudShell after the load balancer and Auto Scaling group exist.
#
# Run it again whenever the load balancer is re-created. A new load balancer has a new ID,
# so the old alarms and graphs would be watching something that no longer exists.
# Running it twice is safe: it updates the same alarms and dashboard, it does not add more.
#
# Usage (the names below are the defaults, so change only what is different):
#   ALB_NAME=classboard-alb TG_NAME=classboard-tg ASG_NAME=classboard-asg bash infra/monitoring.sh

set -euo pipefail

REGION="${AWS_DEFAULT_REGION:-us-east-1}"
ALB_NAME="${ALB_NAME:-classboard-alb}"
TG_NAME="${TG_NAME:-classboard-tg}"
ASG_NAME="${ASG_NAME:-classboard-asg}"
TOPIC_NAME="classboard-alarms"
DASHBOARD_NAME="ClassBoard"

# ---------- 1. Find what we are going to watch ----------

echo "Looking up ${ALB_NAME}, ${TG_NAME}, ${ASG_NAME} and ${TOPIC_NAME} in ${REGION}..."

ALB_ARN=$(aws elbv2 describe-load-balancers --region "$REGION" --names "$ALB_NAME" \
  --query 'LoadBalancers[0].LoadBalancerArn' --output text)
TG_ARN=$(aws elbv2 describe-target-groups --region "$REGION" --names "$TG_NAME" \
  --query 'TargetGroups[0].TargetGroupArn' --output text)

# A target group sends no health numbers until a load balancer is using it.
TG_IN_USE=$(aws elbv2 describe-target-groups --region "$REGION" --names "$TG_NAME" \
  --query "contains(TargetGroups[0].LoadBalancerArns, '${ALB_ARN}')" --output text)
if [ "$TG_IN_USE" != "True" ]; then
  echo "Stopped: ${ALB_NAME} is not sending traffic to ${TG_NAME}. Check its listener." >&2
  exit 1
fi

# CloudWatch accepts an alarm for a group that does not exist, so check the name here.
ASG_FOUND=$(aws autoscaling describe-auto-scaling-groups --region "$REGION" \
  --auto-scaling-group-names "$ASG_NAME" \
  --query 'length(AutoScalingGroups)' --output text)
if [ "$ASG_FOUND" != "1" ]; then
  echo "Stopped: there is no Auto Scaling group called ${ASG_NAME}." >&2
  exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
TOPIC_ARN="arn:aws:sns:${REGION}:${ACCOUNT_ID}:${TOPIC_NAME}"
aws sns get-topic-attributes --region "$REGION" --topic-arn "$TOPIC_ARN" >/dev/null

# CloudWatch wants only the last part of each ARN:
#   app/classboard-alb/50dc6c495c0c9188 and targetgroup/classboard-tg/73e2d6bc24d8a067
ALB_ID="${ALB_ARN##*:loadbalancer/}"
TG_ID="${TG_ARN##*:}"

# ---------- 2. Alarms ----------
# "notBreaching" means that no data counts as fine. Without it, the alarms would sit in
# "insufficient data" when nobody is using the site or the lab session is over.

echo "Creating the alarms..."

# Servers overloaded: average CPU above 70% for 3 minutes in a row.
# Auto Scaling aims for 50%, so this means that adding servers is not keeping up.
aws cloudwatch put-metric-alarm --region "$REGION" \
  --alarm-name classboard-high-cpu \
  --alarm-description "Average CPU of the servers is above 70% for 3 minutes" \
  --namespace AWS/EC2 --metric-name CPUUtilization \
  --dimensions "Name=AutoScalingGroupName,Value=${ASG_NAME}" \
  --statistic Average --period 60 --evaluation-periods 3 \
  --threshold 70 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions "$TOPIC_ARN" \
  --tags Key=Project,Value=ClassBoard

# Server down: at least 1 server fails its health check for 2 minutes in a row.
aws cloudwatch put-metric-alarm --region "$REGION" \
  --alarm-name classboard-unhealthy-host \
  --alarm-description "At least 1 server is failing its health check for 2 minutes" \
  --namespace AWS/ApplicationELB --metric-name UnHealthyHostCount \
  --dimensions "Name=TargetGroup,Value=${TG_ID}" "Name=LoadBalancer,Value=${ALB_ID}" \
  --statistic Maximum --period 60 --evaluation-periods 2 \
  --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions "$TOPIC_ARN" \
  --tags Key=Project,Value=ClassBoard

# App broken: more than 10 server errors (500 to 599) in 5 minutes.
aws cloudwatch put-metric-alarm --region "$REGION" \
  --alarm-name classboard-app-errors \
  --alarm-description "The app returned more than 10 server errors in 5 minutes" \
  --namespace AWS/ApplicationELB --metric-name HTTPCode_Target_5XX_Count \
  --dimensions "Name=TargetGroup,Value=${TG_ID}" "Name=LoadBalancer,Value=${ALB_ID}" \
  --statistic Sum --period 300 --evaluation-periods 1 \
  --threshold 10 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions "$TOPIC_ARN" \
  --tags Key=Project,Value=ClassBoard

# ---------- 3. Emails from Auto Scaling ----------
# Auto Scaling often replaces a broken server before the unhealthy-host alarm reaches its
# 2 minutes, so that alarm can stay quiet. These emails report the replacement itself.
# They also arrive when a session ends or the group scales in, because servers are removed then.

echo "Turning on emails for removed servers and failed launches..."

aws autoscaling put-notification-configuration --region "$REGION" \
  --auto-scaling-group-name "$ASG_NAME" \
  --topic-arn "$TOPIC_ARN" \
  --notification-types autoscaling:EC2_INSTANCE_TERMINATE autoscaling:EC2_INSTANCE_LAUNCH_ERROR

# ---------- 4. Dashboard: four graphs, two on each row ----------

echo "Creating the dashboard..."

DASHBOARD_BODY=$(cat <<JSON
{
  "widgets": [
    {
      "type": "metric", "x": 0, "y": 0, "width": 12, "height": 6,
      "properties": {
        "title": "Average CPU (%)", "region": "${REGION}", "period": 60, "stat": "Average",
        "metrics": [["AWS/EC2", "CPUUtilization", "AutoScalingGroupName", "${ASG_NAME}"]],
        "yAxis": {"left": {"min": 0, "max": 100}},
        "annotations": {"horizontal": [
          {"label": "Scaling target", "value": 50},
          {"label": "Alarm", "value": 70}
        ]}
      }
    },
    {
      "type": "metric", "x": 12, "y": 0, "width": 12, "height": 6,
      "properties": {
        "title": "Requests per minute", "region": "${REGION}", "period": 60, "stat": "Sum",
        "metrics": [["AWS/ApplicationELB", "RequestCount", "LoadBalancer", "${ALB_ID}"]],
        "yAxis": {"left": {"min": 0}}
      }
    },
    {
      "type": "metric", "x": 0, "y": 6, "width": 12, "height": 6,
      "properties": {
        "title": "Response time (seconds)", "region": "${REGION}", "period": 60,
        "metrics": [
          ["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", "${ALB_ID}", {"stat": "Average", "label": "Average"}],
          ["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", "${ALB_ID}", {"stat": "p95", "label": "95% are faster than this"}]
        ],
        "yAxis": {"left": {"min": 0}}
      }
    },
    {
      "type": "metric", "x": 12, "y": 6, "width": 12, "height": 6,
      "properties": {
        "title": "Healthy and unhealthy servers", "region": "${REGION}", "period": 60,
        "metrics": [
          ["AWS/ApplicationELB", "HealthyHostCount", "TargetGroup", "${TG_ID}", "LoadBalancer", "${ALB_ID}", {"stat": "Minimum", "label": "Healthy"}],
          ["AWS/ApplicationELB", "UnHealthyHostCount", "TargetGroup", "${TG_ID}", "LoadBalancer", "${ALB_ID}", {"stat": "Maximum", "label": "Unhealthy"}]
        ],
        "yAxis": {"left": {"min": 0}}
      }
    }
  ]
}
JSON
)
aws cloudwatch put-dashboard --region "$REGION" \
  --dashboard-name "$DASHBOARD_NAME" --dashboard-body "$DASHBOARD_BODY" >/dev/null

echo ""
echo "Monitoring setup complete:"
echo "  ALARMS=classboard-high-cpu, classboard-unhealthy-host, classboard-app-errors"
echo "  DASHBOARD=${DASHBOARD_NAME}"
echo "  WATCHING=${ALB_ID}, ${TG_ID}, ${ASG_NAME}"
echo "  EMAILS GO TO=${TOPIC_ARN}"
echo ""
echo "Test the email once (the alarm returns to OK by itself within a few minutes):"
echo "  aws cloudwatch set-alarm-state --region ${REGION} --alarm-name classboard-high-cpu \\"
echo "    --state-value ALARM --state-reason 'Testing the email'"
