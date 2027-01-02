# ClassBoard commands

Every command needed to build ClassBoard on AWS and repeat the five tests. The results are in `docs/test-results.md`. Commands for running the app on a laptop are in `docs/runbook.md`.

**How this was made:** the test commands come from the logs of the sessions on 1 and 2 January 2027. They are tidied here: server IDs, times and addresses became variables, and helper commands typed during the tests became `infra/watch.sh` and the two scripts in `tests/live/`. Section 11 has not been run on AWS yet.

**Where to run them:** CloudShell in the AWS console (`us-east-1`), unless a heading says laptop.

## 1. Set these first

CloudShell forgets variables when it closes, so paste this again in each new window.

```bash
export AWS_PAGER=''
ASG=classboard-asg
TG=$(aws elbv2 describe-target-groups --names classboard-tg --query 'TargetGroups[0].TargetGroupArn' --output text)
BUCKET=classboard-exports-g15-2026   # the bucket name of the account you are using
BOARD=paste-the-board-code           # the last part of the join link
```

## 2. Build everything in a new lab

All four scripts were run in Dylan's own Learner Lab on 3 January 2027. The results are in `docs/test-results.md`, under "Building in a new lab".

```bash
git clone https://github.com/wenPen20/ClassBoard.git && cd ClassBoard
bash infra/network.sh
CLASSBOARD_BUCKET=choose-a-unique-name TEAM_EMAILS="you@example.com" bash infra/data.sh
CLASSBOARD_BUCKET=choose-a-unique-name bash infra/deploy.sh
bash infra/monitoring.sh
```

Click the link in the AWS confirmation email, or no alarm emails will arrive. Each script stops at the first error. Do not run it again straight away: check what it already created first.

The Learner Lab refuses to create IAM roles and users. To see this for yourself:

```bash
aws iam create-user --user-name classboard-viewer-test   # AccessDenied
```

**Check an IAM policy without using it.** Save the policy from Listing 4.1 of the report as `policy.json`, with the real account ID and bucket name. The simulator only reads:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
POLICY=$(python3 -c 'import json; print(json.dumps([open("policy.json").read()]))')
aws iam simulate-custom-policy --policy-input-list "$POLICY" \
  --action-names dynamodb:GetItem dynamodb:Query dynamodb:Scan dynamodb:DeleteTable \
  --resource-arns arn:aws:dynamodb:us-east-1:$ACCOUNT:table/classboard-notes \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output table
```

## 3. Start and end a lab session

```bash
bash infra/start-session.sh
bash infra/end-session.sh              # deletes the load balancer
bash infra/end-session.sh --keep-alb   # keeps the site address
```

## 4. Check the setup

```bash
# Servers behind the load balancer
aws elbv2 describe-target-health --target-group-arn $TG \
  --query 'TargetHealthDescriptions[].[Target.Id,TargetHealth.State,TargetHealth.Reason]' --output table
aws autoscaling describe-auto-scaling-instances \
  --query 'AutoScalingInstances[].[InstanceId,AvailabilityZone,LifecycleState,HealthStatus]' --output table

# Auto Scaling settings and target
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names $ASG \
  --query 'AutoScalingGroups[0].{Min:MinSize,Desired:DesiredCapacity,Max:MaxSize,HealthCheck:HealthCheckType,GraceSeconds:HealthCheckGracePeriod}' --output table
aws autoscaling describe-policies --auto-scaling-group-name $ASG \
  --query 'ScalingPolicies[].{Policy:PolicyName,TargetCPU:TargetTrackingConfiguration.TargetValue}' --output table

# What Auto Scaling did, and why
aws autoscaling describe-scaling-activities --auto-scaling-group-name $ASG --max-items 5 \
  --query 'Activities[].[StartTime,EndTime,StatusCode,Description,Cause]' --output text

# Alarms, and the history of one alarm
aws cloudwatch describe-alarms --query 'MetricAlarms[].[AlarmName,StateValue]' --output table
aws cloudwatch describe-alarm-history --alarm-name classboard-unhealthy-host \
  --query 'AlarmHistoryItems[].[Timestamp,HistoryItemType,HistorySummary]' --output text

# Is the alarm email confirmed?
TOPIC=$(aws sns list-topics --query "Topics[?ends_with(TopicArn,'classboard-alarms')].TopicArn" --output text)
aws sns get-topic-attributes --topic-arn $TOPIC \
  --query 'Attributes.{Confirmed:SubscriptionsConfirmed,Pending:SubscriptionsPending}' --output table

# Is point-in-time recovery on?
for t in users boards notes; do
  echo "$t $(aws dynamodb describe-continuous-backups --table-name classboard-$t \
    --query 'ContinuousBackupsDescription.PointInTimeRecoveryDescription.PointInTimeRecoveryStatus' --output text)"
done
```

## 5. Test 1: connectivity

Log in, open `/diagnostics`, and check that DynamoDB and S3 both pass. Then find the two test items:

```bash
aws dynamodb query --table-name classboard-notes \
  --key-condition-expression 'board_id = :b' \
  --expression-attribute-values '{":b":{"S":"_diagnostics"}}' --output json
aws s3api list-objects-v2 --bucket $BUCKET --prefix exports/_diagnostics/ \
  --query 'Contents[].[Key,Size,LastModified]' --output table
