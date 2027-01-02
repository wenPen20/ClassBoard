# ClassBoard AWS guide for the viva

This guide explains every part of our AWS setup, why we chose it, its weak spots, and the questions a lecturer may ask. It describes the setup as of 1 January 2027, in Sean's Learner Lab.

**To start a lesson, open a new chat in this project and paste:**

> Read docs/viva-aws-guide.md and teach me the next part that is not ticked. Follow the teaching rules in the file.

## Teaching rules (for the AI)

1. The student is Dylan, Security and Operations Engineer. They must be able to defend every part in the viva. Use plain words and explain each new term.
2. Teach one part at a time, then stop. Read `docs/action-plan.md` first, because the alarms and tests may have been done since this was written.
3. For each part: explain it, open the evidence screenshots with them, then ask the questions **one at a time**. Do not show the answers before they try. They are at the end of this file.
4. After each answer, say what was right, what was missing and how to say it better. Ask a follow-up if the answer was only memorised.
5. Tick the part below once they can explain it without looking.
6. No AWS access is needed. Do not create, change or delete anything on AWS during a lesson.

## Progress

- [ ] 1. Network
- [ ] 2. Security groups
- [ ] 3. DynamoDB
- [ ] 4. S3
- [ ] 5. Secret key and email topic
- [ ] 6. IAM
- [ ] 7. Launch template and startup script
- [ ] 8. Load balancer and Auto Scaling
- [ ] 9. Alarms and dashboard
- [ ] 10. Recovery and cost
- [ ] Mock viva: 10 mixed questions, no notes

## The whole system in one minute

1. A student opens the board. The request reaches the **load balancer** on port 80.
2. The load balancer passes it to one of at least two **servers** (EC2 instances) on port 8000. They are in two different data centre locations, called Availability Zones (AZs).
3. The server checks the signed cookie, then reads or writes notes in **DynamoDB**, the database.
4. The page asks for new notes every 5 seconds. The line at the bottom names the server that answered.
5. For an export, the server saves a CSV file in **S3** and returns a link that works for 5 minutes.
6. **Auto Scaling** replaces broken servers and adds more when they are busy. **CloudWatch** watches everything and sends emails through **SNS**.

The key idea is that **servers keep nothing**. Notes, accounts and files live elsewhere, so any server can be replaced at any time.

**How it was built.** Sean built parts 1 to 8 by hand in the AWS console. The scripts in `infra/` were written to match, so the setup can be repeated. By 1 January they had been run on moto, a pretend AWS on a laptop, but not on real AWS. Say this honestly if asked about infrastructure as code.

---

## Part 1: Network

| Piece | Plain meaning | Ours |
| --- | --- | --- |
| VPC | Our own private network inside AWS | `classboard-vpc`, `10.0.0.0/16` |
| Subnet | A slice of the network, in one AZ | `10.0.1.0/24` in us-east-1a, `10.0.2.0/24` in us-east-1b |
| Internet gateway | The door between the VPC and the internet | `classboard-igw` |
| Route table | Signposts that say where traffic goes next | `classboard-rtb-public`, 4 routes, used by both subnets |
| Gateway endpoint | A direct route to S3 or DynamoDB | One for each |

The 4 routes are `local` (inside the VPC), `0.0.0.0/0` to the internet gateway, and one each for S3 and DynamoDB. AWS picks the most specific route that matches.

**Why**

- **Two AZs:** if one location fails, the other still serves the site.
- **Public subnets:** a subnet is public because its route table sends `0.0.0.0/0` to an internet gateway. Servers in private subnets would need a NAT gateway to reach GitHub and Parameter Store. That costs about $33 a month, and our budget is $10.
- **Endpoints:** they are free, and database and file traffic does not depend on the internet gateway.

**Weak spots**

- Servers have public IP addresses, so the security groups are the only barrier. Private subnets would add a second one.
- Blocked traffic is not recorded. VPC Flow Logs would do that.

**Trap:** the endpoints do not replace a NAT gateway, because they only reach S3 and DynamoDB. Public IPs and the internet gateway are what let us avoid NAT.

**Real problem:** the console wizard created the S3 endpoint but did not connect it to the route table, so there were 3 routes instead of 4. Sean noticed and connected it by hand.

