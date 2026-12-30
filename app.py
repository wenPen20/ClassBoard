"""ClassBoard: a small sticky note board for classrooms."""
import csv
import io
import os
import re
import secrets
from functools import wraps
from urllib.request import Request, urlopen

import segno
from botocore.exceptions import ClientError
from flask import Flask, abort, redirect, render_template, request, session, url_for
from markupsafe import Markup
from werkzeug.security import check_password_hash, generate_password_hash

import storage

MIN_PASSWORD_LENGTH = 8
MAX_NAME_LENGTH = 40
MAX_EMAIL_LENGTH = 254
MAX_TITLE_LENGTH = 200
MAX_NOTE_LENGTH = 280

# Every EC2 instance can ask this address about itself. It does not exist anywhere else.
METADATA_URL = "http://169.254.169.254/latest"


def load_secret_key():
    """Return the key that signs the session cookies.

    Every server must use the same key. Otherwise a user would be logged out
    whenever the load balancer sent them to a different server.
    """
    key = os.environ.get("SECRET_KEY")  # local work only, never set on the servers
    if key:
        return key
    try:
        return storage.get_secret_key()
    except Exception as error:
        raise RuntimeError(
            "No secret key. On AWS, create the Parameter Store parameter "
            f"{storage.SECRET_KEY_PARAMETER}. On a laptop, set SECRET_KEY."
        ) from error


def load_server_details():
    """Return this instance's ID and Availability Zone, or "local" when not on EC2.

    Amazon Linux 2023 uses IMDSv2: first ask for a token, then send it with each question.
    """

    def ask(path, headers, method="GET"):
        with urlopen(Request(METADATA_URL + path, headers=headers, method=method), timeout=1) as reply:
            return reply.read().decode()

    try:
        token = ask("/api/token", {"X-aws-ec2-metadata-token-ttl-seconds": "60"}, method="PUT")
        headers = {"X-aws-ec2-metadata-token": token}
        return {
            "instance_id": ask("/meta-data/instance-id", headers),
            "availability_zone": ask("/meta-data/placement/availability-zone", headers),
        }
    except OSError:  # no answer, or an error reply
        return {"instance_id": "local", "availability_zone": "not on EC2"}


# Gunicorn is started with "app:app", which means the object named app in app.py.
app = Flask(__name__)
app.config.update(
    SECRET_KEY=load_secret_key(),
    SESSION_COOKIE_HTTPONLY=True,  # JavaScript cannot read the cookie
    SESSION_COOKIE_SAMESITE="Lax",  # other sites cannot send POST requests as our user
    SESSION_COOKIE_SECURE=False,  # the site runs on HTTP, so True would break login
)

# Read once at startup. It never changes while the server runs, so it is safe to keep in memory.
SERVER_DETAILS = load_server_details()


@app.context_processor
def server_details():
    """Give every template instance_id and availability_zone, for the line at the bottom."""
    return SERVER_DETAILS


