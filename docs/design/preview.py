"""Try the real templates with made-up data. This is not the app and never runs on AWS.

Run from the project folder:  python docs/design/preview.py
Then open http://127.0.0.1:8001/boards (lecturer) or http://127.0.0.1:8001/b/k7m2qx (student).

Everything is kept in memory and is lost when it stops. The routes and JSON are the ones
described in docs/design/HANDOFF.md, but there is no login and no permission checking here.
"""
import secrets
import time
from pathlib import Path

import segno
from flask import Flask, abort, redirect, render_template, request, session
from markupsafe import Markup

ROOT = Path(__file__).resolve().parents[2]
app = Flask(__name__, template_folder=ROOT / "templates", static_folder=ROOT / "static")
app.secret_key = "preview-only"

LONG = (
    "Think about the last two weeks of your group project. What is one problem that slowed your "
    "team down, what did you try first, and what would you tell another team to do differently?"
)
boards = {}
notes = {}


def add_board(board_id, title, created_at, is_open=True):
    boards[board_id] = {"board_id": board_id, "title": title, "created_at": created_at, "is_open": is_open}
    notes[board_id] = []


def add_note(board_id, text, name, participant_id=""):
    note_id = f"{int(time.time() * 1000):013d}-{secrets.token_hex(3)}"
    note = {"note_id": note_id, "text": text, "author_name": name, "participant_id": participant_id}
    notes[board_id].append(note)
    return note


add_board("p3x9wd", "One thing you want covered before the test", "2026-12-08T02:00:00+00:00", False)
add_board("h5t8zn", LONG, "2026-12-15T02:00:00+00:00")
add_board("k7m2qx", "What slowed your team down this week?", "2026-12-30T02:00:00+00:00")
for board_id in ("p3x9wd", "h5t8zn", "k7m2qx"):
    for text, name in [
        ("Security groups. We blocked our own load balancer for two hours.", "Aina"),
        ("Waiting for the lab to start again after the timer ran out", "Marcus"),
        ("Nobody agreed on table names, so we had three versions of the same table.", "Priya"),
        ("Merge conflicts", "Wei Jie"),
        ("The health check kept failing because it needed the database.", "Hafiz"),
        ("Works on my laptop, not on EC2", "Chloe"),
        ("We wrote the report last instead of as we went.", "Daniel"),
        ("Python version on the server was older than ours", "Nurul"),
    ]:
        add_note(board_id, text, name)


@app.context_processor
def server_details():
    return {"instance_id": "local", "availability_zone": "preview"}


def find_board(board_id):
    return boards.get(board_id) or abort(404)


@app.errorhandler(404)
def not_found(error):
    return render_template("not_found.html"), 404


def for_browser(note, is_owner):
    mine = bool(note["participant_id"]) and note["participant_id"] == session.get("participant_id")
    shown = {key: note[key] for key in ("note_id", "text", "author_name")}
    return {**shown, "can_delete": is_owner or mine}


def is_owner_page():
    """Preview only. The real app must check the logged-in owner's session instead."""
    return "/boards/" in (request.referrer or "")


@app.get("/", endpoint="home")
@app.get("/boards", endpoint="boards")
def boards_page():
    session["owner_name"] = "Ms Tan"
    return render_template("boards.html", boards=sorted(boards.values(), key=lambda b: b["created_at"], reverse=True))


@app.get("/login", endpoint="login")
def login_page():
    return render_template("login.html", error=request.args.get("error"))


@app.get("/register", endpoint="register")
def register_page():
    return render_template("register.html", error=request.args.get("error"))


@app.post("/logout", endpoint="logout")
def logout():
    return redirect("/login")


@app.post("/boards")
def create_board():
    board_id = secrets.token_hex(3)
    add_board(board_id, request.form["title"].strip(), time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()))
    return redirect(f"/boards/{board_id}")


@app.get("/boards/<board_id>")
def owner_board(board_id):
    join_url = f"{request.host_url}b/{board_id}"
    qr_svg = Markup(segno.make(join_url, micro=False).svg_inline(border=2, omitsize=True))
    return render_template("board.html", board=find_board(board_id), join_url=join_url, qr_svg=qr_svg)


@app.post("/boards/<board_id>/<action>")
def change_board(board_id, action):
    board = find_board(board_id)
    if action == "rename":
        board["title"] = request.form["title"].strip()
    elif action in ("close", "reopen"):
        board["is_open"] = action == "reopen"
    elif action == "delete":
        del boards[board_id], notes[board_id]
    return redirect("/boards")


@app.get("/b/<board_id>")
def student_board(board_id):
    board = find_board(board_id)
    if "participant_id" not in session:
        return render_template("join.html", board=board)
    return render_template("student.html", board=board, participant_name=session["participant_name"])


@app.post("/b/<board_id>/join")
def join_board(board_id):
    session["participant_id"] = secrets.token_hex(8)
    session["participant_name"] = request.form["display_name"].strip()
    return redirect(f"/b/{board_id}")


@app.get("/api/boards/<board_id>/notes")
def list_notes(board_id):
    board = find_board(board_id)
    return {
        "title": board["title"],
        "is_open": board["is_open"],
        "notes": [for_browser(note, is_owner_page()) for note in notes[board_id]],
        **server_details(),
    }


@app.post("/api/boards/<board_id>/notes")
def post_note(board_id):
    if not find_board(board_id)["is_open"]:
        return {"error": "This board is closed."}, 403
    text = request.get_json()["text"].strip()
    if not 1 <= len(text) <= 280:
        return {"error": "Write 1 to 280 characters."}, 400
    note = add_note(board_id, text, session["participant_name"], session["participant_id"])
    return for_browser(note, False), 201


@app.delete("/api/boards/<board_id>/notes/<note_id>")
def delete_note(board_id, note_id):
    find_board(board_id)
    notes[board_id] = [note for note in notes[board_id] if note["note_id"] != note_id]
    return "", 204


@app.post("/api/boards/<board_id>/export")
def export_notes(board_id):
    find_board(board_id)
    return {"url": "data:text/csv,The%20preview%20has%20no%20export"}


if __name__ == "__main__":
    app.run(port=8001)