**Evidence:** `Task04_01`, `Task04_06`

**Questions**

- 1a. Your servers have public IPs. Why is that acceptable, and what would you change with a bigger budget?
- 1b. If someone deleted the `0.0.0.0/0` route, what would stop working, and what could a server still reach?

## Part 2: Security groups

A security group is a firewall around a resource. It is **stateful**, which means replies to allowed traffic are allowed automatically.

| Group | In | Out |
| --- | --- | --- |
| `alb-sg` (load balancer) | Port 80 from anywhere | Port 8000 to `app-sg` |
| `app-sg` (servers) | Port 8000 from `alb-sg` only | Port 443 to anywhere |

**Why**

- **Rules name a group, not an address.** Servers come and go with new addresses, and the rule still works.
- **The default "allow all outbound" rule was removed.** Servers can only use HTTPS, for GitHub, packages and AWS services.
- **No port 22.** We use Session Manager. The server connects out to AWS on port 443, so nothing has to be opened.
- **No rule for DNS.** Security groups do not filter traffic to the VPC's own DNS server.

The groups refer to each other, so they were built in order: `alb-sg`, then `app-sg`, then the outbound rule on `alb-sg`.

**Weak spots**

- Port 443 is open to any address. A hacked server could still send data out.
- The site uses HTTP, so a password could be read on a shared network. HTTPS needs a certificate for a domain name, and we do not have one. We use test accounts only.

**Evidence:** `Task04_07`, `Task04_08`

**Questions**

- 2a. What happens if I open a server's public IP on port 8000 in my browser, and why?
- 2b. How do you log in to a server when port 22 is closed?

## Part 3: DynamoDB

DynamoDB is a NoSQL database that AWS runs for us. You look items up by key instead of joining tables.

| Table | Partition key | Sort key | Index |
| --- | --- | --- | --- |
| `classboard-users` | `email` | | |
| `classboard-boards` | `board_id` | | `owner-index`: `owner_email`, then `created_at` |
| `classboard-notes` | `board_id` | `note_id` | |

- The **partition key** decides where an item is stored. The **sort key** orders items that share it.
- `note_id` starts with the time in milliseconds, so one query returns a board's notes in order.
- `owner-index` is a second way to look up the same data. It answers "which boards does this owner have?"

**Why**

- **DynamoDB, not RDS:** we only look things up by key, and it costs almost nothing when idle. RDS charges for every hour it runs.
- **On-demand billing:** we pay per request, which suits a class that is busy for an hour and then quiet.
- **Strongly consistent reads for notes:** they always return the latest data, so a new note never flickers off the screen. They cost twice as much as normal reads.
- **Conditional writes for users and boards:** two people cannot overwrite the same email or board code.
- **Point-in-time recovery (PITR):** we can restore a table to any second in the last 35 days, up to about 5 minutes ago. It always creates a **new** table.

**Weak spots**

- There are no links between tables, so the app must delete a board's notes itself.
- An index updates slightly after its table, so the board list can be a moment behind.
- Deletion protection is off on all three tables. Turning it on would be free.

**Evidence:** `Task05_01`, `Task05_02`

**Questions**

- 3a. Why did you choose DynamoDB instead of a relational database?
- 3b. Someone deletes a board's notes by mistake. How do you get them back, and what are the limits?

## Part 4: S3

S3 stores files, which it calls objects, in a bucket. Ours is `classboard-exports-g15-2026`. It holds CSV exports under `exports/`.

| Setting | Value | What it does |
| --- | --- | --- |
| Block Public Access | All on | Nobody can make a file public by accident |
| Encryption | SSE-S3 | Files are encrypted when stored |
| Bucket policy | Deny if not HTTPS | Files are encrypted on the way |
| Versioning | On | A replaced or deleted file is kept as an old version |
| Lifecycle rule | 30 days, old versions 1 day | Old exports delete themselves |

**Why**

- **S3, not the server's disk:** files on a server are lost when it is replaced, and the other server cannot see them.
- **Presigned links:** the server signs a link with its own permission, and the browser downloads straight from S3. The link stops working after 5 minutes. The bucket stays private.

**Weak spots**

