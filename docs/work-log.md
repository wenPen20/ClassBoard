# ClassBoard work log

One entry per session: date, who, what was done, problems and fixes, and what AI was used for. The report uses these notes.

## 30 December 2026, Wen Pin

**Done**

- Build step 1: project layout, `.gitignore`, `.gitattributes`, `GET /health` and its first test.
- Pinned the package versions in `requirements.txt`, so every instance installs the same ones.
- Made the GitHub repository public, so instances can clone it without a login.
- Build step 2: `storage.py`, the local setup script, register, login and logout, with tests for each.

**Changes from the plan**

- Roles changed. Wen Pin now writes the app code, Sean does all the AWS work and Dylan does design. The action plan still shows the old roles.
- Details the architecture document left open: passwords need at least 8 characters, emails are saved in lowercase, and display names can be up to 40 characters.
- Proposed, not agreed yet: make the board a free-form whiteboard where notes can be moved, connected and grouped. The submitted document describes a simple note board, so the report must explain this if we build it.

**Problems and fixes**

- Python 3.11 is not installed on Wen Pin's laptop, so step 1 was tested on Python 3.10. The servers use 3.11. Not fixed yet.
- Git was adding Wen Pin's personal email to commits in a public repository. GitHub blocked the push. Fixed by switching Git to the GitHub noreply address and redoing the one unpushed commit.

**AI use**

- Claude Code read the project documents, wrote the step 1 files and this entry, and ran the test.
- Claude Code wrote the step 2 code and tests, ran them, and checked register, login and logout on a running local copy.

## 30 December 2026, Dylan

**Done**

- Researched how Padlet and similar products work: `docs/design/research.md`.
- Compared three looks and chose the note wall called Lecture wall. This settles the whiteboard proposal above on the design side: notes are not moved, connected or grouped.
- Made a clickable mockup of the log in, boards, projector, laptop and phone screens in light and dark: `docs/design/mockups/lecture-wall.html`.
- Wrote the style guide, `docs/design/DESIGN.md`, and added a Design section to `CLAUDE.md`.
- Built the real templates, stylesheet and page scripts from the mockup, with fonts in `static/fonts/`. `docs/design/HANDOFF.md` lists the routes they need, and `docs/design/preview.py` runs them with made-up data.
- Added design skills to `.claude/skills/` and `.agents/skills/`.

**Changes from the plan**

- Added a dark theme, which was not in the plan.
- Proposed, not agreed yet: limit a board's question to 200 characters, so it always fits on the screen.
- Relaxed the REA rule in `CLAUDE.md`: Claude may install it when a member asks. Copying another product's code, artwork or design is still not allowed.

**Problems and fixes**

- The first version made the question too small on phones. It is now larger, and shrinks in three steps as the question gets longer.
- A browser test opened 19 tabs at once, and VS Code crashed. Low memory is the likely cause. The test now opens one tab at a time.
- REA needed a newer Node.js than the one installed, so it runs on a separate copy.
- Not tested yet: the new pages with the real backend (boards and notes routes do not exist yet), a real phone, a real projector, the Copy link button, and animation frame rate.

**AI use**

- Claude Code did the research, built the mockups, wrote the style guide, templates, page scripts and this entry, and ran the tests and browser checks. Dylan chose the direction and reviewed the first mockups.

## 30 December 2026, Wen Pin (step 3)

**Done**

- Build step 3: owners create, rename, close, reopen and delete boards. Students join by link with a display name, add notes and delete their own. Pages refresh every 5 seconds.
- Connected Dylan's pages to the real routes and tables. The QR code from step 4 is included, because the board page needs it.
- Added 28 tests in `tests/test_boards.py`. Also checked the pages in Chrome with a lecturer, a student on a phone screen and a student on a laptop.

**Changes from the plan**

- A board's question can be up to 200 characters, to match Dylan's page. Agreed by Wen Pin and Dylan.
- Each refresh makes two DynamoDB reads, one for the board (title, open or closed) and one for its notes. The architecture document says one. Both are strongly consistent, so a new note never flickers off the screen, but they cost twice as much as normal reads. We will explain this in the final report.
- The architecture document is now a reference that we update as we learn, not a fixed design. Changes are recorded here and explained in the final report.
- Roles settled in action plan v3: Wen Pin and Sean swapped roles. Dylan designs the pages and keeps the tables, bucket, secret key, alarms and dashboard. This replaces the first entry, which gave all the AWS work to Sean. Older plans are in `docs/archive/`.
- Moved the project rules from `CLAUDE.md` to `AGENTS.md`, because Sean uses Antigravity, which does not read `CLAUDE.md`. Claude Code reads `AGENTS.md` too, from version 2.1.277.