def login_required(view):
    """Send visitors who are not logged in to the login page."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if "owner_email" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def log_in(user):
    """Remember the owner in the signed cookie. Nothing is stored on the server."""
    session["owner_email"] = user["email"]
    session["owner_name"] = user["display_name"]


def clean_email(value):
    """Use lowercase, so A@x.com and a@x.com are the same account."""
    return value.strip().lower()


def find_register_error(email, password, display_name):
    """Return a message if the registration form is wrong, or None if it is fine."""
    if len(email) > MAX_EMAIL_LENGTH or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Enter a valid email address."
    if not 1 <= len(display_name) <= MAX_NAME_LENGTH:
        return f"Enter a display name of 1 to {MAX_NAME_LENGTH} characters."
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Use a password of at least {MIN_PASSWORD_LENGTH} characters."
    return None


@app.get("/health")
def health():
    """Answer the load balancer's health check.

    This must not call DynamoDB, S3 or anything else. If it did, a short database
    problem would make every instance look unhealthy, and Auto Scaling would
    replace servers that are working fine.
    """
    return {"status": "ok"}


@app.get("/")
def home():
    return redirect(url_for("boards" if "owner_email" in session else "login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    email = clean_email(request.form.get("email", ""))
    display_name = request.form.get("display_name", "").strip()
    password = request.form.get("password", "")

    error = find_register_error(email, password, display_name)
    status = 400
    if error is None:
        if storage.create_user(email, generate_password_hash(password), display_name):
            log_in({"email": email, "display_name": display_name})
            return redirect(url_for("boards"))
        error = "This email is already registered. Log in instead."
        status = 409

    # Show the form again with what they typed, except the password.
    page = render_template("register.html", error=error, email=email, display_name=display_name)
    return page, status


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = clean_email(request.form.get("email", ""))
    password = request.form.get("password", "")

    # DynamoDB rejects an empty key, so do not look up an empty email.
    user = storage.get_user(email) if 0 < len(email) <= MAX_EMAIL_LENGTH else None
    if user and check_password_hash(user["password_hash"], password):
        log_in(user)
        return redirect(url_for("boards"))

    # The same message for both cases, so it does not reveal which emails exist.
    return render_template("login.html", error="Wrong email or password.", email=email), 401


@app.post("/logout")
def logout():
    session.clear()  # classroom computers are shared, so leave nothing behind
    return redirect(url_for("login"))


# ---------- The owner's boards ----------


def find_board(board_id):
    """Return the board, or stop with 404 if it does not exist."""
    return storage.get_board(board_id) or abort(404)


def is_owner(board):
    return session.get("owner_email") == board["owner_email"]


def find_own_board(board_id):
    """Return the board, or stop with 403 if it belongs to another owner."""
    board = find_board(board_id)
    if not is_owner(board):
        abort(403)
    return board


def read_title():
    """Return the title from the form, or stop with 400 if its length is wrong."""
    title = " ".join(request.form.get("title", "").split())  # one line, single spaces
    if not 1 <= len(title) <= MAX_TITLE_LENGTH:
        abort(400, f"Write a question of 1 to {MAX_TITLE_LENGTH} characters.")
    return title


@app.errorhandler(404)
def not_found(error):
    return render_template("not_found.html"), 404


@app.get("/boards")
@login_required
def boards():
    return render_template("boards.html", boards=storage.list_boards(session["owner_email"]))


@app.post("/boards")
@login_required
def create_board():
    board = storage.create_board(session["owner_email"], read_title())
    return redirect(url_for("owner_board", board_id=board["board_id"]))


@app.get("/boards/<board_id>")
@login_required
def owner_board(board_id):
    board = find_own_board(board_id)
    # Built from the address the visitor used, so it still works when the load balancer changes.
    join_url = f"{request.host_url}b/{board_id}"
    qr_svg = Markup(segno.make(join_url, micro=False).svg_inline(border=2, omitsize=True))
    return render_template("board.html", board=board, join_url=join_url, qr_svg=qr_svg)


@app.post("/boards/<board_id>/rename")
@login_required
def rename_board(board_id):
    find_own_board(board_id)
    storage.update_board(board_id, "title", read_title())
    return redirect(url_for("boards"))


@app.post("/boards/<board_id>/close")
@login_required
def close_board(board_id):
    find_own_board(board_id)
    storage.update_board(board_id, "is_open", False)
    return redirect(url_for("boards"))


@app.post("/boards/<board_id>/reopen")
@login_required
def reopen_board(board_id):
    find_own_board(board_id)
    storage.update_board(board_id, "is_open", True)
    return redirect(url_for("boards"))


@app.post("/boards/<board_id>/delete")
@login_required
def delete_board(board_id):
    find_own_board(board_id)
    storage.delete_board(board_id)
    return redirect(url_for("boards"))


def safe_cell(value):
    """Stop Excel from running a note as a formula. A leading ' makes it plain text."""
    return "'" + value if value.startswith(("=", "+", "-", "@")) else value


def notes_to_csv(notes):
    """Return the notes as a CSV file."""
    file = io.StringIO()
    writer = csv.writer(file)
    writer.writerow(["Time (UTC)", "Name", "Note"])
    for note in notes:
        time = note["created_at"][:19].replace("T", " ")  # a form Excel reads as a date
        writer.writerow([time, safe_cell(note["author_name"]), safe_cell(note["text"])])
    # "utf-8-sig" adds a mark at the start, or Excel would garble accents, Chinese and emoji.
    return file.getvalue().encode("utf-8-sig")