- Anyone who gets the link within 5 minutes can use it.
- "Bucket Key" is turned on, but it only helps with KMS encryption. We use SSE-S3, so it does nothing.

**Real problem:** saving the policy showed a red Access Analyzer error. The lab blocks that optional checker, but the policy was saved.

**Evidence:** `Task05_03`, `Task05_04`, `Task05_05`

**Questions**

- 4a. The bucket blocks all public access. So how can a lecturer download an export?
- 4b. Why not save the CSV on the server?

## Part 5: Secret key and email topic

**Parameter Store** keeps small settings and secrets. `/classboard/secret-key` is a `SecureString`, which means it is encrypted with a KMS key. Each server reads it once, when the app starts.

The key **signs** login cookies. Signing proves that a cookie was not changed. It does not hide what is inside.

**SNS** sends messages. The alarms publish to the topic `classboard-alarms`, and SNS emails everyone subscribed to it. Each person must click the confirmation link first.

**Why**

- **Every server needs the same key.** Otherwise a cookie signed by one server would be rejected by the other, and users would be logged out at random.
- **Not in the code:** our GitHub repository is public. Anyone with the key could make a cookie and log in as any owner.
- **Parameter Store, not Secrets Manager:** the standard tier is free, and we do not need automatic key changes.

**Weak spots**

- The key is never changed. Changing it would log everyone out, and every server would need a restart.

**Evidence:** `Task05_06`, `Task05_08`, `Task03_04`

**Questions**

- 5a. What would users notice if each server had its own key?
- 5b. What could someone do if they got the secret key?

## Part 6: IAM

IAM decides who can do what in AWS.

| Term | Plain meaning | Ours |
| --- | --- | --- |
| Policy | A list of allowed actions | Managed by the lab |
| Role | An identity that hands out temporary credentials | `LabRole` |
| Instance profile | The holder that attaches a role to a server | `LabInstanceProfile` |

The app never sees a password or access key for AWS. The boto3 library asks the server's **metadata service** (`169.254.169.254`) for temporary credentials, which AWS replaces automatically.

We require **IMDSv2**. The caller must request a token first, which blocks a common attack where a website is tricked into reading this address.

**Why**

- **A role, not access keys:** there is nothing to leak in the code, and the credentials expire.
- **LabRole:** the Learner Lab does not let students create their own roles.

**Weak spots**

- **LabRole allows more than we need.** This breaks least privilege, the rule of giving only the permissions required. In a normal account we would allow only these:

| Service | Actions |
| --- | --- |
| DynamoDB, `classboard-*` tables | `GetItem`, `PutItem`, `UpdateItem`, `DeleteItem`, `Query` |
| S3, `exports/` only | `PutObject`, `GetObject` |
| Parameter Store, `/classboard/` only | `GetParameter` |

  Session Manager needs its own AWS policy as well.
- The metadata hop limit is 2. That is for containers, which we do not use, so 1 would be tighter.

**Evidence:** `Task09_04` (IMDSv2), `Task09_05` (the role working)

**Questions**

- 6a. How does your app get permission to use DynamoDB without any keys in the code?
- 6b. Does your setup follow least privilege?

## Part 7: Launch template and startup script

A **launch template** is the recipe for a server. Ours is `classboard-lt`: Amazon Linux 2023 (kernel 6.18), `t3.micro`, 8 GB gp3 disk, `app-sg`, `LabInstanceProfile`, IMDSv2 and detailed monitoring. The subnet is left out on purpose, so Auto Scaling can choose the AZ.

The **startup script** (`deploy/user-data.sh`) runs once, at first boot:

1. Installs Git and Python 3.11.
2. Downloads the `deploy` branch from GitHub.
3. Installs the Python packages at fixed versions.
4. Creates a system service that runs Gunicorn with 2 workers on port 8000, as the normal user `ec2-user`.
5. Starts it.

**`main` and `deploy`:** `main` holds our latest work. `deploy` holds the version the servers download. We copy `main` to `deploy` when it is ready, so unfinished work never reaches the site.

**Why**

- **No manual setup:** Auto Scaling can build a working server by itself.
- **t3.micro:** 1 GB of memory is enough for a small Python app, and it is cheap.
- **Detailed monitoring:** sends CPU figures every minute instead of every 5, so scaling reacts faster.
- **One server was tested first.** Auto Scaling would have kept replacing a broken one before anyone could read its logs.

