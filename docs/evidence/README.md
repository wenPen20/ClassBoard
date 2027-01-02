# ClassBoard AWS Evidence Screenshots

Curated AWS Console and live-app verification screenshots for Tasks 3, 4, 5, 9, 10 and 11, and for the tests, named by task number. The `/classboard/secret-key` value is not included.

| Task | File | What it shows |
| --- | --- | --- |
| Task 3 | `Task03_04_SSM_SessionManager_SecureString_Verified.png` | Session Manager shell working without SSH and `aws ssm get-parameter --with-decryption` reading a `SecureString` parameter |
| Task 4 | `Task04_01_Create_VPC_Top.png` | `classboard-vpc` (`10.0.0.0/16`), 2 AZs (`us-east-1a`, `us-east-1b`), 2 public subnets, 0 private subnets and resource map preview |
| Task 4 | `Task04_06_Public_Route_Table_4_Routes.jpg` | `classboard-rtb-public` associated with 2 subnets and all 4 Active routes (`local`, IGW, S3 and DynamoDB Gateway Endpoints) |
| Task 4 | `Task04_07_Create_app-sg.jpg` | `app-sg` inbound TCP `8000` from `alb-sg` only, outbound HTTPS `443`, `Project=ClassBoard` tag |
| Task 4 | `Task04_08_Security_Groups_Done.jpg` | Both `alb-sg` and `app-sg` in `classboard-vpc` with outbound rule update confirmed |
| Task 4 | `Task04_09_VPC_Resource_Map.jpg` | Resource map: both public subnets use `classboard-rtb-public`, which leads to the internet gateway and the two gateway endpoints |
| Task 4 | `Task04_10_alb-sg_Inbound.jpg` | `alb-sg` inbound: HTTP `80` from anywhere |
| Task 4 | `Task04_11_alb-sg_Outbound.jpg` | `alb-sg` outbound: TCP `8000` to `app-sg` only |
| Task 5 | `Task05_01_DynamoDB_owner-index_GSI.png` | `owner-index` GSI (`owner_email` PK, `created_at` SK, Projection `All`) on `classboard-boards` |
| Task 5 | `Task05_02_DynamoDB_3_Tables_Active.png` | All 3 on-demand DynamoDB tables (`classboard-boards`, `classboard-notes`, `classboard-users`) Active with keys |
| Task 5 | `Task05_03_S3_Create_Bucket_Top.jpg` | Private S3 bucket `classboard-exports-g15-2026` in `us-east-1` with Block all public access enabled |
| Task 5 | `Task05_04_S3_Create_Bucket_Versioning_Encryption.jpg` | Bucket versioning enabled, `Project=ClassBoard` tag and SSE-S3 default encryption |
| Task 5 | `Task05_05_S3_Bucket_Policy.jpg` | `DenyNonHTTPSRequests` (`aws:SecureTransport == "false"`) bucket policy and Learner Lab Access Analyzer banner |
| Task 5 | `Task05_06_SSM_Secret_Key_Top.png` | `/classboard/secret-key` created as Standard `SecureString` with `alias/aws/ssm` (value hidden) |
| Task 5 | `Task05_08_SNS_Create_Topic.png` | `classboard-alarms` Standard SNS topic tagged `Project=ClassBoard` (email addresses hidden) |
| Task 5 | `Task05_09_PITR_Notes.jpg` | Point-in-time recovery on for `classboard-notes`, 35 days |
| Task 5 | `Task05_10_S3_Lifecycle_Rule.jpg` | Lifecycle rule `expire-exports-30d` enabled on the exports bucket |
| Task 5 | `Task05_11_PITR_Boards.jpg` | Point-in-time recovery on for `classboard-boards` |
| Task 5 | `Task05_12_PITR_Users.jpg` | Point-in-time recovery on for `classboard-users` |
| Task 9 | `Task09_01_LaunchTemplate_AMI.png` | Launch Template `classboard-lt` using Amazon Linux 2023 x86_64, `t3.micro`, `app-sg`, 8 GiB storage |
| Task 9 | `Task09_04_LaunchTemplate_UserData.png` | IMDSv2 required (`V2 only`, hop limit 2) and `deploy/user-data.sh` startup script |
| Task 9 | `Task09_05_Single_Instance_Verified.png` | First EC2 instance verified via Session Manager: `/health` OK, real instance ID and AZ, `DynamoDB: pass`, `S3: pass` |
| Task 10 | `Task10_01_TargetGroup_Review.png` | Target Group `classboard-tg` (HTTP `8000`, `/health` every 15s, 2/2 thresholds, 5s timeout, code `200`, 0 manual targets) |
| Task 10 | `Task10_08_ASG_2of2_Healthy.png` | Auto Scaling Group `classboard-asg` (`classboard-lt` Latest, min 2, desired 2, max 4, `2/2 Healthy`) |
| Task 10 | `Task10_09_TargetGroup_2_Healthy_MultiAZ.jpg` | `classboard-tg` attached to `classboard-alb` with 2 Healthy targets across `us-east-1a` and `us-east-1b` |
| Task 10 | `Task10_10_ALB_Active_Details.jpg` | Internet-facing `classboard-alb` Active across `us-east-1a` and `us-east-1b`, HTTP `80` forwarding to `classboard-tg` |
| Task 10 | `Task10_11_LiveApp_ALB_us-east-1b.png` | Live ClassBoard login page served via `classboard-alb` showing `us-east-1b` instance ID in the footer |
| Task 10 | `Task10_12_LiveApp_ALB_us-east-1a.png` | Live ClassBoard login page served via `classboard-alb` showing `us-east-1a` instance ID in the footer |
| Task 10 | `Task10_13_ASG_Scaling_Policy.jpg` | Target tracking policy: keep average CPU at 50% |
| Task 10 | `Task10_14_ASG_Settings_CLI.jpg` | Min 2, desired 2, max 4, load balancer health checks, 300-second grace period. Also shows that the alarm topic had no subscriptions |
| Task 11 | `Task11_01_StartSession_Script.jpg` | First run of `infra/start-session.sh` on AWS, finished without errors |
| Task 11 | `Task11_02_TargetGroup_2_Healthy.jpg` | 2 healthy targets, one in each Availability Zone, after the script ran |
| Task 11 | `Task11_03_Alarms.jpg` | The three ClassBoard alarms in the OK state, and the two that Auto Scaling made for itself |
| Task 11 | `Task11_04_Dashboard_First_Data.jpg` | `ClassBoard` dashboard with its first few minutes of data |
| Task 11 | `Task11_05_EndSession_Script.jpg` | First run of `infra/end-session.sh` on AWS, finished without errors |
| Task 11 | `Task11_06_State_After_Shutdown.jpg` | No servers or load balancer left, and the tables, bucket, secret key name, alarm topic, target group, launch template, VPC, alarms and dashboard still there |
| Task 11 | `Task11_07_StartSession_After_Shutdown.jpg` | `infra/start-session.sh` bringing the site back after a full shutdown |
| Task 11 | `Task11_08_State_After_Second_Shutdown.jpg` | No servers or load balancer left after the second session, and everything else still there |
| Task 12 | `Task12_01_Real_Phone_Board.png` | The test board on a real Android phone over 5G, through the load balancer |
| Task 12 | `Task12_02_Copy_Link.jpg` | "Link copied" after clicking Copy link, with the app on a laptop |
| Test 1 | `Test1_01` to `Test1_05` (`.jpg`), `Test1_06_Export.csv` | Connectivity: `/diagnostics`, the test item and object, the board open and closed, and the CSV export |
| Test 2 | `Test2_01` to `Test2_06` (`.jpg`) | Data persistence: 5 notes before, during and after a server is deleted, health timeline, activity history |
| Test 3 | `Test3_01` to `Test3_08` (`.jpg`) | Failover: app stopped, target unhealthy, recovery, the alarm that stayed at OK, activity history, final state, dashboard |
| Test 3 | `Test3_09` to `Test3_17`, `Test3_20` (`.jpg`) | Alarm emails: the quick test (`09` to `11`), then the full test with server replacement paused (`12` to `17`, and the email in `20`). There is no `18` or `19` |
| Test 4 | `Test4_01` to `Test4_03` (`.jpg`) | Scale-out: 3 healthy targets, the activity history, and the board answered by the new server |
| Test 4 | `Test4_04_Locust_Charts.jpg`, `Test4_05` and `Test4_06` (`.png`), `Test4_Locust_Report.html` | Load test charts, terminal output and full report |
| Test 4 | `Test4_07` to `Test4_09` (`.jpg`) | Scale-in: the activity history, the dashboard for the whole test, and the same history in CloudShell |
| Test 5 | `Test5_01` to `Test5_05` (`.jpg`) | Restore: notes before and after deletion, the restore, and the restored table next to the live one |
| Test 5 | `Test5_06`, `Test5_07` (`.jpg`) | The tables before and after the restored copy was deleted |

Times and results for the tests are in `docs/test-results.md`.
