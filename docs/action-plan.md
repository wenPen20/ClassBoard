# ClassBoard action plan

Group 15, CSC3074. This file replaces the PDF plans, which are kept in `docs/archive/`. Last updated: 2 January 2027.

**Keep it current.** Change the status here when a task starts, gets stuck or finishes, in the same commit as the work. What happened, problems and AI use go in `docs/work-log.md`. Names, ports and limits are in `AGENTS.md`.

## Right now

- **Where we are:** the app and the AWS setup are built. All five tests are done. What is left is the documents, the slides and the rehearsal. The site is offline between lab sessions, on purpose.
- **Now:** report chapters 1, 3, 5 and 6 are drafted on Dylan's laptop and need checking before they go into the Word file.
- **Next:** the slides (task 17), the individual reports (task 19) and the rehearsal (task 18).
- **On AWS:** the servers and load balancer were shut down on 2 January at 13:16. Everything else is kept. The next session is the rehearsal, or a projector check if one is available.
- **Viva practice:** use `docs/viva-aws-guide.md`.
- **To confirm:** the exact viva slot, and the lab spend after the 2 January sessions.

## Tasks

Status is one of: Not started, In progress, Blocked, Done. "Needs" lists the tasks that must be finished first.

| No. | Task | Owner | Due | Needs | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Agree the dates, AWS account and repository | All | 30 Dec | | In progress: viva slot not confirmed |
| 2 | Create the repository with `main` and `deploy` | Wen Pin | 30 Dec | 1 | Done |
| 3 | Check that the Learner Lab allows every service | Sean, Dylan | 31 Dec | 1 | Done by Sean, except a table restore and CloudWatch alarms/dashboard. Launch template, ALB and Auto Scaling also verified working |
| 4 | Build the VPC, endpoints and security groups | Sean | 1 Jan | 3 | Done: `infra/network.sh` |
| 5 | Create the tables, bucket, secret key and email topic | Dylan | 1 Jan | 3 | Done by Sean: `infra/data.sh` |
| 6 | Build login, boards, joining and notes | Wen Pin | 2 Jan | 2 | Done. Checked on AWS through the load balancer |
| 7 | Write the startup script | Sean | 2 Jan | 2 | Done, verified on AWS |
| 8 | Add CSV export, `/health`, `/diagnostics` and the server footer | Wen Pin | 4 Jan | 5, 6 | Done. `/health`, `/diagnostics`, the footer and CSV export were checked on AWS |
| 9 | Get the app running on one EC2 instance | Sean | 3 Jan | 4, 7 | Done: `classboard-lt` and single EC2 verified via Session Manager (`/health`, server footer, DynamoDB and S3 pass) |
| 10 | Add the load balancer and Auto Scaling group | Sean | 4 Jan | 9 | Done: `classboard-tg`, `classboard-alb` and `classboard-asg` verified live across `us-east-1a` and `us-east-1b`; scripts in `infra/deploy.sh`, `infra/start-session.sh`, `infra/end-session.sh`. The two session scripts were run on AWS. `deploy.sh` was syntax-checked only |
| 11 | Create the alarms and dashboard | Dylan | 5 Jan | 10 | Done: alarms and dashboard run on AWS, and two alarm emails arrived on 2 January |
| 12 | Test every feature through the load balancer, on a phone and projector too, and fix bugs | Wen Pin, Dylan | 6 Jan | 8, 10 | In progress: every feature checked on a laptop with simulated phone and projector sizes, one bug fixed. Through the load balancer, the main features work, and posting and deleting a note work on a real phone. Still to do: a real projector |
| 13 | Run the failover and data persistence tests | Dylan, with Sean | 7 Jan | 11, 12 | Done: both passed. With normal settings Auto Scaling replaced the server before the alarm fired, so the alarm email was shown in a second run with replacement paused. Results in `docs/test-results.md` |
| 14 | Run the scaling test | Dylan, with Sean | 7 Jan | 11, 12 | Done: 2 to 3 servers with about 1,000 simulated students, and back to 2 after 15 quiet minutes. A fourth server was not tested |
| 15 | Run the database restore test | Dylan | 7 Jan | 12 | Done: 2 deleted notes came back in a new table, which was then deleted. Copying them into the live table was not tested |
| 16 | Finish the project report draft | Dylan, checked by all | 8 Jan | 13, 14, 15 | In progress: `docs/report/`, first drafts of Architecture Design and Security and Monitoring. Sean's setup notes are ready for the deployment guide |
| 17 | Finish the slides | All | 9 Jan | 16 | Not started |
| 18 | Rehearse the full demo, including a failover | All | 10 Jan | 17 | Not started |
| 19 | Finish the individual reports | Each member | 9 Jan | 13, 14, 15 | Not started |
| 20 | Final check and submission | All | 10 Jan, morning | 16, 17, 19 | Not started |