@app.post("/api/boards/<board_id>/export")
def export_board(board_id):
    """Save the notes in S3 and return a download link. Called by static/board.js."""
    find_own_board(board_id)
    return {"url": storage.save_export(board_id, notes_to_csv(storage.list_notes(board_id)))}


# ---------- Diagnostics ----------


def run_check(check):
    """Return None if the check passes, or a short reason if it fails."""
    try:
        check()
    except Exception as error:  # whatever went wrong, show it as a fail instead of an error page
        app.logger.exception("Diagnostics check failed")  # the full details go to the server's log
        return error.response["Error"]["Code"] if isinstance(error, ClientError) else type(error).__name__
    return None


@app.get("/diagnostics")
@login_required
def diagnostics():
    """Show whether this instance can write to and read from DynamoDB and S3."""
    results = {"DynamoDB": run_check(storage.check_dynamodb), "S3": run_check(storage.check_s3)}
    return render_template("diagnostics.html", results=results)


# ---------- Joining a board ----------


def join_as(name):
    """Remember a participant in the signed cookie.

    Keep an ID they already have, or they could no longer delete their earlier notes.
    """
    session.setdefault("participant_id", secrets.token_hex(16))
    session["participant_name"] = name


@app.get("/b/<board_id>")
def student_board(board_id):
    board = find_board(board_id)
    if "participant_id" not in session:
        if not is_owner(board):
            return render_template("join.html", board=board)
        join_as(session["owner_name"])  # the owner already has a name
    return render_template("student.html", board=board, participant_name=session["participant_name"])


@app.post("/b/<board_id>/join")
def join_board(board_id):
    board = find_board(board_id)
    name = request.form.get("display_name", "").strip()
    if not 1 <= len(name) <= MAX_NAME_LENGTH:
        error = f"Enter a name of 1 to {MAX_NAME_LENGTH} characters."
        return render_template("join.html", board=board, error=error, name=name), 400
    join_as(name)
    return redirect(url_for("student_board", board_id=board_id))


# ---------- Notes, called by static/board.js ----------


def can_delete(note, board):
    """Owners can delete any note. Participants can delete their own while the board is open."""
    if is_owner(board):
        return True
    return board["is_open"] and note["participant_id"] == session.get("participant_id")


def note_for_browser(note, board):
    """Leave out participant_id, because it decides who may delete the note."""
    return {
        "note_id": note["note_id"],
        "text": note["text"],
        "author_name": note["author_name"],
        "can_delete": can_delete(note, board),
    }


@app.get("/api/boards/<board_id>/notes")
def list_notes(board_id):
    """Every open page asks for this every 5 seconds."""
    board = find_board(board_id)
    return {
        "title": board["title"],
        "is_open": board["is_open"],
        "notes": [note_for_browser(note, board) for note in storage.list_notes(board_id)],
        **SERVER_DETAILS,
    }


@app.post("/api/boards/<board_id>/notes")
def create_note(board_id):
    board = find_board(board_id)
    if "participant_id" not in session:
        return {"error": "Join the board first."}, 403
    if not board["is_open"]:
        return {"error": "This board is closed."}, 403

    data = request.get_json(silent=True)
    text = data.get("text") if isinstance(data, dict) else None
    text = text.strip() if isinstance(text, str) else ""
    if not 1 <= len(text) <= MAX_NOTE_LENGTH:
        return {"error": f"Write 1 to {MAX_NOTE_LENGTH} characters."}, 400

    note = storage.create_note(board_id, text, session["participant_name"], session["participant_id"])
    return note_for_browser(note, board), 201


@app.delete("/api/boards/<board_id>/notes/<note_id>")
def delete_note(board_id, note_id):
    board = find_board(board_id)
    note = storage.get_note(board_id, note_id) or abort(404)
    if not can_delete(note, board):
        return {"error": "You cannot delete this note."}, 403
    storage.delete_note(board_id, note_id)
    return "", 204
