# ClassBoard test results

Facts recorded during the tests on the live site in Sean's Learner Lab. Times are UTC, with Malaysia time (UTC+8) in brackets where it helps. The tests were run by Claude Code in Dylan's signed-in browser, with Dylan's agreement.

- **Site:** `http://classboard-alb-1968146423.us-east-1.elb.amazonaws.com` for Tests 1, 2, 3 and 5, and `http://classboard-alb-10643762.us-east-1.elb.amazonaws.com` for Test 4. Both are offline now, because each session gets a new address
- **Code on the servers:** commit `1ad8f20`
- **Servers at the start:** `i-039ea643516981fe8` (us-east-1a) and `i-09e2baab6b3d46489` (us-east-1b)
- **Test board:** `drgnkw3s`

| Test | Result |
| --- | --- |
| 1. Connectivity | Pass |
| 2. Data persistence | Pass |
| 3. Failover | Pass for recovery. The alarm email did not come in the first run. It came in a second run with server replacement paused |
| 4. Scaling | Pass |
| 5. Database restore | Pass |

## Test 1: connectivity

**Purpose:** show that a server behind the load balancer can write to and read from DynamoDB and S3, and that the app's features work through the load balancer.

**When:** 1 January 2027, 16:50 to 16:55 UTC (2 January, 00:50 to 00:55 Malaysia time).

| Check | Expected | Actual | Result |
| --- | --- | --- | --- |
| `/diagnostics` as a logged-in owner | DynamoDB and S3 pass | Both pass, answered by `i-09e2baab6b3d46489` (us-east-1b) | Pass |
| Test item in `classboard-notes` | Item `_diagnostics` / `check` | Present, created 16:50:56 UTC | Pass |
| Test object in S3 | `exports/_diagnostics/check.txt` | Present, 2 bytes, 16:50:57 UTC | Pass |
| Two students join and post 4 notes | Notes accepted and shown on the owner's page without a reload | 4 notes posted from 16:51:57 to 16:51:58 UTC, and they appeared | Pass |
| 20 refreshes of one board | Both servers answer | 10 from each server | Pass |
| Student deletes another student's note | Refused | 403 | Pass |
| Posting without joining, or to a closed board | Refused | 403 for both | Pass |
| Empty note, and a note of 281 characters | Refused | 400 for both | Pass |
| Owner pages without a login | Sent to the login page | 302 for the board and `/diagnostics` | Pass |
| CSV export | File saved in S3 and downloaded | 313 bytes in S3 at 16:52:35 UTC, and the download has the same size. The note that starts with `=` got a leading apostrophe | Pass |
| Rename, close and reopen | Change shown at once | Worked | Pass |
| QR code | Opens the join address | A program read the correct address from the screenshot | Pass |

**How it was done:** the owner's side was used in a real Chrome window. The two students were simulated with a Python script that made the same web requests as the page, each with its own session. They were not real browsers. The item and object were listed with the AWS CLI in CloudShell, not in the console's own tables.

**Evidence:** pages without a clock have their approximate capture time here.

| File | Capture time |
| --- | --- |
| `Test1_01_Diagnostics_Pass.jpg` | About 16:50:57 UTC |
| `Test1_02_DynamoDB_Item_And_S3_Object.jpg` | 16:51:20 UTC, visible in the image |
| `Test1_03_Board_With_Notes.jpg` | About 16:52:20 UTC |
| `Test1_04_Board_Closed.jpg` | About 16:52:40 UTC |
| `Test1_05_Export_In_S3_And_Email_Confirmed.jpg` | 16:53:57 UTC, visible in the image |
| `Test1_06_Export.csv` | Exported 16:52:34 UTC |

**Not tested:** a real phone or projector through the load balancer, scanning the QR code with a phone, "Copy link", and deleting a whole board. All of these except the projector were checked later: see Test 4, the phone check and the Copy link check.

## Test 2: data persistence

**Purpose:** show that the notes survive when a server is deleted, and that Auto Scaling replaces it.

**When:** 1 January 2027, 16:59 to 17:02 UTC (2 January, 00:59 to 01:02 Malaysia time).

