# ClassBoard AWS Infrastructure Setup — Implementation Handoff for Group Report

This document records the exact step-by-step order used to set up and verify ClassBoard on AWS (`us-east-1`), **why each phase had to happen before the next**, the exact resource settings configured, real problems encountered and fixed, and the matching Git commits and evidence screenshots in `docs/evidence/`.

> **Testing Honesty Note for the Report:** Every AWS resource in Tasks 3, 4, 5, 9, and 10 was built and verified **live in AWS (`us-east-1`)** via the AWS Management Console, Session Manager, and live browser requests. The corresponding Bash scripts (`infra/network.sh`, `infra/data.sh`, `infra/deploy.sh`, `infra/start-session.sh`, `infra/end-session.sh`) mirror the verified Console configuration and all passed `bash -n` syntax checks (with `network.sh` and `data.sh` also tested on `moto`, while `deploy.sh`, `start-session.sh`, and `end-session.sh` are ready for live CloudShell runs).

---

## 1. Setup Sequence & Dependency Map (Why Things Were Built in This Order)

```text
Phase 1: Learner Lab Service Check (Task 3)
   │  Confirms SSM Session Manager & KMS SecureString work before designing SGs/secrets
   ▼
Phase 2: VPC, Multi-AZ Subnets, Gateway Endpoints & Security Groups (Task 4)
   │  EC2, ALB, Target Group, and ASG all require VPC, subnet, and SG IDs at creation time
   │  (Sub-order: VPC + Subnets + IGW + Route Table + Gateway Endpoints → alb-sg → app-sg → alb-sg egress)
   ▼
Phase 3: DynamoDB Tables, Private S3 Bucket, SSM Secret & SNS Topic (Task 5)
   │  Flask reads /classboard/secret-key at startup (crashes if missing) and writes to DynamoDB/S3;
   │  SNS topic ARN must exist before CloudWatch alarms are created later
   ▼
Phase 4: EC2 Startup Script, Launch Template & Single-EC2 Test (Tasks 7 & 9)
   │  Proves user-data.sh, IMDSv2, SSM decryption, and DynamoDB/S3 endpoints on 1 isolated server
   │  BEFORE Auto Scaling starts automatically terminating/replacing unhealthy nodes
   ▼
Phase 5: Target Group → ALB → Multi-AZ Auto Scaling Group (Task 10)
   │  Strict sub-order: Target Group first (needed by ALB listener), ALB second (activates TG health
   │  checks), ASG third (attaches to TG and launches 2 balanced Multi-AZ instances)
   ▼
Phase 6: Monitoring (Task 11) + Session Start/End Cost Control
      CloudWatch alarms & dashboard require existing ALB, TG, ASG, and SNS ARNs;
      ALB is deleted between sessions to avoid idle credit drain, then recreated via start-session.sh
```

---

## 2. Phase 1 — Learner Lab Capability Check (Task 3)

### Why This Came First
AWS Academy Learner Lab restricts several IAM and account features (for example, custom IAM roles and IAM users cannot be created). Before designing security group rules or secret loading, we needed to verify two critical capabilities live in `us-east-1`:
1. Whether EC2 instances using `LabInstanceProfile` could be accessed through **AWS Systems Manager Session Manager** without opening inbound SSH port 22.
2. Whether `LabInstanceProfile` had KMS permissions to decrypt **SSM Parameter Store `SecureString`** values (otherwise we would have had to fall back to plain `String` parameters).

### Exact Steps Executed
1. Created a temporary SSM parameter `/classboard/test-key` (`Standard`, `SecureString`, default KMS key `alias/aws/ssm`).
2. Launched a temporary `t3.micro` Amazon Linux 2023 EC2 instance with `LabInstanceProfile` attached and no SSH access needed.
3. Connected via **EC2 → Connect → Session Manager** directly in the browser.
4. Verified KMS decryption inside the instance:
   ```bash
   aws ssm get-parameter --name /classboard/test-key --with-decryption --region us-east-1
   ```
   Confirmed it returned `"Type": "SecureString"` and `"Value": "test123456"`.