**Weak spots**

- A new server takes about 3 minutes and needs GitHub and the Python package site to be up. A ready-made image (AMI) would start faster and remove that risk.
- Running servers do not pick up new code. They must be replaced with an **instance refresh**.
- App logs stay on the server and are lost when it is replaced. Sending them to CloudWatch Logs would fix that.

**Evidence:** `Task09_01`, `Task09_04`, `Task09_05`

**Questions**

- 7a. You push a fix to GitHub. How does it reach the live site?
- 7b. What happens if GitHub is down when Auto Scaling needs a new server?

## Part 8: Load balancer and Auto Scaling

| Piece | Job | Key settings |
| --- | --- | --- |
| `classboard-alb` | Receives every request and shares them out | Port 80, both AZs |
| `classboard-tg` (target group) | The list of servers and their health | Port 8000, `/health` every 15 s, 2 failures = unhealthy |
| `classboard-asg` (Auto Scaling group) | Keeps the right number of servers | Min 2, desired 2, max 4 |

- **Scaling rule:** keep average CPU near 50%, like a thermostat. Adding a server takes about 3 minutes of high CPU. Removing one takes about 15 minutes of low CPU, so it does not jump up and down.
- **Health check type ELB:** a server is replaced when the **app** stops answering, not only when the machine dies.
- **Grace period, 300 seconds:** a new server has time to install the app before it is judged.

**Why**

- **Application Load Balancer:** it understands web requests, so it can count the errors the app returns. A Network Load Balancer works at a lower level.
- **Min 2:** one per AZ, so losing one does not take the site down.
- **Max 4:** limits the cost.
- **No sticky sessions:** any server can read the signed cookie, so users do not need to stay on one.
- **`/health` does not touch the database:** otherwise a short database problem would make every server look broken, and all of them would be replaced.

**Weak spots**

- CPU is not the only sign of trouble. A slow app with low CPU would not scale.
- Until a new server is ready, the others carry the extra load.

**Evidence:** `Task10_01`, `Task10_08` to `Task10_12`

**Questions**

- 8a. The app crashes on one server, but the machine is still running. What happens, step by step?
- 8b. Why does the health check avoid the database?

## Part 9: Alarms and dashboard

Dylan's own part, in `infra/monitoring.sh`.

| Alarm | Fires when | Suggests |
| --- | --- | --- |
| `classboard-high-cpu` | Average CPU above 70% for 3 minutes | Adding servers is not keeping up |
| `classboard-unhealthy-host` | At least 1 unhealthy server for 2 minutes | A server or its app has stopped |
| `classboard-app-errors` | More than 10 server errors in 5 minutes | The app is running but failing |

The dashboard has four graphs: CPU, requests, response time, and healthy and unhealthy servers.

**Why**

- **70%, not 50%:** scaling handles 50% by itself. An email at 70% means scaling is not enough.
- **Missing data counts as fine:** the servers are off between lab sessions, and that is not a fault.
- **Re-run for each new load balancer:** it has a new ID, and the old alarms would watch something that no longer exists.

**Weak spots**

- The app errors alarm counts errors **from our app**. If no server can answer, the load balancer creates the error itself, and this alarm does not count it. The unhealthy host alarm covers part of that gap.
- Auto Scaling may replace a broken server before the alarm has seen 2 bad minutes. Then the system repairs itself and no email is sent.
- Nothing watches for repeated failed logins.

**Questions**

- 9a. Why is the alarm at 70% when scaling aims for 50%?
- 9b. A server failed but nobody got an email. Is the alarm broken?

## Part 10: Recovery and cost

Dylan's deep dive topic is monitoring and recovery, so know this part best.

| What fails | What happens | Do we lose notes? |
| --- | --- | --- |
| The app on one server | Load balancer stops using it, Auto Scaling replaces it | No |
| One server | Same | No |
| One AZ | The other AZ keeps serving, and new servers start there | No |
| Someone deletes notes | We restore the table with PITR | Only changes from about the last 5 minutes are at risk |
| The whole region | The site is down | We have no copy in another region |

