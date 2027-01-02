# ClassBoard runbook

Commands for AWS and the five tests are in `docs/commands.md`.

Commands are for PowerShell on Windows. Run them from the project folder.

## First time only

Needs Python 3.11 (3.10 also works).

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

Run the second line again whenever a requirements file changes.

## Run the app on your laptop

This uses a pretend AWS on your laptop, so it costs nothing and needs no AWS login.

**Terminal 1: the pretend AWS**

```powershell
.venv\Scripts\python -m moto.server -p 5055
```

**Terminal 2: the app**

```powershell
$env:AWS_ENDPOINT_URL = "http://127.0.0.1:5055"
$env:AWS_DEFAULT_REGION = "us-east-1"
$env:AWS_ACCESS_KEY_ID = "local"
$env:AWS_SECRET_ACCESS_KEY = "local"
$env:SECRET_KEY = "local-only"
$env:CLASSBOARD_BUCKET = "classboard-exports-local"
.venv\Scripts\python tests\create_local.py
.venv\Scripts\python -m flask --app app run --port 8000
```

Open http://127.0.0.1:8000 and register with any made-up email. To act as a student, open a board's join link in a private window.

Press `Ctrl+C` in both terminals to stop. Stopping terminal 1 erases all local accounts and boards.

After changing Python code or a template, stop the app and run the last line again.

### Try it on a phone

The phone and the laptop must be on the same home network. In terminal 2, use this as the last line instead:

```powershell
.venv\Scripts\python -m flask --app app run --host 0.0.0.0 --port 8000
```

Run `ipconfig` to find the laptop's IPv4 address. On the laptop, open `http://THAT-ADDRESS:8000` (not `127.0.0.1`, or the QR code will not work on the phone). Create a board, then scan its QR code with the phone.

Anyone on the same network can open the app while it runs, so do not do this on campus or public Wi-Fi. Export CSV works only on the laptop here.

## Run the tests

```powershell
.venv\Scripts\python -m pytest -q
```

The pretend AWS does not need to be running. It takes one to two minutes.

## Put new code on AWS

```powershell
git push origin main:deploy
```

Instances copy the code only when they launch, so replace the running ones afterwards. Once the Auto Scaling group exists, do that with an instance refresh.

To check an instance, connect with Session Manager and run:

```bash
curl -s localhost:8000/health
```

It should print `{"status":"ok"}`.

## Run the load test

This is for Test 4 (scaling). Only run it on our own site, with the lab session started and both servers healthy. Use the address that `start-session.sh` prints.

```powershell
.venv\Scripts\python -m locust -f loadtest\locustfile.py --host http://PASTE-THE-ADDRESS-HERE
```

1. Open http://localhost:8089. Enter 200 users and a ramp up of 5, then start.
2. Watch **Average CPU** on the ClassBoard dashboard in CloudWatch. It is about 2 minutes behind.
3. Every 3 minutes, press **Edit** and add users, until CPU stays between 55% and 65%. On 2 January it took about 1,000 users, so go up in steps of 200 to 400 until CPU reaches 45%.
4. Stop adding users there. If the servers are too busy to answer health checks, Auto Scaling replaces them instead of only adding more.
5. Keep it running for at least 10 more minutes. The terminal prints `New server answered` when each new server joins.
6. Press **Stop** and wait for `Servers that answered` in the terminal before pressing `Ctrl+C`. The script is deleting its boards. Scaling back in takes about 15 minutes.

The terminal also prints a link to one of the test boards. Open it to see the notes and the server line change.

Each run leaves one unused account, `loadtest-...@example.com`, in the users table.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| `No secret key` | Terminal 2 is new. Paste all of its lines again |
| `Could not connect to the endpoint URL` | Start terminal 1 |
| `Internal Server Error` in the browser and `ResourceNotFoundException` in terminal 2 | Terminal 1 was restarted. Run `.venv\Scripts\python tests\create_local.py` again, then register again |
| `ResourceInUseException` | The tables already exist. Skip `create_local.py` and start the app |
| `/health` fails on an instance | Run `sudo tail -n 50 /var/log/classboard.log` and send Wen Pin the output. If that file does not exist, the server has the old startup script: run `sudo journalctl -u classboard -n 50 --no-pager` |