**Problems and fixes**

- On a phone held sideways, the Post note button was below the edge of the screen, so nobody could post. Fixed by making the note box shorter on short screens.
- One new test failed because it logged in at one address and opened the page at another, and a cookie only works on the address that set it. Fixed the test, not the app.
- Not tested yet: a real phone, Python 3.11, Gunicorn and real AWS. Export CSV and the server details in the footer belong to step 4.

**AI use**

- Claude Code wrote the step 3 routes, tests, CSS fix and this entry, and ran the tests and browser checks.

## 30 December 2026, Sean

**Done**

- Ran the Learner Lab service check in `us-east-1`: confirmed EC2 `t3.micro` with `LabInstanceProfile`, SSM Session Manager shell access without SSH, SSM Parameter Store `SecureString` decryption via KMS, S3 and DynamoDB VPC Gateway Endpoints, DynamoDB on-demand tables with PITR, private S3 bucket policy and lifecycle rules, and SNS email topics all work in the lab account.
- Cleaned up the temporary smoke-test EC2 instance and `/classboard/test-key` parameter after verification.
- Built the VPC network (`classboard-vpc`, `10.0.0.0/16`) with two public subnets (`10.0.1.0/24` in `us-east-1a` and `10.0.2.0/24` in `us-east-1b`, auto-assign public IPv4 enabled), internet gateway, public route table with S3 and DynamoDB Gateway Endpoints, and `alb-sg` and `app-sg` security groups, all tagged `Project=ClassBoard`.
- Created the three on-demand DynamoDB tables (`classboard-users`, `classboard-boards` with `owner-index` GSI, and `classboard-notes`) with PITR enabled, the private S3 bucket (`classboard-exports-g15-2026`) with versioning, SSE-S3, HTTPS-only bucket policy and lifecycle rule, `/classboard/secret-key` (`SecureString`) in Parameter Store, and the `classboard-alarms` SNS topic.

**Changes from the plan**

- Set the S3 lifecycle rule (`expire-exports-30d`) to expire current objects after 30 days instead of 7 days (noncurrent versions still deleted after 1 day) so test exports remain visible in the bucket through the viva window.

**Problems and fixes**

- The VPC creation wizard created the S3 Gateway Endpoint (`classboard-vpce-s3`) but did not associate it with `classboard-rtb-public`, leaving only 3 routes instead of 4. Fixed by manually associating `classboard-vpce-s3` with `classboard-rtb-public` under VPC Endpoints and confirming all 4 routes were active.
- Editing the S3 bucket policy showed an `access-analyzer:ValidatePolicy` authorization error banner in the Learner Lab console. This only affects the optional policy preview checker; clicking Save still applied the HTTPS-only bucket policy cleanly.
- The 4-hour Learner Lab session timed out between creating `classboard-users` and `classboard-boards`. Restarted the lab session, opened a fresh console tab, and confirmed existing resources were preserved before creating the remaining tables.
- Not tested yet: DynamoDB point-in-time table restore (planned for Test 5), EC2 app deployment via launch template, load balancer, Auto Scaling, and CloudWatch alarms/dashboard.

**AI use**

- Google Antigravity helped review the action plan, guide the console steps in `us-east-1`, diagnose the missing S3 route-table association and Access Analyzer banner, organize evidence screenshots, and draft this work log entry. Sean ran all AWS console actions and verified every resource.

## 30 December 2026, Wen Pin (step 4)

**Done**

- Build step 4: Export CSV, the `/diagnostics` page, and the instance ID and Availability Zone at the bottom of every page. The QR code was already done in step 3.
- Added 13 tests in `tests/test_export.py`. Also checked the export download and `/diagnostics` in Chrome, using a local copy of AWS (moto).
- Added `docs/runbook.md` with the commands to run, test and deploy the app. Checked the local and test commands in a fresh copy of the project.

**Changes from the plan**

- Details the architecture document left open: the CSV has three columns (time in UTC, name, note), and the downloaded file is named `classboard-<board_id>.csv`.
- When the app is not on EC2, the bottom line says "local, not on EC2".