Also done, outside the numbered list: the page design, stylesheet and page scripts (Dylan), and the load test script `loadtest/locustfile.py` for task 14 (Wen Pin). It was used for Test 4 on 2 January.

The viva is expected between 11 and 15 January 2027, and reports are due 24 hours before it. All files must be finished on 9 January.

## Who does what

Roles follow the three-person split in the project brief. The table shows the current roles, which the report uses. The submitted document lists Wen Pin and Sean the other way round, so be ready for that question in the viva.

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

Everything runs in Sean's Learner Lab. Each lab is a separate account, and a lab cannot invite another person.

All three of us have finals, so we do not wait for a shared call. With Sean's agreement, Dylan signs in to Sean's lab and runs the remaining AWS work alone. Claude Code may work in that open browser tab when Dylan asks.

1. Dylan signs in. Passwords are never given to an AI agent, and passwords and AWS keys are never saved in a file.
2. Save each screenshot in `docs/evidence/`, named by task number.
3. Write the result in `docs/work-log.md`, including who ran it and what AI did.

### Every lab session

1. **Start:** run `bash infra/start-session.sh`. It re-creates the load balancer, starts two servers and updates the alarms and dashboard.
2. **During:** choose Start Lab again before the timer runs out.
3. **End:** run `bash infra/end-session.sh`, and add the spend to the table below. For the final load balancer, use `--keep-alb`.

When the session ends, instances stop but other resources can keep charging. Create the final load balancer before submitting and keep it until the viva is over, because a new one gets a different address. It costs about $1 a day.

## Next lab session

1. Dylan signs in to Sean's lab and starts it.
2. In CloudShell, run `cd ~/ClassBoard && git pull && bash infra/start-session.sh`, and note the new address. The site is ready in about 2 minutes.
3. Show a board on a real projector and join it from a phone (task 12).
4. Rehearse the demo, including a failover (task 18), and record it as a backup.
5. Run `bash infra/end-session.sh` and write down the spend. For the last session before submission, add `--keep-alb` so the address stays the same.

If time runs out, drop renaming and closing boards first, then the QR code. Keep login, notes, CSV export and the server footer.

## Tests and evidence

Dylan led all five tests, on the live site in Sean's lab. All passed. Times, numbers and limits are in `docs/test-results.md`.

| Test | What to do | Evidence to capture | Lead | Status |
| --- | --- | --- | --- | --- |
| 1. Connectivity | Log in as an owner and open `/diagnostics` | Success page, the test item in DynamoDB, the test object in S3 | Dylan | Passed 2 January |
| 2. Data persistence | Add notes, terminate one instance in the console, reload the board | Notes still there, the replacement in the Auto Scaling activity history | Dylan | Passed 2 January |
| 3. Failover | With a board open, run `sudo systemctl stop classboard` on one instance | Target marked unhealthy, alarm email, board still working, new instance launched | Dylan | Passed 2 January. The alarm email needed a second run with replacement paused |
| 4. Scaling | Send steady Locust traffic to the notes API until average CPU passes 50%, then stop | CPU graph, new instances joining, footer showing new IDs, later scale-in | Dylan | Passed 2 January |
| 5. Database restore | Task 15 above | Restored table with the deleted notes, then its deletion | Dylan | Passed 2 January |

