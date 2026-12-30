# ClassBoard: instructions for AI agents

These rules apply to every AI agent in this project, including Claude Code and Antigravity. This is the only rules file. Do not add a `CLAUDE.md` or `CLAUDE.local.md`, because Claude Code would then ignore this one.

ClassBoard is a sticky note board for classrooms (like a small Padlet), running on AWS. It is Group 15's CSC3074 group project. The marks are mostly for the cloud architecture, so keep the app small.

The submitted architecture document is our plan and reference point, not a fixed contract. We update the design as we learn. Still ask before changing a name, port, key or limit below, because the app and the AWS scripts must match. Record every change in `docs/work-log.md`, because it goes in the final report.

## How to work with us

1. Do one build step at a time, then stop. Do not start the next step until asked.
2. After each step, explain in plain language what was built, why it works that way and how to test it. Each of us has to defend this code in a viva.
3. Prefer simple, readable code over clever code. No extra frameworks, services or features.
4. Run the tests before saying a step is done. If something was not tested, say so.
5. Commit only when asked, with a clear message, under the Git account of the person at the keyboard. Never push to `deploy` unless asked.
6. Never create, change or delete AWS resources yourself. Write the script or give the command, and we will run it.
7. `docs/action-plan.md` holds the tasks, owners, due dates and statuses. Read it at the start of a session. When a task starts, gets stuck or finishes, update its status there, in the same commit as the work. Mark a task Done only if it was checked, and say what was not tested. Edit that file: do not make a new version or a PDF. Ask before changing an owner or a due date.
8. At the end of a session, add an entry to `docs/work-log.md`: date, who, what was done, problems and fixes, and what AI was used for. The report needs all of these.

| Member | Works on |
| --- | --- |
| Wen Pin | Flask app, tests and load test script (`app.py`, `storage.py`, `templates/`, `static/`, `tests/`, `loadtest/`) |
| Sean | Network, startup script, launch template, load balancer, Auto Scaling (`deploy/`, `infra/`) |
| Dylan | Page design (`docs/design/`, and the look of `templates/` and `static/`); alarms and dashboard (`infra/monitoring.sh`), restore test, cost tracking, group report draft |

## Stack and layout

Python 3.11, Flask, Jinja templates, plain JavaScript, boto3, `segno` for QR codes, Gunicorn on port 8000. No React, no WebSockets, no SQL database.

```
app.py                 Flask object must be called app
storage.py             all DynamoDB, S3 and Parameter Store calls
templates/  static/
tests/                 pytest with moto, no real AWS needed
requirements.txt       flask, boto3, segno, gunicorn
requirements-dev.txt   pytest, moto[server], locust
deploy/user-data.sh    EC2 startup script
infra/                 AWS CLI scripts we run in CloudShell
loadtest/locustfile.py
docs/action-plan.md    tasks and their status
docs/work-log.md       what happened in each session
docs/document-style-guide.md  format and writing style for the report
```

## Data

| Table | Keys | Other fields |
| --- | --- | --- |
| `classboard-users` | `email` (PK) | `password_hash`, `display_name`, `created_at` |
| `classboard-boards` | `board_id` (PK); index `owner-index`: `owner_email` (PK), `created_at` (SK) | `title`, `is_open` |
| `classboard-notes` | `board_id` (PK), `note_id` (SK) | `text`, `author_name`, `participant_id`, `created_at` |

- `board_id` is also the short join code. Create users and boards with a conditional write so nothing is overwritten.
- `note_id` must sort by time: a 13-digit millisecond timestamp, a dash, then a short random part. Seconds alone would mix up notes posted in the same second, and `#` breaks URLs.
- Store times as ISO 8601 in UTC.
- `text` is a DynamoDB reserved word, so use `ExpressionAttributeNames`.
- Follow `LastEvaluatedKey` when querying notes.
- Exports go to `exports/<board_id>/<timestamp>.csv` in the bucket named by the `CLASSBOARD_BUCKET` environment variable, which the startup script sets.

**Allowed AWS calls only:** DynamoDB `GetItem`, `PutItem`, `UpdateItem`, `DeleteItem`, `Query`; S3 `PutObject` and `GetObject` under `exports/`; SSM `GetParameter` under `/classboard/`. No `Scan`, batch or list calls. This keeps the app within the least-privilege policy in our submitted document.

## What the app does

- **Owners** register and log in with email and password (Werkzeug salted hashes). They create, rename, close and delete boards, delete any note, and export to CSV. A board's title is a question of 1 to 200 characters. Deleting a board also deletes its notes, one `DeleteItem` at a time.
- **Participants** open `/b/<board_id>`, type a display name only, add notes of 1 to 280 characters and delete only their own. A closed board is read-only for them.
- **Join link and QR code** are built from the address of the incoming request (`request.host_url`), never a fixed hostname. The load balancer passes the original host through.
- **Refresh:** the page polls `GET /api/boards/<board_id>/notes` every 5 seconds. The reply includes the notes, the board state, and the instance ID and Availability Zone, which the page shows in the footer.
- **Export** returns a presigned link that expires after 5 minutes. Create the S3 client with `region_name="us-east-1"` and `Config(signature_version="s3v4")`: boto3 otherwise signs these links the old way, which new buckets reject.
- **`GET /health`** returns 200 and touches nothing else.
- **`GET /diagnostics`** is for logged-in owners only. It writes and reads one item in `classboard-notes` under board ID `_diagnostics`, and one object under `exports/_diagnostics/`. Use fixed keys so test data does not pile up, and show pass or fail for each.

## Rules that are easy to break