5. Deleted the temporary test EC2 instance and `/classboard/test-key` parameter so no stray resources remained.

### Architectural Decision Locked In
- **Zero-SSH administration:** Session Manager became our primary shell method (`vockey` key pair kept in the Launch Template strictly as an emergency backup).
- **Encrypted secrets:** Confirmed `/classboard/secret-key` could safely use `SecureString`.
- **Evidence:** `docs/evidence/Task03_04_SSM_SessionManager_SecureString_Verified.png` | **Commit:** `d757c65` (`docs/work-log.md`).

---

## 3. Phase 2 — Custom VPC, Multi-AZ Subnets, Gateway Endpoints & Security Groups (Task 4)

### Why This Came Before Compute, ALB, and Auto Scaling
- Every downstream compute and load balancing resource (`classboard-lt`, `classboard-tg`, `classboard-alb`, `classboard-asg`) must be bound to an existing VPC ID, Subnet IDs, and Security Group IDs.
- Provisioning the **S3 and DynamoDB Gateway Endpoints** on the route table *before* launching any server guarantees that from the first boot, all database queries and S3 uploads stay on the private AWS network instead of traversing the public internet.

### Exact Sub-Order & Configuration

#### Step 2.1 — VPC, Public Subnets, and Internet Gateway
- **VPC:** `classboard-vpc` (`10.0.0.0/16`), DNS resolution **enabled**, DNS hostnames **enabled**, tagged `Project=ClassBoard`.
- **Internet Gateway:** `classboard-igw`, attached to `classboard-vpc`.
- **Two Public Subnets across 2 AZs (0 private subnets, 0 NAT Gateways):**
  - `classboard-subnet-public1-us-east-1a` — `10.0.1.0/24` (`us-east-1a`)
  - `classboard-subnet-public2-us-east-1b` — `10.0.2.0/24` (`us-east-1b`)
  - **Auto-assign public IPv4 address** enabled on both subnets.
- **Why public subnets with no NAT Gateway?** A single NAT Gateway in `us-east-1` costs ~$32/month (~$65/month for Multi-AZ), which would blow the $10 project target budget. Enabling auto-assign public IPv4 on public subnets lets EC2 instances pull OS packages, clone GitHub, and reach SSM endpoints through the free IGW, while tight security group chaining blocks all direct inbound internet traffic to EC2.

#### Step 2.2 — Route Table & Free VPC Gateway Endpoints
- **Route Table:** `classboard-rtb-public`, explicitly associated with both public subnets.
- **Gateway Endpoints (free — $0/hr and $0/GB):**
  - `classboard-vpce-s3` (`com.amazonaws.us-east-1.s3`) → adds prefix list `pl-63a5400a`
  - `classboard-ddb-endpoint` (`com.amazonaws.us-east-1.dynamodb`) → adds prefix list `pl-02cd2c6b`
- **Verified 4 Active Routes in `classboard-rtb-public`:**
  1. `10.0.0.0/16` → `local`
  2. `0.0.0.0/0` → `classboard-igw`
  3. `pl-63a5400a` (S3) → `classboard-vpce-s3`
  4. `pl-02cd2c6b` (DynamoDB) → `classboard-ddb-endpoint`
- Because AWS evaluates routes by **longest-prefix match**, S3 and DynamoDB API calls match the specific prefix lists rather than `0.0.0.0/0`, staying inside AWS's private backbone.

#### Step 2.3 — Security Groups (Circular Dependency Sub-Order!)
Because `alb-sg` outbound references `app-sg` AND `app-sg` inbound references `alb-sg`, they **had to be configured in 3 steps**:
1. **Create `alb-sg`** in `classboard-vpc`:
   - Inbound: `TCP 80` from `0.0.0.0/0` (public HTTP web users).
   - Outbound: **revoked default `All traffic 0.0.0.0/0`** (temporarily empty until `app-sg` exists).