**Steps:** put 5 notes on the board, checked that both servers were healthy, then terminated `i-09e2baab6b3d46489` (us-east-1b) with the Auto Scaling group's terminate command. The desired count stayed at 2.

| Event | Time (UTC) | After termination |
| --- | --- | --- |
| Termination requested, old server starts draining | 16:59:38 | 0 s |
| Auto Scaling launches `i-0eb1503ce22bd777f` (us-east-1b) | 16:59:54 | 16 s |
| New server first logged as healthy | 17:01:20 | 1 min 42 s |
| New server first answers a visitor | 17:01:21 | 1 min 43 s |

| Check | Expected | Actual | Result |
| --- | --- | --- | --- |
| Notes on the board | 5 before and after | 5 in every reply, including from the new server | Pass |
| Site stays up | The other server keeps answering | 54 requests from 16:59 to 17:01:26, one about every 2 seconds, and none failed | Pass |
| Replacement | A new server joins without help | `i-0eb1503ce22bd777f` joined and became healthy | Pass |

Target health was logged every 5 seconds or so, so these times can be a few seconds late.

**Evidence**

| File | Capture time |
| --- | --- |
| `Test2_01_Board_Before_5_Notes.jpg` | About 16:59:25 UTC |
| `Test2_02_Server_Terminated.jpg` | 16:59:38 UTC, visible in the image |
| `Test2_03_Board_During_Replacement.jpg` | About 16:59:52 UTC |
| `Test2_04_Health_Timeline.jpg` | 17:01:37 UTC, visible in the image |
| `Test2_05_Board_On_New_Server.jpg` | About 17:01:47 UTC |
| `Test2_06_ASG_Activity_History.jpg` | About 17:02:10 UTC. The event times are visible in Malaysia time |

**Not tested:** losing a whole Availability Zone, or both servers at once.

## Test 3: failover

**Purpose:** show that visitors can keep using the site when the app crashes on one server, that Auto Scaling replaces that server, and that an alarm email is sent.

**When:** 1 January 2027, 17:06 to 17:14 UTC (2 January, 01:06 to 01:14 Malaysia time).

**Steps:** with 2 healthy servers, the alarm at OK and the email subscription confirmed, connected to `i-039ea643516981fe8` (us-east-1a) with Session Manager and ran `sudo systemctl stop classboard`. `ReplaceUnhealthy` was not suspended.

| Event | Time (UTC) | After the stop |
| --- | --- | --- |
| App stopped | 17:06:48 | 0 s |
| First failed request | 17:06:50 | 2 s |
| Last failed request | 17:07:13 | 25 s |
| Target first logged as unhealthy | 17:07:22 | 34 s |
| Auto Scaling takes the server out of service | 17:08:49 | 2 min 1 s |
| Auto Scaling launches `i-0feb6b385b1dc5805` (us-east-1a) | 17:08:50 | 2 min 2 s |
| New server first logged as healthy, and first answers a visitor | 17:10:16 | 3 min 28 s |
| Old server finishes draining and is terminated | 17:14:11 | 7 min 23 s |

| Check | Expected | Actual | Result |
| --- | --- | --- | --- |
| Target marked unhealthy | After 2 failed checks, 15 seconds apart | Logged 34 s after the stop | Pass |
| Site stays up | The other server keeps answering | From the stop until 17:07:22, 7 of 14 requests failed with error 502. After that, none of 179 failed | Pass, with a short period of errors |
| Notes | 5 | 5 in every successful reply | Pass |
| Replacement | A new server joins without help | Healthy after 3 min 28 s | Pass |
| Alarm email | `classboard-unhealthy-host` fires | It stayed at OK, so no email was sent | **Fail** |

**Why the alarm did not fire:** it needs an unhealthy server in 2 one-minute periods in a row. CloudWatch recorded 1 unhealthy server at 17:07 and at 17:09, but 0 at 17:08. Our own log still showed the broken server as unhealthy until 17:08:49, so the 0 at 17:08 does not match it exactly. The likely reason is that CloudWatch took its 17:08 reading after Auto Scaling had removed the server, but we did not observe when the reading was taken. The 17:09 value fits the new server, which our log showed as unhealthy from 17:09:18 while it started up. Test 2 also gave a single unhealthy period, at 17:00, while its new server started. A longer fault does trigger the alarm, as the full alarm test below shows.