- **No state on the server.** There are several instances with two workers each. Nothing goes in global variables or on disk; sessions live in signed cookies.
- **Secret key:** read `/classboard/secret-key` from Parameter Store at startup. Use a `SECRET_KEY` environment variable only for local work. If neither exists, fail with a clear error.
- **Cookies:** `HttpOnly` and `SameSite=Lax`, but not `Secure`. The site runs on HTTP, so a `Secure` cookie would break login.
- **Instance details:** Amazon Linux 2023 needs an IMDSv2 token, so request the token first, then read the instance ID and Availability Zone. Use a 1-second timeout, read them once at startup, and show `local` when not on EC2.
- **Check permissions on the server** for every change. Changes use POST or DELETE, never GET. Do not send `participant_id` to the browser; send `can_delete` instead.
- **Show user text with `textContent` or Jinja escaping**, never `innerHTML`.
- **CSV export:** put `'` in front of cells that start with `=`, `+`, `-` or `@`.
- **Never commit** AWS keys, passwords or `.env` files, and never ask us to paste them into the chat.

## Running it locally

Gunicorn does not run on Windows, so run the app locally with `flask --app app run --port 8000`. Moto stands in for AWS:

1. Start `moto_server -p 5055`.
2. Set `AWS_ENDPOINT_URL=http://127.0.0.1:5055`, `AWS_DEFAULT_REGION=us-east-1`, dummy AWS keys, `SECRET_KEY` and `CLASSBOARD_BUCKET`.
3. Create the tables and bucket with `tests/create_local.py`.

Shell scripts must keep Linux line endings or they fail on EC2, so `.gitattributes` needs `*.sh text eol=lf`.

## Design

Dylan owns the look and feel. Read `docs/design/research.md` before changing a template or stylesheet. Once `docs/design/DESIGN.md` exists, it is the authority on colour, type, spacing and motion.

- It must feel fast: respond to every press at once, and show a new note immediately instead of waiting for the next poll.
- Keep animations under 300ms, animate only `transform` and `opacity`, and respect `prefers-reduced-motion`.
- Design the board for two screens: a projector at the front of a room and a phone in the hand.
- Plain CSS only. Serve fonts and icons from `static/`, not from another site.
- Avoid unnecessary labels and descriptions. Let the layout do the explaining.
- The site runs on HTTP, so `navigator.clipboard` fails once deployed. "Copy link" needs a fallback.
- Design skills are in `.claude/skills/`, with the same copies in `.agents/skills/` for other agents.

## AWS facts

- Region `us-east-1`, in an AWS Academy Learner Lab. Custom IAM roles cannot be created there. Instances use `LabInstanceProfile` (LabRole).
- VPC `10.0.0.0/16`; public subnets `10.0.1.0/24` (us-east-1a) and `10.0.2.0/24` (us-east-1b); no private subnets or NAT gateway; gateway endpoints for S3 and DynamoDB.
- `alb-sg`: in 80 from anywhere, out 8000 to `app-sg`. `app-sg`: in 8000 from `alb-sg`, out 443.
- Load balancer HTTP 80 to target group HTTP 8000, health check `/health` every 15 seconds.
- Auto Scaling: t3.micro, Amazon Linux 2023, min 2, desired 2, max 4, target 50% CPU, load balancer health checks, 300-second grace period, detailed monitoring on.
- Alarms to SNS: CPU above 70% for 3 minutes, `UnHealthyHostCount` at least 1 for 2 minutes, `HTTPCode_Target_5XX_Count` above 10 in 5 minutes.
- Port 53 rules are not needed: security groups do not filter traffic to the VPC's own DNS server.
- Connect to instances with Session Manager. The launch template also has the `vockey` key pair as a backup: if Session Manager is blocked, allow port 22 from one member's IP, then remove the rule.
- If the lab blocks SecureString, use a plain String parameter and record it in `docs/work-log.md`.
- Tag everything `Project=ClassBoard`.
- Instances clone the `deploy` branch once, at launch. After a push to `deploy`, start an instance refresh or they keep running the old code.
- The repository must be public by the first deployment, or that clone fails.
- A re-created load balancer gets a new address and ID, so the start-of-session script must also update its two alarms and the dashboard.

## Build steps

| Step | Build | Done when | Due |
| --- | --- | --- | --- |
| 1 | Layout, `.gitignore`, `.gitattributes`, `/health`, first test | `/health` returns 200 locally; pushed to `deploy` when we ask | 2 Jan |
| 2 | `storage.py`, local setup script, register, login, logout | Tests pass, including a wrong password and a duplicate email | 2 Jan |
| 3 | Boards, join page, notes, polling | Two browsers see each other's notes; nobody can delete another person's note | 2 Jan |
| 4 | Export, QR code, `/diagnostics`, server footer | Export downloads; `/diagnostics` passes | 4 Jan |
| 5 | `infra/` scripts: network, data, deployment, monitoring, and start and end of a lab session | Reviewed and run by the owner | 1 to 5 Jan |
| 6 | Bug fixes through the load balancer | Every feature works with two instances | 6 Jan |
| 7 | `loadtest/locustfile.py` | Average CPU passes 50% and new instances join | 7 Jan |

If time runs out, drop renaming and closing boards first, then the QR code. Keep login, notes, export and the server footer.

The end-of-session script sets the Auto Scaling group's min and desired to 0 and deletes the load balancer, unless told to keep it for the viva.

## Optional tool: REA

REA (Reverse Engineer Anything) adds reverse-engineering tools to an AI agent. ClassBoard does not depend on it.

- Each member decides whether to install it on their own laptop, from outside this repository: `npx rea-agents setup --client claude_code` (for Claude Code). The agent may run this when that member asks, after showing them the planned changes.
- Do not add it to `requirements.txt`, `deploy/user-data.sh` or the app.
- Use it only when asked, on software we are allowed to inspect. Studying how another product behaves is fine. Copying its code, artwork or visual design is not, because the project must be original.