Two terms to know: **RTO** is how long until it works again. **RPO** is how much recent data could be lost. Use our measured test results for both, once the tests are done.

**Cost**

- The estimate is $9.94. The brief asks for $0 to $10.
- The load balancer and public IP addresses are about half of it, because they charge by the hour even when nobody visits.
- `end-session.sh` removes the load balancer and servers after each session. `start-session.sh` brings them back.

**Questions**

- 10a. What is the difference between high availability and backup? Show where ClassBoard has each.
- 10b. What is your biggest cost, and how did you control it?

---

## Answers (for the AI, or for checking yourself afterwards)

**1a.** `app-sg` only accepts port 8000 from the load balancer, so a public IP alone lets nobody in. A NAT gateway would cost more than the whole budget. With more money, we would move the servers to private subnets, so one wrong rule would not expose them.

**1b.** The site would be unreachable, because the load balancer uses the same route table. Servers could not reach GitHub, Parameter Store or Session Manager. They could still reach DynamoDB and S3 through the endpoints, and each other through `local`.

**2a.** The page never loads and the browser times out. `app-sg` allows port 8000 only from `alb-sg`, and security groups drop other traffic silently.

**2b.** With Session Manager. Software on the server connects out to AWS over port 443, and we open a terminal through the AWS console. IAM controls who can use it. A key pair exists as a backup, but port 22 would have to be opened first.

**3a.** Every lookup uses a key: a user by email, a board by code, notes by board. We need no joins. It costs almost nothing when idle and AWS runs it for us. We would reconsider if we needed complex reports across tables.

**3b.** PITR restores the table to a time just before the deletion, into a new table. We then copy the notes back or point the app at the new table. Limits: up to 35 days back, not the last 5 minutes or so, and it takes time. Settings such as tags and PITR must be set again.

**4a.** The server signs a link using its own permission to read that one file. S3 checks the signature and the time. This is not public access, because the link works for one file and only for 5 minutes.

**4b.** The server can be replaced at any time and the file would be lost. The next request may also reach the other server, which does not have it.

**5a.** They would be logged out at random. The load balancer sends requests to different servers, and a server rejects a cookie signed with another key. Each replaced server would also log people out.

**5b.** They could create a valid cookie for any owner's email and open, export or delete their boards without a password. We would replace the key and restart every server, which logs everyone out.

**6a.** The server has `LabRole` through `LabInstanceProfile`. boto3 gets temporary credentials from the metadata service and uses them for each call. AWS replaces them automatically.

**6b.** Not fully. The lab makes us use LabRole, which is broad. The app itself only uses a short list of actions, and in a normal account that list would become a custom policy limited to our tables, folder and parameter.

**7a.** Push it to `main`, then copy `main` to `deploy`. Then start an instance refresh, which replaces the servers a few at a time. New servers download `deploy` when they start. Pushing alone changes nothing on running servers.

**7b.** The startup script stops at the download, so the app never starts. The health check fails, and Auto Scaling tries again with another new server. Existing servers keep working. A ready-made image would avoid this.

**8a.** `/health` fails twice, about 30 seconds. The load balancer stops sending it traffic, and the other server carries on. Auto Scaling sees the failed health check, terminates the server and starts a new one from the launch template. It joins after about 3 minutes. No notes are lost, because they are in DynamoDB.

**8b.** A short database problem would make every server fail at once. Auto Scaling would then replace healthy servers, turning a small problem into a full outage. `/diagnostics` is the page that tests the database and S3.

**9a.** They have different jobs. 50% is where Auto Scaling starts adding servers, without anyone being told. 70% for 3 minutes means that this is not keeping up, for example because we reached the maximum of 4.

**9b.** Not necessarily. The alarm needs 2 minutes of bad data, and Auto Scaling may have replaced the server first. Check the Auto Scaling activity history. Also check that the email subscription was confirmed and that the alarm points at the current load balancer.

**10a.** High availability keeps the site running when something breaks: two AZs, a load balancer and Auto Scaling. Backup brings back data that was lost or deleted: PITR and S3 versioning. Two servers do not help if someone deletes the notes.

**10b.** The load balancer, estimated at $3.29 of $9.94. It charges by the hour, so we delete it after each session and set the servers to zero. We also avoided a NAT gateway and chose services that charge per use.