**Problems and fixes**

- Excel can garble Chinese, accents and emoji in a CSV file. The file now starts with a UTF-8 mark that tells Excel how to read it. Not opened in Excel yet.
- Not tested yet: the export link against a real private bucket, reading the server details on a real EC2 instance (tested with a pretend metadata server that requires the token), Python 3.11 and Gunicorn.

**AI use**

- Claude Code wrote the step 4 code, tests, diagnostics page and this entry, and ran the tests and browser checks.

## 30 December 2026, Dylan (monitoring and plan)

**Done**

- Wrote `infra/monitoring.sh`: three alarms that email the team, and a dashboard with four graphs. It is run again whenever the load balancer is re-created.
- Moved the action plan from PDF to `docs/action-plan.md`, so it can be updated instead of replaced, and told AI agents to update it in `AGENTS.md`. Version 3 is in `docs/archive/`.

**Changes from the plan**

- Sean did task 5 (tables, bucket, secret key and email topic), which was Dylan's. Dylan drafts the group report sections in return. Each member still writes their own contribution statement and individual report.
- The PDF plan gave the cost estimate as $9.94. We follow the architecture document, which says $9.62.
- The dashboard also shows unhealthy servers and the 95th percentile response time, which the architecture document does not list.

**Problems and fixes**

- Only Sean can open the AWS account that hosts ClassBoard, because a Learner Lab cannot invite other people. Scripts are written by the task owner and run by Sean on a shared screen.
- The first version of the script stopped after the load balancer was replaced, because it only read the first load balancer in the target group's list. It now checks the whole list.
- Not tested yet: the script on real AWS, and the alarm emails. It was tested against moto, which copies AWS on a laptop.

**AI use**

- Claude Code wrote the script, tested it on moto, rewrote the plan as Markdown and drafted this entry.

## 30 December 2026, Dylan (report and document check)

**Done**

- Compared the architecture document v3 with the scripts, the app and the action plan. The network, security groups, tables, bucket settings, secret key and alarm limits match.
- Started the report in Word, with the cover, headings and a first draft of Security and Monitoring. It is in `docs/report/`. Student IDs are replaced with a placeholder there and in the architecture document, because this repository is public.
- Moved the older architecture document to `docs/archive/` and the style guide to `docs/document-style-guide.md`.

**Changes from the plan**

- The cost estimate is $9.94, or $11.88 with the buffer. The previous entry used $9.62, which came from the older draft.
- Added two differences to the list in the action plan: Session Manager instead of SSH, and one shared AWS account.

**AI use**

- Claude Code compared the documents, built the report file, drafted that section and wrote this entry.

## 30 December 2026, Dylan (architecture section and tests)

**Done**

- Drafted the Architecture Design section of the report from the architecture document v3.
- Ran `infra/network.sh` and `infra/data.sh` on moto, which copies AWS on a laptop. Both finished. Neither has been run on real AWS from the script.

**Changes from the plan**

- Dylan now leads all five tests, and will set up a copy of ClassBoard in their own Learner Lab to learn the setup and practise. The live site stays in Sean's lab.

**Problems and fixes**

- The architecture document says a Network Load Balancer only checks TCP. AWS's documentation says it also supports HTTP and HTTPS checks. The report gives a different reason for choosing the Application Load Balancer.
- The network diagram still showed the old SSH rule. The report uses a version without that box.
- `deploy/user-data.sh` has Sean's bucket name fixed in it, so it needs a change before it works in another account. Not fixed yet.

**AI use**

- Claude Code drafted the section, edited the diagram, ran the scripts on moto and wrote this entry.

## 31 December 2026, Sean (launch template, load balancer and Auto Scaling)

**Done**