**Evidence**

| File | Capture time |
| --- | --- |
| `Test3_01_App_Stopped.jpg` | 17:06:48 UTC, visible in the image |
| `Test3_02_Target_Unhealthy.jpg` | About 17:07:25 UTC |
| `Test3_03_Recovery_Timeline.jpg` | 17:10:24 UTC, visible in the image |
| `Test3_04_Board_After_Recovery.jpg` | About 17:10:33 UTC |
| `Test3_05_Alarm_Stayed_OK.jpg` | 17:13:35 UTC, visible in the image |
| `Test3_06_ASG_Activity_History.jpg` | About 17:14:15 UTC. The event times are visible in Malaysia time |
| `Test3_07_Final_State.jpg` | 17:14:24 UTC, visible in the image |
| `Test3_08_Dashboard.jpg` | About 17:15:30 UTC. Shows the healthy and unhealthy servers during Tests 2 and 3, with times |

### Alarm email tests

Dylan approved two more tests after the alarm stayed at OK.

**Quick test.** This checks only that an email arrives. `classboard-high-cpu` was set to ALARM by hand, with the reason "Testing the email". It did not involve real CPU load.

| Event | Time (UTC) |
| --- | --- |
| Alarm set to ALARM, and the email action succeeded | 17:22:05 |
| Email shown in the inbox | 17:22 (01:22 Malaysia time) |
| Alarm back to OK by itself | 17:23:20 |

**Full test.** This checks that a real fault sends an email. `ReplaceUnhealthy` was suspended on the Auto Scaling group, so that the broken server stayed long enough for the alarm. Then the app was stopped on `i-0eb1503ce22bd777f` (us-east-1b).

| Event | Time (UTC) | After the stop |
| --- | --- | --- |
| `ReplaceUnhealthy` suspended, with 2 healthy servers | 17:24:09 | |
| App stopped | 17:24:36 | 0 s |
| Last failed request | 17:25:01 | 25 s |
| Target first logged as unhealthy | 17:25:02 | 26 s |
| `classboard-unhealthy-host` goes to ALARM, and the email action succeeds | 17:29:49 | 5 min 13 s |
| `ReplaceUnhealthy` resumed | 17:29:57 | 5 min 21 s |
| Auto Scaling starts to remove the broken server | 17:30:11 | 5 min 35 s |
| Auto Scaling launches `i-043218e6331f780c0` | 17:30:13 | 5 min 37 s |
| New server first logged as healthy, and first answers a visitor | 17:31:38 | 7 min 2 s |
| Alarm back to OK | 17:34:49 | 10 min 13 s |

| Check | Expected | Actual | Result |
| --- | --- | --- | --- |
| Alarm | Fires after 2 unhealthy minutes in a row | Fired on the 17:25 and 17:26 readings, but only at 17:29:49 | Pass |
| Alarm email | Arrives | Shown in the inbox at 17:29 (01:29 Malaysia time) | Pass |
| Site stays up | The other server keeps answering | From the stop until 17:25:02, 5 of 10 requests failed with error 502. After that, none of 277 failed before the shutdown | Pass, with a short period of errors |
| Notes | 5 | 5 in every successful reply | Pass |
| Replacement after resuming | A new server joins without help | Healthy 1 min 41 s after resuming | Pass |

**What this means:** with the normal settings, Auto Scaling replaced the broken server before the alarm could fire, so a single crash may send no email. The email is more useful when replacement does not solve the problem. We did not find out why the alarm took about 3 minutes longer than its 2 readings.

