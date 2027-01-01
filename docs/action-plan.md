# ClassBoard action plan

Group 15, CSC3074. This file replaces the PDF plans, which are kept in `docs/archive/`. Last updated: 31 December 2026.

**Keep it current.** Change the status here when a task starts, gets stuck or finishes, in the same commit as the work. What happened, problems and AI use go in `docs/work-log.md`. Names, ports and limits are in `AGENTS.md`.

## Right now

- **Next:** task 11 (run `bash infra/monitoring.sh` in CloudShell on Sean's lab) and task 12 (test every feature through the load balancer). Tasks 9 and 10 are done and verified live across `us-east-1a` and `us-east-1b`.
- **To confirm:** the exact viva slot, and whether all three of us clicked the confirmation link in the AWS alarm email.

## Tasks

Status is one of: Not started, In progress, Blocked, Done. "Needs" lists the tasks that must be finished first.

| No. | Task | Owner | Due | Needs | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Agree the dates, AWS account and repository | All | 30 Dec | | In progress: viva slot not confirmed |
| 2 | Create the repository with `main` and `deploy` | Wen Pin | 30 Dec | 1 | Done |
| 3 | Check that the Learner Lab allows every service | Sean, Dylan | 31 Dec | 1 | Done by Sean, except a table restore and CloudWatch alarms/dashboard. Launch template, ALB and Auto Scaling also verified working |
| 4 | Build the VPC, endpoints and security groups | Sean | 1 Jan | 3 | Done: `infra/network.sh` |
| 5 | Create the tables, bucket, secret key and email topic | Dylan | 1 Jan | 3 | Done by Sean: `infra/data.sh` |
| 6 | Build login, boards, joining and notes | Wen Pin | 2 Jan | 2 | Done, tested on laptops only |
| 7 | Write the startup script | Sean | 2 Jan | 2 | Done, verified on AWS |
| 8 | Add CSV export, `/health`, `/diagnostics` and the server footer | Wen Pin | 4 Jan | 5, 6 | Done, tested on laptops only |
| 9 | Get the app running on one EC2 instance | Sean | 3 Jan | 4, 7 | Done: `classboard-lt` and single EC2 verified via Session Manager (`/health`, server footer, DynamoDB and S3 pass) |
| 10 | Add the load balancer and Auto Scaling group | Sean | 4 Jan | 9 | Done: `classboard-tg`, `classboard-alb` and `classboard-asg` verified live across `us-east-1a` and `us-east-1b`; scripts in `infra/deploy.sh`, `infra/start-session.sh`, `infra/end-session.sh` (syntax-checked only) |
| 11 | Create the alarms and dashboard | Dylan | 5 Jan | 10 | In progress: `infra/monitoring.sh` written, not run on AWS yet |
| 12 | Test every feature through the load balancer, on a phone and projector too, and fix bugs | Wen Pin, Dylan | 6 Jan | 8, 10 | In progress: every feature checked on a laptop with simulated phone and projector sizes, one bug fixed. Joining and posting work on a real phone. Still to do: a real projector, and the load balancer |
| 13 | Run the failover and data persistence tests | Dylan, with Sean | 7 Jan | 11, 12 | Not started |
| 14 | Run the scaling test | Dylan, with Sean | 7 Jan | 11, 12 | Not started |
| 15 | Run the database restore test | Dylan | 7 Jan | 12 | Not started |
| 16 | Finish the project report draft | Dylan, checked by all | 8 Jan | 13, 14, 15 | In progress: `docs/report/`, first drafts of Architecture Design and Security and Monitoring |
| 17 | Finish the slides | All | 9 Jan | 16 | Not started |
| 18 | Rehearse the full demo, including a failover | All | 10 Jan | 17 | Not started |
| 19 | Finish the individual reports | Each member | 9 Jan | 13, 14, 15 | Not started |
| 20 | Final check and submission | All | 10 Jan, morning | 16, 17, 19 | Not started |

Also done, outside the numbered list: the page design, stylesheet and page scripts (Dylan), and the load test script `loadtest/locustfile.py` for task 14 (Wen Pin). The script was tested on a laptop with 20 students, not on AWS yet.

The viva is expected between 11 and 15 January 2027, and reports are due 24 hours before it. All files must be finished on 9 January.

## Who does what

Roles follow the three-person split in the project brief. Wen Pin and Sean swapped roles on 30 December, so the final report must explain the difference from the submitted document.

| Member | Role | Owns | Backup for |
| --- | --- | --- | --- |
| Sean Dhirren Jeremiah | Cloud Infrastructure Engineer | Network, startup script, launch template, load balancer, Auto Scaling. Hosts the AWS account | Application |
| Sah Wen Pin | Application Developer | Flask app, DynamoDB and S3 code, login, tests, load test script | Data and monitoring |
| Dylan Yeo Jin Yi | Security & Operations Engineer | Alarms, dashboard, all five tests, cost tracking, page design, group report draft | Infrastructure |

## Marks still to earn

| Part | Marks | Assessed as |
| --- | --- | --- |
| Architecture document (submitted) | 8 | Group |
| Working application on AWS | 15 | Group |
| Presentation and live demo | 7 | Group |
| Individual report: contribution 5, technical deep dive 5, reflection 10 | 20 | Each member |

The project report has no mark of its own in the rubric. However, the top band for the working application asks for documented failover and load test results, so the report is where we prove it.

## Working in one AWS account

Everything runs in Sean's Learner Lab. Each lab is a separate account, and a lab cannot invite another person. **Do not share logins or the lab's temporary AWS keys.**

1. The owner of a task writes the script or the steps and commits them.
2. Sean starts the lab and shares the screen on a call. The task owner says what to run and what to check.
3. The task owner names the screenshots needed. Sean saves them in the shared folder.
4. The task owner writes the result in `docs/work-log.md`, including who ran it.

Use your own lab to practise, and delete what you made afterwards. Nothing there connects to ClassBoard.

### Every lab session

1. **Start:** re-create the load balancer on the same target group, set the group to min 2 and desired 2, then run `infra/monitoring.sh` again.
2. **During:** choose Start Lab again before the timer runs out.
3. **End:** set min and desired to 0, delete the load balancer (except the final one), and add the spend to the table below.

When the session ends, instances stop but other resources can keep charging. Create the final load balancer before submitting and keep it until the viva is over, because a new one gets a different address. It costs about $1 a day.

## How to do the remaining tasks

**Task 9, one instance (Sean).** Create the launch template: Amazon Linux 2023, t3.micro, 8 GB gp3, `LabInstanceProfile`, detailed monitoring on, `vockey` as a backup, and `deploy/user-data.sh` as user data. Launch one instance, connect with Session Manager and run `curl localhost:8000/health`. If it fails, read `/var/log/cloud-init-output.log`.

**Task 10, load balancer and Auto Scaling (Sean).** Terminate the test instance first. Settings are in `AGENTS.md` under AWS facts. Suggested names, which `infra/monitoring.sh` expects: `classboard-alb`, `classboard-tg` and `classboard-asg`. Reload the page until both instance IDs have appeared in the footer.

**Task 11, monitoring (Dylan).** In CloudShell, run `bash infra/monitoring.sh`. Then use the command it prints to send one test email.

**Task 15, restore (Dylan).** Delete notes from a test board, restore `classboard-notes` to a new table from before the deletion, check that the notes are there, then delete the new table.

If time runs out, drop renaming and closing boards first, then the QR code. Keep login, notes, CSV export and the server footer.

## Tests and evidence

Dylan leads all five tests and practises them in their own Learner Lab first. The final evidence comes from the live site in Sean's lab, so Sean shares the screen for those runs. If a screenshot comes from another lab, the report must say so. Wen Pin still writes the load test script.

Run tests 1 to 4 in one stretch with the same load balancer. The time must be visible in every screenshot.

| Test | What to do | Evidence to capture | Lead | Status |
| --- | --- | --- | --- | --- |
| 1. Connectivity | Log in as an owner and open `/diagnostics` | Success page, the test item in DynamoDB, the test object in S3 | Dylan | Not started |
| 2. Data persistence | Add notes, terminate one instance in the console, reload the board | Notes still there, the replacement in the Auto Scaling activity history | Dylan | Not started |
| 3. Failover | With a board open, run `sudo systemctl stop classboard` on one instance | Target marked unhealthy, alarm email, board still working, new instance launched | Dylan | Not started |
| 4. Scaling | Send steady Locust traffic to the notes API until average CPU passes 50%, then stop | CPU graph, new instances joining, footer showing new IDs, later scale-in | Dylan | Not started |
| 5. Database restore | Task 15 above | Restored table with the deleted notes, then its deletion | Dylan | Not started |

- **Test 3:** Auto Scaling may replace the instance before the alarm has seen two bad minutes. If no email arrives, suspend the group's `ReplaceUnhealthy` process, repeat the test, and resume it once the email arrives. Say so in the report.
- **Test 4:** follow "Run the load test" in `docs/runbook.md`. Scale-out takes about 3 minutes and scale-in about 15. Record the scale-in beforehand and show the recording in the demo.

## Project report

Dylan drafts the group sections, because Wen Pin and Sean carry most of the build. They send the facts and check that their part is right, since each of us must be able to defend it in the viva.

| Section | Must include | Facts from | Status |
| --- | --- | --- | --- |
| Architecture Design | Updated diagrams. Reasons for each service, the region and the instance type. What changed since the submitted document | Wen Pin, Sean | In progress: first draft, needs the reason for the role swap |
| Implementation and Evaluation | Step-by-step deployment guide, and the results of all five tests with logs and screenshots | Sean, Wen Pin | Not started |
| Security and Monitoring | IAM, security groups, encryption, alarms, dashboard, scaling settings and logic, actual cost against the estimate | Dylan, Sean | In progress: first draft, waiting for review and test results |
| Challenges and Solutions | Real problems from the work log, with cause and fix | All | Not started |
| Code Documentation | What the code does, credit for outside code and fonts, AI use | Wen Pin | Not started |
| Individual contribution statement | Own tasks, commits and role | **Each member writes their own** | Not started |
| Access details | Application link, test login, Git link, and console access as screenshots and a live walkthrough, because the lab cannot create a read-only user | Sean, Dylan | Not started |

**Screenshots to ask Sean for, now or at the next session**

- [ ] VPC resource map, route table with 4 routes, both security groups with their rules
- [ ] Three tables with their keys, `owner-index`, and point-in-time recovery turned on
- [ ] Bucket: Block Public Access, encryption, versioning, policy and lifecycle rule
- [ ] `/classboard/secret-key` listed as a SecureString, **with the value hidden**
- [ ] Email topic with confirmed subscriptions, **with the addresses hidden**
- [ ] Launch template, target group with 2 healthy targets, load balancer, Auto Scaling settings
- [ ] Three alarms, the dashboard and one alarm email
- [ ] Lab spend at the end of each session

## Cost tracking

The submitted architecture document (v3) estimates **$9.94**, or **$11.88** with a safety buffer. The brief asks for $0 to $10, with a maximum of $20.

The estimate keeps the final load balancer up for 48 hours. Keeping it from submission until a viva on 15 January is about 5 days, which adds about $3. Fewer lab sessions than the 15 in the estimate would offset this.

| Date | Session | Total spend shown in the lab |
| --- | --- | --- |
| 30 Dec | Tasks 3 to 5 | Ask Sean |

## Changes from the submitted document

Details are in `docs/work-log.md`. The report must explain each one.

- Wen Pin and Sean swapped roles.
- Exports are kept for 30 days instead of 7, so they stay visible until the viva.
- Each page refresh makes two strongly consistent reads instead of one normal read, which costs more.
- A board's question can be up to 200 characters.
- We connect to instances with Session Manager. The document planned temporary SSH, which is now only a backup, so its network diagram needs one line changed.
- Everything runs in Sean's Learner Lab. The document says each member uses their own login.

## Final checklist

- [ ] Project report (`docs/report/`), with every section above. Fill in the student IDs on the cover in a copy outside this repository
- [ ] Slides submitted before the presentation
- [ ] Demo rehearsed: use the app, show both servers, trigger a failover
- [ ] Backup recording of the demo
- [ ] Lab started and app checked at least 30 minutes before presenting
- [ ] Individual reports, each saved as `StudentID_FinalProject_Report.pdf`. Deep dives: application and database (Wen Pin), networking and Auto Scaling (Sean), monitoring and recovery (Dylan)

## Rules for everyone

1. Commit your own work under your own Git account. Individual marks are checked against commits, and console clicks leave no record.
2. Take a screenshot when something works and when it breaks. Name it by task number.
3. Write down each problem on the day: what happened, the cause and the fix. The reflection is worth 10 marks.
4. Never commit AWS keys, passwords, email addresses, account IDs or student IDs. The repository is public.
5. Record AI use as you go.