2. **Create `app-sg`** in `classboard-vpc`:
   - Inbound: `TCP 8000` strictly from **`alb-sg` ID** (blocks all direct public probes to EC2; works dynamically as ASG changes EC2 IPs).
   - Outbound: **revoked default `All traffic 0.0.0.0/0`**, added **`TCP 443` to `0.0.0.0/0`** only (for GitHub, AL2023 repos, SSM Session Manager, Parameter Store, DynamoDB, and S3).
   - *Why no port 53 DNS rule?* AWS Security Groups do **not** filter traffic to the built-in VPC Route 53 Resolver (`10.0.0.2` / `169.254.169.253`), so keeping egress strictly at `TCP 443` works without opening port 53.
3. **Update `alb-sg` Outbound:**
   - Added outbound `TCP 8000` strictly to **`app-sg` ID**.
- Both tagged `Project=ClassBoard`. Inbound SSH port 22 is **not** opened anywhere.

### Real Challenges & Fixes in Phase 2
- **VPC Wizard S3 Endpoint Omission:** Creating `classboard-vpc` via the Console "VPC and more" wizard with 0 private subnets created `classboard-vpce-s3` without associating it to `classboard-rtb-public`, leaving only 3 routes instead of 4. Caught immediately by inspecting the route table; fixed manually under **VPC → Endpoints → `classboard-vpce-s3` → Route tables → Manage route tables** and verified all 4 routes became `Active`.
- **AWS CLI Egress Syntax Pitfall (`infra/network.sh`):** When scripting the Console setup, `aws ec2 authorize-security-group-egress` does not accept `--source-group` for SG-to-SG egress; fixed to `--ip-permissions` JSON with `UserIdGroupPairs` before committing.
- **Script & Evidence:** `infra/network.sh` (commit `97567d3`) | `Task04_01`, `Task04_06`, `Task04_07`, `Task04_08`.

---

## 4. Phase 3 — Data Tables, Private S3 Bucket, Secret Key & SNS Topic (Task 5)

### Why This Came Before Launching Any EC2 Instance
- On startup, Flask calls SSM `GetParameter` on `/classboard/secret-key` (Gunicorn fails immediately if the parameter does not exist).
- Once booted, `/register` writes to `classboard-users`, boards use `classboard-boards` + `owner-index`, notes use `classboard-notes`, and `/diagnostics` tests both `classboard-notes` and `classboard-exports-g15-2026`.
- Similarly, `classboard-alarms` (SNS) must exist before CloudWatch alarms in Task 11 can attach to its topic ARN.

### Exact Configuration Built

#### Step 3.1 — DynamoDB Tables (All On-Demand `PAY_PER_REQUEST`, PITR ON, Tagged `Project=ClassBoard`)
| Table Name | Partition Key | Sort Key | Global Secondary Index | PITR Backups |
| :--- | :--- | :--- | :--- | :--- |
| `classboard-users` | `email` (String) | — | None | Enabled |
| `classboard-boards` | `board_id` (String) | — | `owner-index` (PK `owner_email` S, SK `created_at` S, Projection `ALL`) | Enabled |
| `classboard-notes` | `board_id` (String) | `note_id` (String) | None | Enabled |

- *Why On-Demand instead of RDS or Provisioned DynamoDB?* Zero idle hourly charge (unlike RDS), automatic scaling for bursty classroom polls, and key-based access patterns match DynamoDB cleanly. PITR enables Test 5 (point-in-time table restore).

#### Step 3.2 — Private S3 Bucket (`classboard-exports-g15-2026`, `us-east-1`)
- **Object Ownership:** ACLs disabled (Bucket owner enforced).
- **Block Public Access:** All 4 public access blocks **ON**.
- **Versioning:** **Enabled** (protects against accidental overwrites).
- **Default Encryption:** **SSE-S3 (`AES256`)** with **Bucket Key Enabled**.
- **Bucket Policy (`DenyNonHTTPSRequests`):** Explicitly denies all `s3:*` actions on the bucket and objects whenever `aws:SecureTransport == "false"`, enforcing TLS in transit.
- **Lifecycle Rule (`expire-exports-30d`):** Expires current object versions after **30 days** and permanently deletes noncurrent versions after **1 day** *(changed from 7 days in the submitted design to 30 days so test exports remain visible through the viva window)*.
- **Tag:** `Project=ClassBoard`.