- **Test 3:** Auto Scaling may replace the instance before the alarm has seen two bad minutes. If no email arrives, suspend the group's `ReplaceUnhealthy` process, repeat the test, and resume it once the email arrives. Say so in the report.
- **Test 4:** follow "Run the load test" in `docs/runbook.md`. Scale-out takes about 3 minutes and scale-in about 15. Record the scale-in beforehand and show the recording in the demo.

## Project report

Dylan drafts the group sections, because Wen Pin and Sean carry most of the build. They send the facts and check that their part is right, since each of us must be able to defend it in the viva.

| Section | Must include | Facts from | Status |
| --- | --- | --- | --- |
| Architecture Design | Updated diagrams. Reasons for each service, the region and the instance type. What changed since the submitted document | Wen Pin, Sean | In progress: first draft |
| Implementation and Evaluation | Step-by-step deployment guide, and the results of all five tests with logs and screenshots | Sean, Wen Pin | In progress: first draft |
| Security and Monitoring | IAM, security groups, encryption, alarms, dashboard, scaling settings and logic, actual cost against the estimate | Dylan, Sean | In progress: first draft. Test results are ready to add |
| Challenges and Solutions | Real problems from the work log, with cause and fix | All | In progress: first draft |
| Code Documentation | What the code does, credit for outside code and fonts, AI use | Wen Pin | In progress: first draft |
| Individual contribution statement | Own tasks, commits and role | **Each member writes their own** | Not started |
| Access details | Application link, test login, Git link, and console access as screenshots and a live walkthrough, because the lab cannot create a read-only user | Sean, Dylan | Not started |

**Screenshots.** The ones we have are listed in `docs/evidence/README.md`.

- [x] Route table with 4 routes, `app-sg` rules
- [x] Three tables with their keys, `owner-index`
- [x] Bucket: Block Public Access, encryption, versioning and policy
- [x] `/classboard/secret-key` as a SecureString, with the value hidden
- [x] Launch template, target group with 2 healthy targets, load balancer, Auto Scaling group

Taken on 2 January:

- [x] VPC resource map, `alb-sg` inbound and outbound rules
- [x] Point-in-time recovery turned on for the three tables
- [x] Bucket lifecycle rule
- [x] Email topic with confirmed subscriptions
- [x] Auto Scaling policy: 50% CPU target and 300-second grace period
- [x] Three alarms and the dashboard
- [x] One alarm email
- [x] All five tests

Still to take:

- [ ] Lab spend at the end of each session

## Cost tracking

The submitted architecture document (v3) estimates **$9.94**, or **$11.88** with a safety buffer. The brief asks for $0 to $10, with a maximum of $20.

The estimate keeps the final load balancer up for 48 hours. Keeping it from submission until a viva on 15 January is about 5 days, which adds about $3. Fewer lab sessions than the 15 in the estimate would offset this.

| Date | Session | Total spend shown in the lab |
| --- | --- | --- |
| 30 Dec | Tasks 3 to 5 | Ask Sean |
| 31 Dec | Tasks 9 and 10 | Ask Sean |
| 2 Jan | Tasks 11, 13 and 15 | $0.1 of $50 at 01:48, after the shutdown. The figure can lag, so check it again next session |
| 2 Jan | Task 14 | Not noted yet |

## Changes from the submitted document

Details are in `docs/work-log.md`. The report must explain each one.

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
4. Never commit AWS keys, passwords or student IDs. The repository is public. The lab's account ID and lab email may appear in screenshots.
5. Record AI use as you go.