| File | Capture time |
| --- | --- |
| `Test3_09_Alarm_Email_Quick_Test.jpg` | About 17:23 UTC. The alarm time is visible in the image |
| `Test3_10_Quick_Test_Alarm.jpg` | 17:22:04 UTC, visible in the image |
| `Test3_11_Quick_Test_Back_To_OK.jpg` | 17:23:43 UTC, visible in the image |
| `Test3_12_Replacement_Paused.jpg` | 17:24:09 UTC, visible in the image |
| `Test3_13_App_Stopped_Full_Test.jpg` | 17:24:36 UTC, visible in the image |
| `Test3_14_Target_Unhealthy_Full_Test.jpg` | 17:26:26 UTC, visible in the image |
| `Test3_15_Alarm_Fired_And_Resumed.jpg` | 17:29:58 UTC, visible in the image |
| `Test3_16_Recovery_Full_Test.jpg` | 17:32:11 UTC, visible in the image |
| `Test3_17_Alarm_Back_To_OK_Full_Test.jpg` | 17:35:19 UTC, visible in the image |
| `Test3_20_Alarm_Email_Full_Test.jpg` | About 17:29 UTC. The alarm time is visible in the image |

**Not tested:** the high CPU and app error alarms with a real fault. There are no files numbered 18 or 19.

## Test 4: scaling

**Purpose:** show that Auto Scaling adds a server when the site is busy, that the new server takes visitors, and that the extra server is removed when the site is quiet.

**When:** 2 January 2027, from 04:41 UTC (12:41 Malaysia time).

**Steps:** started a new session with `infra/start-session.sh` and waited for 2 healthy servers. Dylan started `loadtest/locustfile.py` on a laptop in Malaysia with 200 simulated students. The number was raised in steps until average CPU passed 50%. Each student read the notes, or replaced their own note, every 5 seconds, spread over 10 boards.

| Students | Average CPU | Servers | Requests per second |
| --- | --- | --- | --- |
| 200 | About 7% | 2 | About 42 |
| 500 | About 23% | 2 | About 105 |
| 900 | About 48% | 2 | About 190 |
| 1,050 | 60% | 2 | About 220 |
| 1,050 | 40% | 3 | About 220 |

| Event | Time (UTC) |
| --- | --- |
| Load started, 200 students | 04:41:38 |
| 1,050 students reached | 04:49:48 |
| CPU above 50% (minutes 04:50, 04:51 and 04:52 at 60%) | 04:50 |
| Auto Scaling raises the desired number from 2 to 3 | 04:53:01 |
| Launch of `i-01e7af52027dc4ad4` (us-east-1b) | 04:53:07 |
| New server first answers a visitor | 04:54:29, which is 1 min 28 s after the decision |
| Average CPU down to 40% | 04:55 |
| Load stopped | 04:58:14 |
| Auto Scaling lowers the desired number from 3 to 2 | 05:13:14, which is 15 min after the load stopped |
| `i-01e7af52027dc4ad4` chosen for removal, and its connections closed | 05:13:25 |
| Only the 2 original servers answer | By about 05:13:36 |

| Check | Expected | Actual | Result |
| --- | --- | --- | --- |
| Server added | After 3 minutes above 50% | 2 to 3 servers, without help | Pass |
| New server used | It shares the traffic | It answered Locust, and the board's server line showed it | Pass |
| Errors | None | 0 of 166,779 requests failed | Pass |
| Response time | Not set in the design | Median 310 ms and 95% within 800 ms, measured from Malaysia. A request with no work to do already takes about 250 ms over that distance | |
| Server removed when quiet | After 15 minutes of low CPU | 3 to 2 servers, without help. CPU had been under 1% since 04:59 | Pass |

- With 1,050 students, the median response time was about 360 ms with 2 servers and about 280 ms with 3.
- The `classboard-high-cpu` alarm did not fire, as CPU stayed under its 70% limit.
- The dashboard shows one unhealthy server at 04:53. That was the new server while it was still starting.
- The runbook expected 300 to 700 students to be enough. It took about 1,000.

**Evidence**

| File | What it shows |
| --- | --- |
| `Test4_01_Three_Healthy_Targets.jpg` | 3 healthy targets, about 04:55 UTC |
| `Test4_02_ASG_Activity_Scale_Out.jpg` | The alarm that raised the number from 2 to 3, with times |
| `Test4_03_Board_On_Third_Server.jpg` | The test board answered by the new server, about 04:56 UTC |
| `Test4_04_Locust_Charts.jpg` | Requests, response times and students until 04:57 UTC. The gaps are from the browser tab being in the background |
| `Test4_05_Locust_Three_Servers.png`, `Test4_06_Locust_Results.png` | Terminal output: 3 servers answered, final totals |
| `Test4_Locust_Report.html` | Full Locust report |
| `Test4_07_ASG_Activity_Scale_In.jpg` | The alarm that lowered the number from 3 to 2, with times |
| `Test4_08_Dashboard.jpg` | The whole test on the dashboard: CPU, requests, response time, and 2 to 3 to 2 healthy servers |
| `Test4_09_Scale_In_CLI.jpg` | The same scaling history and the CPU for each minute, in CloudShell |

