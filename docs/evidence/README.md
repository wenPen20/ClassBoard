# ClassBoard AWS Evidence Screenshots

Curated AWS Console and live-app verification screenshots for Tasks 3, 4, 5, 9 and 10, named by task number. The `/classboard/secret-key` value is not included.

| Task | File | What it shows |
| --- | --- | --- |
| Task 3 | `Task03_04_SSM_SessionManager_SecureString_Verified.png` | Session Manager shell working without SSH and `aws ssm get-parameter --with-decryption` reading a `SecureString` parameter |
| Task 4 | `Task04_01_Create_VPC_Top.png` | `classboard-vpc` (`10.0.0.0/16`), 2 AZs (`us-east-1a`, `us-east-1b`), 2 public subnets, 0 private subnets and resource map preview |
| Task 4 | `Task04_06_Public_Route_Table_4_Routes.jpg` | `classboard-rtb-public` associated with 2 subnets and all 4 Active routes (`local`, IGW, S3 and DynamoDB Gateway Endpoints) |
| Task 4 | `Task04_07_Create_app-sg.jpg` | `app-sg` inbound TCP `8000` from `alb-sg` only, outbound HTTPS `443`, `Project=ClassBoard` tag |
| Task 4 | `Task04_08_Security_Groups_Done.jpg` | Both `alb-sg` and `app-sg` in `classboard-vpc` with outbound rule update confirmed |
| Task 5 | `Task05_01_DynamoDB_owner-index_GSI.png` | `owner-index` GSI (`owner_email` PK, `created_at` SK, Projection `All`) on `classboard-boards` |
| Task 5 | `Task05_02_DynamoDB_3_Tables_Active.png` | All 3 on-demand DynamoDB tables (`classboard-boards`, `classboard-notes`, `classboard-users`) Active with keys |
| Task 5 | `Task05_03_S3_Create_Bucket_Top.jpg` | Private S3 bucket `classboard-exports-g15-2026` in `us-east-1` with Block all public access enabled |
| Task 5 | `Task05_04_S3_Create_Bucket_Versioning_Encryption.jpg` | Bucket versioning enabled, `Project=ClassBoard` tag and SSE-S3 default encryption |
| Task 5 | `Task05_05_S3_Bucket_Policy.jpg` | `DenyNonHTTPSRequests` (`aws:SecureTransport == "false"`) bucket policy and Learner Lab Access Analyzer banner |
| Task 5 | `Task05_06_SSM_Secret_Key_Top.png` | `/classboard/secret-key` created as Standard `SecureString` with `alias/aws/ssm` (value hidden) |
| Task 5 | `Task05_08_SNS_Create_Topic.png` | `classboard-alarms` Standard SNS topic tagged `Project=ClassBoard` (email addresses hidden) |
| Task 9 | `Task09_01_LaunchTemplate_AMI.png` | Launch Template `classboard-lt` using Amazon Linux 2023 x86_64, `t3.micro`, `app-sg`, 8 GiB storage |
| Task 9 | `Task09_04_LaunchTemplate_UserData.png` | IMDSv2 required (`V2 only`, hop limit 2) and `deploy/user-data.sh` startup script |
| Task 9 | `Task09_05_Single_Instance_Verified.png` | First EC2 instance verified via Session Manager: `/health` OK, real instance ID and AZ, `DynamoDB: pass`, `S3: pass` |
| Task 10 | `Task10_01_TargetGroup_Review.png` | Target Group `classboard-tg` (HTTP `8000`, `/health` every 15s, 2/2 thresholds, 5s timeout, code `200`, 0 manual targets) |
| Task 10 | `Task10_08_ASG_2of2_Healthy.png` | Auto Scaling Group `classboard-asg` (`classboard-lt` Latest, min 2, desired 2, max 4, `2/2 Healthy`) |
| Task 10 | `Task10_09_TargetGroup_2_Healthy_MultiAZ.jpg` | `classboard-tg` attached to `classboard-alb` with 2 Healthy targets across `us-east-1a` and `us-east-1b` |
| Task 10 | `Task10_10_ALB_Active_Details.jpg` | Internet-facing `classboard-alb` Active across `us-east-1a` and `us-east-1b`, HTTP `80` forwarding to `classboard-tg` |
| Task 10 | `Task10_11_LiveApp_ALB_us-east-1b.png` | Live ClassBoard login page served via `classboard-alb` showing `us-east-1b` instance ID in the footer |
| Task 10 | `Task10_12_LiveApp_ALB_us-east-1a.png` | Live ClassBoard login page served via `classboard-alb` showing `us-east-1a` instance ID in the footer |