#### Step 3.3 — SSM Parameter Store Secret (`/classboard/secret-key`)
- **Tier:** `Standard` (free) | **Type:** `SecureString` | **KMS Key:** `alias/aws/ssm`.
- **Value:** 64-character cryptographically random hex string generated locally via `python -c "import secrets; print(secrets.token_hex(32))"` (never stored in Git).
- **Why Parameter Store?** Every Gunicorn worker on every EC2 instance across both AZs reads the exact same signing key at startup, so signed Flask session cookies work seamlessly across any instance without load balancer sticky sessions.

#### Step 3.4 — SNS Alarm Topic (`classboard-alarms`)
- **Type:** `Standard` | **Tag:** `Project=ClassBoard`.
- **Subscriptions:** Email protocol subscriptions added for team members (each member must click *Confirm subscription* in their inbox).

### Real Challenges & Fixes in Phase 3
- **4-Hour Learner Lab Session Timeout:** The lab expired between creating `classboard-users` and `classboard-boards`. Restarted the lab, waited for the green `AWS` indicator, opened a fresh Console tab, confirmed `classboard-users` persisted cleanly, and completed `classboard-boards` and `classboard-notes`.
- **S3 Access Analyzer Preview Banner:** When saving the HTTPS-only bucket policy, the Console displayed an error stating the lab role was not authorized for `access-analyzer:ValidatePolicy`. Verified this only affects the optional IAM Access Analyzer preview tool; clicking **Save changes** still applied the bucket policy cleanly.
- **Script & Evidence:** `infra/data.sh` (commit `f02ece8`) | `Task05_01` through `Task05_08` *(note: `/classboard/secret-key` value excluded from screenshots)*.

---

## 5. Phase 4 — EC2 Startup Script, Launch Template & Single-Instance Check (Tasks 7 & 9)

### Why Test 1 Isolated EC2 Instance BEFORE Creating the ALB & Auto Scaling Group
If a bug exists in `deploy/user-data.sh`, `requirements.txt`, systemd, IMDSv2, or SSM decryption, testing inside an Auto Scaling Group causes ASG to mark instances unhealthy and terminate them before logs can be inspected. Validating **one standalone instance** launched from `classboard-lt` first isolates bootstrap errors and proves the entire app ↔ DynamoDB ↔ S3 ↔ SSM pipeline before scaling out.

### Exact Configuration Built

#### Step 4.1 — EC2 Startup Script (`deploy/user-data.sh`)
- Runs automatically on first boot via `cloud-init` with `set -euxo pipefail`:
  1. Installs `git`, `python3.11`, and `python3.11-pip` via `dnf`.
  2. Shallow-clones `--branch deploy` from `https://github.com/wenPen20/ClassBoard.git` into `/opt/classboard`.
  3. Creates `/opt/classboard/venv` and installs pinned dependencies from `requirements.txt`.
  4. Writes `/etc/systemd/system/classboard.service` running as non-root `ec2-user` with `AWS_DEFAULT_REGION=us-east-1`, `CLASSBOARD_BUCKET=classboard-exports-g15-2026`, `ExecStart=/opt/classboard/venv/bin/gunicorn --workers 2 --bind 0.0.0.0:8000 app:app`, and `Restart=on-failure`.
  5. Runs `systemctl daemon-reload` and `systemctl enable --now classboard`.