**Not tested:** a fourth server, which is the maximum, and a sudden rush with no gradual increase.

## Phone check through the load balancer

On 2 January 2027 at about 12:43 Malaysia time, while the load test was running, Dylan scanned the QR code to open the test board on a real Android phone over 5G, and posted and deleted a note. Dylan reported that only deletion felt slow on the big screen. This is expected: the phone waits 5 seconds for Undo before it tells the server, and the other screen refreshes every 5 seconds. Evidence: `Task12_01_Real_Phone_Board.png`. A real projector was not tested.

## Copy link check

On 2 January 2027 at about 14:34 Malaysia time, the "Copy link" button was clicked in Chrome, with the app running on a laptop. The button changed to "Link copied", the clipboard held exactly the join link shown on the page, and the label then changed back. It was not clicked on the AWS site, which runs the same code. Evidence: `Task12_02_Copy_Link.jpg`.

## Test 5: database restore

**Purpose:** show that deleted notes can be recovered from the automatic backups (point-in-time recovery).

**When:** 1 January 2027, 16:57 to 17:06 UTC (2 January, 00:57 to 01:06 Malaysia time).

| Event | Time (UTC) |
| --- | --- |
| 4 notes posted | 16:51:57 to 16:51:58 |
| 4 notes listed from the table. Latest restorable time was 16:52:53 | 16:57:52 |
| Student A's 2 notes deleted in the app | About 16:58:10 |
| Table checked: 2 notes left | 16:58:22 |
| Restore to 16:52:30 started, into the new table `classboard-notes-restored` | 16:58:58 |
| New table logged as ready | 17:02:49 |
| Notes compared | 17:06:06 |

| Check | Expected | Actual | Result |
| --- | --- | --- | --- |
| Restored notes | All 4, including the 2 deleted ones | All 4, with the same IDs, names and text | Pass |
| Live table | Not changed by the restore | Kept its 5 current notes | Pass |
| Time taken | Not set in the design | About 3 min 51 s | |

- A restore always creates a new table. The app keeps using `classboard-notes`, so a real recovery would also need the lost notes copied back. That step was not tested.
- The latest restorable time was about 5 minutes behind, so the newest changes cannot be recovered at once.
- Point-in-time recovery is **off** on the restored table. It is not copied from the original, so it must be turned on if that table is ever used.
- The restored table was deleted at 17:33:17 UTC with Dylan's approval. By 17:33:38 it was gone, and the three original tables had the same number of items as before: 1 board, 6 notes (5 notes and the `/diagnostics` item) and 2 users.

**Evidence**

| File | Capture time |
| --- | --- |
| `Test5_01_Before_4_Notes.jpg` | 16:57:52 UTC, visible in the image |
| `Test5_02_Board_After_Deletion.jpg` | About 16:58:18 UTC |
| `Test5_03_Table_After_Deletion.jpg` | 16:58:22 UTC, visible in the image |
| `Test5_04_Restore_Started.jpg` | 16:58:58 UTC, visible in the image |
| `Test5_05_Restored_Vs_Live.jpg` | 17:06:06 UTC, visible in the image |
| `Test5_06_Tables_Before_Deleting_Copy.jpg` | 17:32:46 UTC, visible in the image |
| `Test5_07_Restored_Copy_Deleted.jpg` | 17:33:17 to 17:33:38 UTC, visible in the image |

## Alarm email

- The `classboard-alarms` topic had no subscriptions at the start. One email address was subscribed at 16:50 UTC, and Dylan confirmed it. At 16:53:57 UTC the topic showed 1 confirmed and 0 pending.
- Two alarm emails arrived: a manual test at 17:22 UTC and a real fault at 17:29 UTC. See "Alarm email tests" under Test 3.

