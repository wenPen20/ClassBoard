# ClassBoard runbook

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

## If something goes wrong

| What you see | What to do |
| --- | --- |
| `No secret key` | Terminal 2 is new. Paste all of its lines again |
| `Could not connect to the endpoint URL` | Start terminal 1 |
| `Internal Server Error` in the browser and `ResourceNotFoundException` in terminal 2 | Terminal 1 was restarted. Run `.venv\Scripts\python tests\create_local.py` again, then register again |
| `ResourceInUseException` | The tables already exist. Skip `create_local.py` and start the app |
| `/health` fails on an instance | Run `sudo journalctl -u classboard -n 50 --no-pager` and send Wen Pin the output |