- Task 9: Created Launch Template `classboard-lt` (Amazon Linux 2023, `t3.micro`, `8 GiB gp3`, `vockey` backup key pair, `app-sg`, `LabInstanceProfile`, detailed CloudWatch monitoring enabled, IMDSv2 required with hop limit 2, `Project=ClassBoard` tags on instances and volumes, and `deploy/user-data.sh`). Launched one test instance in `us-east-1a`, connected with Session Manager, and verified `/health` (`{"status":"ok"}`), real instance ID and AZ in `/login`, test user registration in `classboard-users`, and `/diagnostics` (`DynamoDB: pass` and `S3: pass`). Terminated the single test instance afterwards.
- Task 10: Created Target Group `classboard-tg` (HTTP 8000, `/health` every 15s, 2/2 thresholds, 5s timeout, code 200), internet-facing Application Load Balancer `classboard-alb` (`alb-sg`, both public subnets, HTTP 80 forwarding to `classboard-tg`), and Auto Scaling Group `classboard-asg` (`classboard-lt` Latest, both public subnets, ELB health checks, 300s grace period, CloudWatch group metrics enabled, min 2, desired 2, max 4, target tracking at 50% average CPU with 300s warmup).
- Verified both targets turned healthy in `classboard-tg` (one in `us-east-1a`, one in `us-east-1b`) and confirmed the live ALB URL alternated between both instance IDs and Availability Zones in the page footer.
- Added `infra/deploy.sh`, `infra/start-session.sh` and `infra/end-session.sh` matching the verified Console configuration and updated task statuses in `docs/action-plan.md`.

**Problems and fixes**

- On the Target Groups list screen, the split-pane preview cached "No registered targets" even after `classboard-asg` reached 2/2 healthy. Opening `classboard-tg` directly showed both targets registered and healthy across `us-east-1a` and `us-east-1b`.
- The newer EC2 Auto Scaling console moved "Enable group metrics collection within CloudWatch" out of Step 3 into Step 4 under Additional settings. Enabled it on Step 4 and confirmed Monitoring showed Enabled on the review screen.
- Not tested yet: `infra/deploy.sh`, `infra/start-session.sh` and `infra/end-session.sh` were checked with `bash -n` (syntax only) and have not been run live on AWS yet, because the resources were already created and verified through the Console.

**AI use**

- Google Antigravity guided the Console steps for Tasks 9 and 10, verified screenshots before creation, saved evidence screenshots by task number, wrote `infra/deploy.sh`, `infra/start-session.sh`, `infra/end-session.sh` and this log entry, and ran `bash -n` syntax checks. Sean ran all AWS Console actions and browser/Session Manager checks.

## 31 December 2026, Wen Pin (load test script)

**Done**

- Wrote `loadtest/locustfile.py` for test 4. Each pretend student joins a board, posts a note, checks for new notes every 5 seconds and sometimes replaces their own note. The script makes 10 boards and deletes them when it stops.
- Added "Run the load test" to `docs/runbook.md`.
- Ran Sean's `infra/` scripts and `infra/monitoring.sh` against moto, which copies AWS on a laptop. After ending and starting a session, the alarms pointed at the new load balancer.

**Changes from the plan**

- The load test uses 10 boards instead of one. DynamoDB limits how fast one board can be read, and the test is about the servers.

**Problems and fixes**

- One refresh used about 13 ms of CPU on a laptop, for a board with 20 to 40 notes. From that we estimate 300 to 700 students to pass 50% CPU on two servers. The real number must come from the test.
- Each run leaves one unused `loadtest-...@example.com` account in `classboard-users`, because the app has no way to delete accounts.
- Not tested yet: the load test on AWS, and whether new servers join.

**AI use**

- Claude Code wrote the load test, the runbook section and this entry, ran the local checks, and checked Sean's scripts.

## 31 December 2026, Wen Pin (task 12, the part that needs no AWS)

**Done**

