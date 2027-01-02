"""Test 1: two pretend students use a real board, and the app must refuse what it should.

Create an open board first, then run this from the project folder:
    python tests/live/check_features.py http://SITE-ADDRESS BOARD-CODE

It adds four notes to the board and leaves them there. It needs no login.
"""
import collections
import sys

import requests

if len(sys.argv) != 3:
    sys.exit(__doc__)
site, board = sys.argv[1].rstrip("/"), sys.argv[2]
notes_url = f"{site}/api/boards/{board}/notes"
failed = False


def check(name, expected, actual):
    global failed
    failed = failed or expected != actual
    print("PASS" if expected == actual else "FAIL", "|", name, "| expected", expected, "| got", actual)


def join(name):
    student = requests.Session()
    student.post(f"{site}/b/{board}/join", data={"display_name": name}, timeout=10).raise_for_status()
    return student


def post(student, text):
    return student.post(notes_url, json={"text": text}, timeout=10)


a, b = join("Student A"), join("Student B")
first = post(a, "Load balancers spread visitors across servers")
first.raise_for_status()
new_ids = {first.json()["note_id"]}
for student, text in [
    (a, "Backups let us undo a mistake"),
    (b, "Notes are stored in DynamoDB, not on the servers"),
    (b, "=1+1 should stay as text in the CSV"),
]:
    reply = post(student, text)
    reply.raise_for_status()
    new_ids.add(reply.json()["note_id"])

notes = b.get(notes_url, timeout=10).json()["notes"]
check("B sees all four new notes", 4, len(new_ids & {note["note_id"] for note in notes}))
check("The private participant ID is not sent", False, any("participant_id" in note for note in notes))
check("B deletes A's note", 403, b.delete(f"{notes_url}/{first.json()['note_id']}", timeout=10).status_code)
check("A note of 281 characters", 400, post(b, "x" * 281).status_code)
check("An empty note", 400, post(b, "  ").status_code)
check("A note without joining", 403, requests.post(notes_url, json={"text": "no join"}, timeout=10).status_code)
for path in (f"/boards/{board}", "/diagnostics"):
    page = requests.get(site + path, allow_redirects=False, timeout=10)
    check(f"{path} without a login", 302, page.status_code)

servers = collections.Counter(a.get(notes_url, timeout=10).json()["instance_id"] for _ in range(20))
print("20 refreshes were answered by", dict(servers))
sys.exit(1 if failed else 0)