```

**On the laptop,** create a board and let two pretend students use it:

```powershell
.venv\Scripts\python tests\live\check_features.py http://SITE-ADDRESS BOARD-CODE
```

Export the board to CSV, then check the file in S3:

```bash
aws s3api list-objects-v2 --bucket $BUCKET --prefix exports/$BOARD/ \
  --query 'Contents[].[Key,Size,LastModified]' --output table
```

## 6. Test 2: data persistence

Put some notes on a board. Keep one window running on each side.

**On the laptop:**

```powershell
.venv\Scripts\python tests\live\watch_site.py http://SITE-ADDRESS BOARD-CODE 6
```

**In CloudShell,** start the log in one tab, then terminate a server in another:

```bash
bash infra/watch.sh | tee ~/test2.log
```

```bash
aws autoscaling terminate-instance-in-auto-scaling-group \
  --instance-id i-PASTE-ONE-SERVER --no-should-decrement-desired-capacity \
  --query 'Activity.[StartTime,Description,StatusCode]' --output text
```

Pass: the number of notes never changes, and a new server becomes healthy.

## 7. Test 3: failover

Run the same two watchers as in Test 2. Open a terminal on one server and stop the app:

```bash
aws ssm start-session --target i-PASTE-ONE-SERVER
```

```bash
date -u; sudo systemctl stop classboard; systemctl is-active classboard; date -u
exit
```

Use `stop`. Killing the process is a different test, because systemd starts it again.

**Second run, to see the alarm email.** Auto Scaling usually replaces the server before the alarm reaches 2 minutes, so pause replacement first:

```bash
aws autoscaling suspend-processes --auto-scaling-group-name $ASG --scaling-processes ReplaceUnhealthy
```

Stop the app as above and wait for the email. **Then always turn replacement back on:**

```bash
aws autoscaling resume-processes --auto-scaling-group-name $ASG --scaling-processes ReplaceUnhealthy
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names $ASG \
  --query 'AutoScalingGroups[0].SuspendedProcesses' --output text   # must print nothing
```

**Test only the email,** without breaking anything:

```bash
aws cloudwatch set-alarm-state --alarm-name classboard-high-cpu --state-value ALARM --state-reason 'Testing the email'
```

## 8. Test 4: scaling

**On the laptop** (the steps for raising the load are in `docs/runbook.md`):

```powershell
.venv\Scripts\python -m locust -f loadtest\locustfile.py --host http://SITE-ADDRESS
```

**In CloudShell:**

```bash
bash infra/watch.sh | tee ~/test4.log
```

Average CPU for each minute, after the test. Use your own times:

```bash
aws cloudwatch get-metric-statistics --namespace AWS/EC2 --metric-name CPUUtilization \
  --dimensions Name=AutoScalingGroupName,Value=$ASG \
  --start-time 2027-01-02T04:40:00Z --end-time 2027-01-02T05:20:00Z --period 60 --statistics Average \
  --query 'sort_by(Datapoints,&Timestamp)[].[Timestamp,Average]' --output text
```

## 9. Test 5: database restore

```bash
# 1. The newest moment that can be restored (about 5 minutes ago), and the notes now
aws dynamodb describe-continuous-backups --table-name classboard-notes \
  --query 'ContinuousBackupsDescription.PointInTimeRecoveryDescription.LatestRestorableDateTime' --output text
notes() { aws dynamodb query --table-name $1 --key-condition-expression 'board_id = :b' \
  --expression-attribute-values "{\":b\":{\"S\":\"$BOARD\"}}" \
  --query 'Items[].[note_id.S,author_name.S,text.S]' --output table; }
notes classboard-notes

# 2. Delete some notes in the app, then restore to a time before that (UTC)
aws dynamodb restore-table-to-point-in-time --source-table-name classboard-notes \
  --target-table-name classboard-notes-restored --restore-date-time 2027-01-01T16:52:30Z

# 3. Wait until it is ready (about 4 minutes), then compare the two tables
until [ "$(aws dynamodb describe-table --table-name classboard-notes-restored \
  --query Table.TableStatus --output text)" = ACTIVE ]; do sleep 10; done; date -u
notes classboard-notes-restored
notes classboard-notes
```

Delete the copy afterwards. Check the name first, because this cannot be undone:

```bash
aws dynamodb delete-table --table-name classboard-notes-restored
```

## 10. Logs

On a server, through Session Manager:

```bash
curl -s localhost:8000/health
systemctl status classboard --no-pager
sudo journalctl -u classboard -n 50 --no-pager   # servers built with the old startup script
sudo tail -n 50 /var/log/classboard.log          # servers built with the new startup script
sudo tail -n 50 /var/log/cloud-init-output.log   # problems during installation
```

In CloudShell, including the logs of servers that are gone:

```bash
aws logs tail /classboard/app --since 1h
```

## 11. Put new code on the running servers

**Not run on AWS yet.** After a push to `deploy`, this replaces the servers a few at a time:

```bash
aws autoscaling start-instance-refresh --auto-scaling-group-name $ASG
aws autoscaling describe-instance-refreshes --auto-scaling-group-name $ASG \
  --query 'InstanceRefreshes[0].[Status,PercentageComplete]' --output text
```