- Checked every feature in a browser against moto: register, login, boards, joining, notes, delete and undo, close and reopen, rename, export, `/diagnostics`. One lecturer in Chrome and two simulated phones (Safari's engine and Chrome) used the same board.
- Checked the wall at four projector sizes and the student page at seven phone sizes, upright and sideways, with 36 notes and a 200-character question.
- Checked the QR code and join link with an address as long as a real load balancer's. The QR code could be read at every projector size.
- Opened an exported CSV in Excel. Chinese, accents and emoji were correct, and no note ran as a formula.
- Added "Try it on a phone" to `docs/runbook.md`.

**Problems and fixes**

- When a board was closed, students still saw Delete on their own notes, although the server refused it. If they loaded the page while the board was closed, Delete did not come back after it reopened. `static/board.js` never updated `can_delete` for notes already on screen. It now does so on every refresh.
- Excel shows `####` in the time column until the column is made wider. The data is correct, and a CSV file cannot set column widths.
- Not tested yet: a real phone, a real projector, and anything through the load balancer.

**AI use**

- Claude Code ran the checks, fixed the bug and wrote the runbook section and this entry.

## 1 January 2027, Dylan (status check)

**Done**

- Read Sean's and Wen Pin's work from 31 December and updated `docs/action-plan.md`. It now has one ordered list for the next lab session, covering tasks 11 to 15.
- Ran the tests: all 57 passed.
- Compared Sean's setup notes with the evidence screenshots, to prepare the deployment guide.
- Wrote `docs/viva-aws-guide.md`: lessons, weak spots and practice questions for each part of the AWS setup.
- Installed Locust on Dylan's laptop for the scaling test.

**Changes from the plan**

- Dylan no longer builds a practice copy in their own Learner Lab. The tests go straight to the live site in Sean's lab.
- All three members have finals. Dylan will sign in to Sean's lab and run the remaining AWS work alone, with Claude Code working in the open browser tab. Before this, only Sean used the lab.
- The lab's account ID and lab email may stay visible in screenshots. Neither is used outside the lab.

**Problems and fixes**

- The setup notes say the servers use Linux kernel 6.12, but the launch template screenshot shows 6.18. Corrected the notes to 6.18.
- Wen Pin's fix to the Delete buttons is on `main` but not on `deploy` yet.

**AI use**

- Claude Code read the repository, ran the tests, checked the screenshots, updated the plan, and wrote the viva guide and this entry.

## 2 January 2027, Wen Pin (real phone test)

**Done**

- Ran the app on a laptop and joined from a real phone on the same home network by scanning the QR code. The phone joined, posted a note and kept refreshing every 5 seconds. The laptop's next refresh, 4 seconds after the post, included the note.
- Joined from a private window in a second browser as well.

**Problems and fixes**

- At first the phone said that `127.0.0.1` refused to connect. The board was open at `127.0.0.1` on the laptop, and the QR code uses the address in the lecturer's browser. Starting the app with `--host 0.0.0.0` and opening it at the laptop's network address fixed it. This cannot happen on AWS, where everyone uses the load balancer's address.
- Not tested yet: deleting a note on a real phone, a real projector, and anything through the load balancer.

**AI use**

- Claude Code found the cause, read the app's log and wrote this entry. Wen Pin did the phone test.

## 2 January 2027, Dylan (first session in Sean's lab)

**Done**

- Updated `deploy` to match `main` (`1ad8f20`) before the servers started.
- Ran `infra/start-session.sh`, its first run on real AWS. It re-created the load balancer, started 2 servers, and ran `infra/monitoring.sh`, which created the three alarms and the dashboard. The site answered within about 2 minutes, with one healthy server in each Availability Zone.
- Took the missing settings screenshots. The settings they show match the design.
- Ran Tests 1, 2, 3 and 5. All passed. Times, numbers and screenshots are in `docs/test-results.md`.
- Received two alarm emails: one from switching an alarm on by hand, and one from a real crash of the app on one server.
- Deleted the restored copy of the notes table after Test 5.
- Ran `infra/end-session.sh`, its first run on AWS. It removed the servers and the load balancer, and everything else was still there afterwards.
- Drafted report chapters 1, 3, 5 and 6 with a list of edits for Chapters 2 and 4. The drafts are on Dylan's laptop, not in this repository. The Word file was not changed.

**Problems and fixes**

- The `classboard-alarms` topic has no subscriptions, so no alarm could send an email. The likely cause is that the confirmation links were never clicked, because AWS removes unconfirmed subscriptions after 48 hours. Dylan then gave an address and confirmed the link.
- In the first failover test the alarm did not fire, most likely because Auto Scaling removed the broken server first. The test was repeated with `ReplaceUnhealthy` suspended for about 6 minutes, and the alarm fired 5 min 13 s after the crash. The process was then resumed.
- After a crash, about half of the requests fail with error 502 until the load balancer stops using the server, which took 34 seconds in the first run.
- Chrome warns that the site is not secure, because it uses HTTP. A trusted certificate needs a domain name that we own, so HTTPS stays a known limitation.

**AI use**

- Claude Code ran the scripts and tests and took the screenshots in Dylan's browser, after Dylan signed in and agreed to it. It also drafted the report chapters. It also merged the plan and work log with Wen Pin's changes and wrote this entry.

**Not done yet**

- Test 4, and a phone and a projector on the live site. The lab showed $0.1 of $50 spent at 01:48, which may not include this session yet.

## 2 January 2027, Dylan (second session in Sean's lab)

**Done**

- Ran `infra/start-session.sh` again, this time after a full shutdown. The site answered in about 2 minutes, with a new address. The alarms and dashboard were updated to the new load balancer.
- Ran Test 4. With about 1,050 simulated students, average CPU reached 60% and Auto Scaling went from 2 to 3 servers. The new server answered its first visitor 1 min 28 s after that decision. None of the 166,779 requests failed. Auto Scaling went back to 2 servers 15 minutes after the load stopped.
- Scanned the QR code to open the site on a real phone over 5G during the load test, and posted and deleted a note.
- Checked the Copy link button with the app on a laptop. The clipboard held the right link.
- Ran `infra/end-session.sh`. Times, numbers and screenshots for everything are in `docs/test-results.md`.

**Problems and fixes**

- The runbook said that 300 to 700 simulated students would be enough to pass 50% CPU. It took about 1,000, so the runbook was corrected.
- A deleted note takes 5 to 10 seconds to disappear from the big screen. This is how the app was designed: the page waits 5 seconds in case the person presses Undo, and the other screens refresh every 5 seconds. Nothing was changed.

**AI use**

- Dylan started the load test on a laptop and did the phone check. Claude Code ran the session scripts in Dylan's browser with Dylan's approval, raised the number of simulated students, took the screenshots, checked the Copy link button and wrote this entry.

**Not done yet**

- A real projector, a fourth server, and copying restored notes back into the live table.
- The lab showed $0.2 of $50 spent after this session. The figure can lag.

## 2 January 2027, Dylan (report review and script fixes)

**Done**

- Had a separate Claude agent review report chapters 1 to 6 as an examiner, then checked its findings against the code, the test records and the AWS documentation.
- Added `docs/commands.md` with the commands to build the site and repeat the five tests. The helper commands used during the tests became `infra/watch.sh`, `tests/live/check_features.py` and `tests/live/watch_site.py`.
- `infra/monitoring.sh` now also turns on emails from Auto Scaling when a server is removed or cannot be launched. The unhealthy-host alarm stays quiet when a server is replaced quickly.
- `deploy/user-data.sh` now writes the app's log to `/var/log/classboard.log` and copies it to CloudWatch Logs (`/classboard/app`, kept for 14 days), so it is not lost with the server.

**Problems and fixes**

- `infra/data.sh` could stop halfway, because a new DynamoDB table can refuse point-in-time recovery for a short time. It now tries again for up to 2 minutes.
- Running `infra/network.sh` twice would create a second network with the same name. It now stops if one exists.

**AI use**

- Claude Code did the review, wrote the script changes, the helpers and `docs/commands.md`, ran the checks and wrote this entry.

**Not done yet**

- None of these script changes has run on AWS. On moto, all four setup scripts and both session scripts finished without errors, and the 57 tests pass. moto cannot run the Auto Scaling emails or the startup script, so those two parts have only had their syntax checked. The plan is to build the whole site from the scripts in Dylan's own lab.
- The live site in Sean's lab still has the old startup script and no Auto Scaling emails.

## 3 January 2027, Dylan (scripts run in a new lab)

**Done**

- Built the whole site from the scripts in Dylan's own Learner Lab, tested it and shut it down. Details are in `docs/test-results.md`, under "Building in a new lab".
- The new logging and Auto Scaling emails work on AWS. The log of a terminated server can still be read, and the email names the server and the reason.
- Confirmed that the Learner Lab refuses to create IAM roles and users, which is why the servers use LabRole. Checked the report's least-privilege policy in the IAM simulator.

**Problems and fixes**

- `infra/deploy.sh` stopped at the scaling policy, because AWS was still creating the role for Auto Scaling in the new account. The policy was added by hand, and the script now tries again for up to 2 minutes.
- The server health command in `docs/commands.md` printed "None" for the zone. It now reads the zone from Auto Scaling.

**AI use**

- Claude Code ran the scripts and tests in Dylan's signed-in browser with Dylan's approval, fixed the script, took the screenshots and wrote this entry. Dylan confirmed the email subscription, registered the test account and made a board.

**Not done yet**

- The live site in Sean's lab still has the old startup script and no Auto Scaling emails.
- The new retry in `infra/deploy.sh` has been tested only with an imitation `aws` command.