## Decisions

| Decision | Reason |
| --- | --- |
| Simulated the students with a script | Each needs a separate session, and a script can also send requests that the page would block |
| Renamed the board and left the new name | It proves that renaming works, and changing it back adds nothing |
| Did not show the subscribed address in any screenshot | The repository is public |
| Deleted 2 of the 4 notes for Test 5, not all | The live table then shows a clear difference from the restored one |
| Restored to 16:52:30 UTC | All 4 notes existed by then, and it was inside the restorable period |
| Used the Auto Scaling terminate command in Test 2, not the EC2 page | It can only act on this group, and it states that the desired count stays the same |
| Stopped the app on the older server in Test 3 | The newer one was only just past its 300-second grace period |
| Waited for the old server to finish draining before Test 3 | Only one disruption at a time |
| Did not suspend `ReplaceUnhealthy` or repeat Test 3 until Dylan approved it | It changes a safety setting |
| Suspended only `ReplaceUnhealthy`, with an automatic resume after 8 minutes at the latest | The group could not be left unable to replace broken servers |
| Waited for the alarm to clear and the old server to finish draining before the shutdown | Only one disruption at a time |
| Did not start Test 4 | The script registers an account on the live site |

## State after the five tests (17:14 UTC)

- 2 healthy servers: `i-0eb1503ce22bd777f` (us-east-1b) and `i-0feb6b385b1dc5805` (us-east-1a). Min 2, desired 2, max 4, with no suspended processes.
- The load balancer, alarms and original tables are unchanged. All three ClassBoard alarms are at OK.
- Added during the tests: the table `classboard-notes-restored`, one test board with 5 notes, one exported CSV, and one email subscription.
- Auto Scaling's own `AlarmLow` is in the ALARM state. This is normal when the site is quiet: it asks for fewer servers, but the minimum is 2.

## Shutdown (17:36 UTC)

With Dylan's approval, `bash infra/end-session.sh` was run once in CloudShell, without `--keep-alb`. This was its first run on AWS. It started at 17:36:30 UTC, ended by 17:36:33 and returned exit code 0. Nothing was suspended and both servers were healthy before it ran.

| Check after the shutdown | Actual | Result |
| --- | --- | --- |
| Auto Scaling group | Min 0, desired 0, max 4, no servers, no suspended processes | Pass |
| Servers | None left by 17:42:07, about 5 and a half minutes after the start | Pass |
| Load balancer | Deleted. The last successful request was at 17:36:34 | Pass |
| Tables | All three kept, with 1 board, 6 notes items and 2 users. Point-in-time recovery is on for each | Pass |
| Bucket and secret key | Bucket kept with its 2 objects. `/classboard/secret-key` kept as a SecureString | Pass |
| Alarm topic | Kept, with 1 confirmed subscription | Pass |
| `classboard-tg`, `classboard-lt` and the VPC | Kept | Pass |
| Alarms and dashboard | Kept. All three ClassBoard alarms are at OK | Pass |

- `classboard-unhealthy-host`, `classboard-app-errors` and the dashboard still point to the deleted load balancer. `infra/start-session.sh` updated them at the next start, described below.
- The Learner Lab showed $0.1 of $50 spent at 01:48 Malaysia time. The figure can lag.

| File | Capture time |
| --- | --- |
| `Task11_05_EndSession_Script.jpg` | 17:36:33 UTC, visible in the image |
| `Task11_06_State_After_Shutdown.jpg` | 17:42:48 to 17:43:06 UTC, visible in the image |

## Second session: start after a shutdown, and shutdown (2 January)

`bash infra/start-session.sh` was run at 04:37:42 UTC (12:37 Malaysia time), after the full shutdown above. It returned exit code 0. The site first answered at 04:39:29, and both servers answered by 04:39:34. Evidence: `Task11_07_StartSession_After_Shutdown.jpg`.

After Test 4, `bash infra/end-session.sh` was run at 05:16:08 UTC (13:16 Malaysia time), with Dylan's approval. It returned exit code 0 by 05:16:11.