#### Step 4.2 — Launch Template (`classboard-lt`, Version 1)
- **AMI:** Amazon Linux 2023 x86_64 (`kernel-6.18`).
- **Instance type:** `t3.micro` (2 vCPUs, 1 GiB RAM).
- **Key pair:** `vockey` (backup only; primary shell is Session Manager).
- **Network settings:** Subnet intentionally left as *"Don't include in launch template"* so the Auto Scaling Group can place instances evenly across both AZ subnets; Security Group set to **`app-sg`**.
- **Storage:** `8 GiB gp3`, **Delete on termination: Yes**.
- **Tags:** `Project=ClassBoard` applied to **Instances** and **Volumes**.
- **Advanced details:**
  - IAM instance profile: **`LabInstanceProfile`**
  - Detailed CloudWatch monitoring: **Enabled** (1-minute CPU metrics so scaling reacts quickly instead of waiting for 5-minute basic metrics)
  - Metadata accessible: **Enabled**, Metadata version: **V2 only (IMDSv2 token required)**, **Hop limit: `2`** (mitigates SSRF credential theft while allowing Flask to read its real EC2 Instance ID and AZ at boot)
  - User data: contents of `deploy/user-data.sh`.

#### Step 4.3 — Live Single-Instance Verification (via Session Manager)
1. Launched 1 test instance from `classboard-lt` into `classboard-subnet-public1-us-east-1a` (`app-sg` inherited; public IP inherited from subnet setting).
2. Waited ~3 minutes for `cloud-init` installation to complete.
3. Because `app-sg` blocks direct browser traffic on port 8000, connected via **SSM Session Manager** and ran 4 local verification commands:
   - `curl -s localhost:8000/health` → returned `{"status":"ok"}`
   - `curl -s localhost:8000/login | grep 'class="server"'` → returned real EC2 instance ID and `us-east-1a` (proving IMDSv2 worked)
   - `curl -s -o /dev/null -c /tmp/c.txt -d 'email=...&display_name=Sean&password=...' localhost:8000/register` → succeeded and saved session cookie (proving `/classboard/secret-key` decryption + write to `classboard-users`)
   - `curl -s -b /tmp/c.txt localhost:8000/diagnostics | grep -E 'pass|fail'` → returned **`DynamoDB: pass`** and **`S3: pass`**
4. **Terminated the single test instance** immediately afterwards so it would not remain an unmanaged orphan outside the Auto Scaling Group burning lab credits.
- **Commits & Evidence:** `3e07cfd`, `dd3aacf` (`deploy/user-data.sh`) | `Task09_01`, `Task09_04`, `Task09_05`.

---

## 6. Phase 5 — Target Group, ALB & Multi-AZ Auto Scaling Group (Task 10)

### Why This Strict 3-Step Sub-Order Matters
1. **Target Group (`classboard-tg`) first:** Creating the ALB listener (`HTTP:80 → Forward`) requires an existing Target Group ARN. We leave registered targets at **0** because Auto Scaling manages registration dynamically.
2. **Application Load Balancer (`classboard-alb`) second:** A Target Group does not perform health checks until attached to a Load Balancer listener. Creating the ALB before the ASG ensures health probing begins immediately as soon as ASG launches targets.
3. **Auto Scaling Group (`classboard-asg`) third:** Attaches to the already-active `classboard-tg`, spins up 2 instances across `us-east-1a` and `us-east-1b`, registers both automatically, and runs ELB health checks.

### Exact Configuration Built

#### Step 5.1 — Target Group (`classboard-tg`)
- **Target type:** `Instances` | **Protocol : Port:** `HTTP : 8000` | **IPv4** | **HTTP1** | **VPC:** `classboard-vpc`.
- **Health checks:** Protocol `HTTP`, Path **`/health`** (returns HTTP 200 without touching DynamoDB/S3), Interval **`15s`**, Timeout **`5s`**, Healthy threshold **`2`**, Unhealthy threshold **`2`**, Success code **`200`**.
  - *Timing effect:* A newly booted server enters rotation after 30s of passing checks; a crashed Gunicorn server is isolated from user traffic within 15–30s.