| Check at 05:22:06 UTC | Actual | Result |
| --- | --- | --- |
| Servers and load balancer | None. The Auto Scaling group is at min 0, desired 0, max 4 | Pass |
| Tables | All three kept, with 1 board, 6 notes items and 3 users. Point-in-time recovery is on for each | Pass |
| Bucket, secret key, alarm topic, target group, launch template, VPC, dashboard | Kept | Pass |
| Alarms | Kept and at OK. The two that watch the load balancer had been moved to the second session's one | Pass |

- The board and notes counts are the same as before Test 4, so the load test removed its 10 boards and their notes. The extra user is its unused test account.
- Evidence: `Task11_08_State_After_Second_Shutdown.jpg`.

## Building in a new lab (3 January)

**Purpose:** show that the scripts can build the whole site in an empty account, and try the new logging and Auto Scaling emails on AWS.

**When and where:** Dylan's own Learner Lab, about 17:06 to 17:24 UTC on 2 January (01:06 to 01:24 on 3 January, Malaysia time). Sean's lab was not touched. Scripts from commit `06303e2`, app code from `deploy` at `1ad8f20`.

| Script | Time | Result |
| --- | --- | --- |
| `network.sh` | 35 s | Pass |
| `data.sh` | 41 s | Pass. The point-in-time recovery retry was not needed |
| `deploy.sh` | 22 s | **Fail** at the scaling policy: `ServiceLinkedRoleFailure`. Everything before it was created. The policy was added by hand a minute later |
| `monitoring.sh` | 11 s | Pass |
| `end-session.sh` | | Pass, exit code 0 |

`deploy.sh` now tries the scaling policy again for up to 2 minutes. The fix was tested with an imitation `aws` command only, because the role now exists in this account.

| Check | Actual | Result |
| --- | --- | --- |
| Two servers in two zones | `i-0bed50fe9a245690f` (us-east-1a) and `i-00295baa9a288b776` (us-east-1b), both healthy | Pass |
| `tests/live/check_features.py` | 8 of 8 checks passed, and 20 refreshes were split 10 and 10 | Pass |
| `/diagnostics` | DynamoDB and S3 both pass | Pass |
| Logs in CloudWatch | `/classboard/app`, one stream for each server, kept for 14 days | Pass |
| Log of a terminated server | Still readable, including the stop at 17:13:42 | Pass |
| Create an IAM role or user | Access denied for both. A policy could be created, and was deleted again | Lab limit confirmed |
| Policy from Listing 4.1 in the IAM simulator | Allows what the app needs. Denies `Scan`, `DeleteTable`, `s3:DeleteObject`, files outside `exports/` and `ec2:TerminateInstances` | Pass |

**Failover, third run** (app stopped with `systemctl stop` on `i-0bed50fe9a245690f`, normal settings):

| Event | Time (UTC) | After the stop |
| --- | --- | --- |
| App stopped | 17:13:42 | 0 s |
| First and last failed request | 17:13:43 and 17:14:00 | 1 s and 18 s |
| First logged as unhealthy | 17:14:12 | 30 s |
| Taken out of service | 17:17:14 | 3 min 32 s |
| Alarm fires, email sent | 17:18:17 | 4 min 35 s |
| `i-0e3b329737ad55385` first answers a visitor | 17:18:42 | 5 min 0 s |
| Alarm back to OK | 17:21:17 | 7 min 35 s |
| Old server terminated, Auto Scaling email sent | 17:22:56 | 9 min 14 s |

- From the stop until 17:14:12, 4 of 12 requests failed with error 502. After that, none of 147 failed. All 4 notes were in every successful reply.
- CloudWatch recorded one unhealthy server at 17:14, 17:15 and 17:16, so the alarm had enough readings. It still fired about 2 minutes after the second of those minutes ended.
- The server was less than 4 minutes old, so it was probably still inside its 300-second grace period. That would explain the slower replacement.
- The test board `labtest` was added straight to the boards table. Dylan registered the owner account and made a second board.
- After the end script ran at 17:24:02, the load balancer was gone at 17:25:43 and all servers were terminated by 17:29:46. The tables and logs were kept.
- Not tested there: scaling, database restore, CSV export and an instance refresh.
- Evidence: `NewLab_01` to `NewLab_14`.