- **Registered targets:** `0` manually registered | **Tag:** `Project=ClassBoard`.

#### Step 5.2 — Application Load Balancer (`classboard-alb`)
- **Scheme:** `Internet-facing` | **IPv4** | **VPC:** `classboard-vpc`.
- **Network mapping:** Both public subnets (`us-east-1a` and `us-east-1b`).
- **Security groups:** **`alb-sg` only** (`default` removed).
- **Listener:** `HTTP : 80` → Forward 100% to **`classboard-tg`** (Target group stickiness **OFF** so requests balance evenly across AZs).
- **Paid add-ons:** WAF, CloudFront, Global Accelerator all unchecked.
- **Tag:** `Project=ClassBoard`.

#### Step 5.3 — Auto Scaling Group (`classboard-asg`)
- **Launch template:** `classboard-lt`, Version **`Latest`**.
- **Network:** `classboard-vpc`, both public subnets (`us-east-1a` & `us-east-1b`), Balanced best effort.
- **Load balancing:** Attached to existing Target Group **`classboard-tg`**.
- **Health checks:** **ELB health checks turned ON** (alongside default EC2 checks, so application crashes trigger automatic server replacement even if Linux stays up); **Health check grace period: `300s`** (protects booting instances during their ~3-minute `user-data.sh` setup).
- **Capacity:** Desired **`2`**, Min **`2`**, Max **`4`**.
- **Scaling policy:** **Target tracking scaling policy** on **`Average CPU utilization` = `50%`**, **Estimated instance warmup = `300s`**, Scale-in enabled.
- **Additional settings:** **CloudWatch group metrics collection: Enabled** (1-minute granularity).
- **Tags:** `Project=ClassBoard` (`Tag new instances: Yes`).

### Live Multi-AZ Verification
1. Waited ~3–4 minutes after creating `classboard-asg`.
2. Confirmed **`classboard-asg`** reached `At desired capacity` (`2/2 Healthy`).
3. Confirmed **`classboard-tg`** showed **2 Healthy targets**: one in `us-east-1a` and one in `us-east-1b`.
4. Confirmed **`classboard-alb`** reached `Active` status and opened `http://<alb-dns>/login` in a web browser.
5. Reloaded the page repeatedly and confirmed both `us-east-1a` and `us-east-1b` Instance IDs alternated cleanly in the footer.

### Real Console Quirks Noted in Phase 5
- **Stale Target Group Preview Pane:** On the Target Groups list screen, selecting `classboard-tg` showed a cached `"No registered targets"` preview even after `classboard-asg` reported `2/2 Healthy`. Clicking directly into the `classboard-tg` details page immediately displayed both healthy targets across both AZs.
- **Console Layout Change:** AWS relocated the *"Enable group metrics collection within CloudWatch"* checkbox out of ASG Wizard Step 3 into Step 4 under *Additional settings*.
- **Script & Evidence:** `infra/deploy.sh` (commit `b34b2f8`, includes optional `CLASSBOARD_BUCKET` override for cross-account practice) | `Task10_01`, `Task10_08`, `Task10_09`, `Task10_10`, `Task10_11`, `Task10_12`.

---

## 7. Phase 6 — Session Cost Control & Handoff to Monitoring / Testing

### Why Session Teardown Scripts Are Required
Learner Lab halts EC2 instances automatically after 4 hours, **but an Application Load Balancer keeps billing (~$0.54–$1.00/day) even while the lab is off**. Leaving `classboard-alb` up between development sessions would waste budget unnecessarily.

### Session Lifecycle Workflow (`infra/end-session.sh` & `infra/start-session.sh`)
- **End of session (`bash infra/end-session.sh`):**
  1. Scales `classboard-asg` to `min=0, desired=0` (terminates running EC2 nodes).
  2. Deletes `classboard-alb` (unless `--keep-alb` is passed — use `--keep-alb` from final submission until after the viva so the report URL never changes).
  3. Keeps `classboard-tg`, `classboard-lt`, `classboard-asg`, VPC, DynamoDB tables, S3 bucket, SSM secret, and SNS topic intact at ~$0 idle cost.
- **Start of next session (`bash infra/start-session.sh`):**
  1. Re-creates `classboard-alb` (`alb-sg`, both public subnets, `HTTP:80 → classboard-tg`) on the existing Target Group (or reuses it if already running).
  2. Scales `classboard-asg` back to `min=2, desired=2`.
  3. Automatically invokes **`bash infra/monitoring.sh`** so CloudWatch alarms (`classboard-unhealthy-host`, `classboard-app-errors`) and the `ClassBoard` dashboard update to the newly created ALB's ARN/ID.
  4. Prints the live `http://<new-alb-dns>` URL (wait ~3–4 minutes for both Multi-AZ instances to become healthy).
- **Important Deployment Reminder:** EC2 instances clone the `deploy` branch once at launch. Whenever code fixes are pushed to `deploy`, trigger an **Auto Scaling Instance Refresh** on `classboard-asg` so running instances pull the updated code.
- **Commit:** `e4617f7` (`infra/start-session.sh`, `infra/end-session.sh`).

---

## 8. Quick Reference for Report Writing (Resources, Scripts, Commits & Evidence)

| Phase / Task | AWS Resources Built & Verified | Automation Script | Git Commit (`Manifer`) | Key Screenshots in `docs/evidence/` |
| :--- | :--- | :--- | :--- | :--- |
| **Task 3** — Lab Check | Temporary EC2 + SSM Session Manager + KMS `SecureString` check (cleaned up) | — | `d757c65` | `Task03_04_SSM_SessionManager_SecureString_Verified.png` |
| **Task 4** — Network | `classboard-vpc` (`10.0.0.0/16`), 2 public subnets (`1a`/`1b`), `classboard-igw`, `classboard-rtb-public` (4 routes), `classboard-vpce-s3`, `classboard-ddb-endpoint`, `alb-sg`, `app-sg` | `infra/network.sh` | `97567d3` | `Task04_01`, `Task04_06`, `Task04_07`, `Task04_08` |
| **Task 5** — Data & Secrets | `classboard-users`, `classboard-boards` (+ `owner-index`), `classboard-notes` (all On-Demand + PITR); S3 `classboard-exports-g15-2026` (private, SSE-S3, versioned, HTTPS policy, 30d lifecycle); SSM `/classboard/secret-key` (`SecureString`); SNS `classboard-alarms` | `infra/data.sh` | `f02ece8` | `Task05_01`, `Task05_02`, `Task05_03`, `Task05_04`, `Task05_05`, `Task05_06`, `Task05_08` |
| **Tasks 7 & 9** — Compute & Single EC2 Test | `deploy/user-data.sh`, `classboard-lt` (AL2023, `t3.micro`, `8 GiB gp3`, `LabInstanceProfile`, detailed monitoring, IMDSv2 hop limit 2); verified 1 EC2 via Session Manager then terminated | `deploy/user-data.sh`, `infra/deploy.sh` | `3e07cfd`, `dd3aacf`, `b34b2f8` | `Task09_01`, `Task09_04`, `Task09_05` |
| **Task 10** — Multi-AZ ALB & ASG | `classboard-tg` (`HTTP:8000`, `/health` 15s), `classboard-alb` (`HTTP:80`), `classboard-asg` (2–4 nodes, ELB health checks, 300s grace, 50% CPU target tracking, CloudWatch group metrics) | `infra/deploy.sh` | `b34b2f8`, `feb527c`, `e7dfa64` | `Task10_01`, `Task10_08`, `Task10_09`, `Task10_10`, `Task10_11`, `Task10_12` |
| **Session Ops** — Cost Control | Scales `classboard-asg` 0↔2, deletes/recreates `classboard-alb` (`--keep-alb` for viva), auto-runs `infra/monitoring.sh` | `infra/start-session.sh`, `infra/end-session.sh` | `e4617f7` | — |
