"""Load test: many pretend students using ClassBoard at once, so Auto Scaling adds servers.

Each student does what the real page does: join a board, post a note, then ask for the
notes every 5 seconds. How to run it is in docs/runbook.md. Only use it on our own site.
"""
import random
import secrets

import requests
from locust import HttpUser, constant_pacing, events, task

# Several classes instead of one huge board. DynamoDB limits how fast one board can be read,
# and we want to test the servers, not that limit.
NUMBER_OF_BOARDS = 10

owner = requests.Session()  # the pretend lecturer, who stays logged in
board_ids = []
servers_seen = set()


@events.test_start.add_listener
def create_boards(environment, **kwargs):
    """Register a new lecturer and create the boards before any student arrives."""
    board_ids.clear()
    servers_seen.clear()
    owner.cookies.clear()
    site = environment.host.rstrip("/")
    account = {
        "email": f"loadtest-{secrets.token_hex(4)}@example.com",
        "display_name": "Load test",
        "password": secrets.token_hex(16),
    }
    try:
        owner.post(f"{site}/register", data=account, timeout=10).raise_for_status()
        for number in range(1, NUMBER_OF_BOARDS + 1):
            reply = owner.post(f"{site}/boards", data={"title": f"Load test, class {number}"}, timeout=10)
            reply.raise_for_status()
            board_ids.append(reply.url.split("/")[-1])  # we are sent to /boards/<board_id>
    except requests.RequestException as error:
        print(f"Stopped: could not create the boards. Is the site running? {error}")
        environment.runner.quit()
        return
    print(f"Watch the notes and the server line change here: {site}/b/{board_ids[0]}")


@events.test_stop.add_listener
def delete_boards(environment, **kwargs):
    """Delete the boards and their notes, so no test data is left on them."""
    site = environment.host.rstrip("/")
    for board_id in board_ids:
        try:
            owner.post(f"{site}/boards/{board_id}/delete", timeout=30).raise_for_status()
        except requests.RequestException as error:
            print(f"Could not delete board {board_id}: {error}")
    print(f"Servers that answered: {len(servers_seen)}")


class Student(HttpUser):
    # Start one action every 5 seconds, the same as POLL_EVERY in static/board.js.
    wait_time = constant_pacing(5)

    def on_start(self):
        """Runs once for each student."""
        board_id = random.choice(board_ids)
        self.notes_url = f"/api/boards/{board_id}/notes"
        self.note_id = None
        self.client.post(f"/b/{board_id}/join", data={"display_name": "Student"}, name="Join a board")
        self.post_note()

    # The numbers in @task are weights: 19 of every 20 actions only read the notes.
    @task(19)
    def read_notes(self):
        reply = self.client.get(self.notes_url, name="Read notes")
        if reply.ok:
            board = reply.json()
            server = f"{board['instance_id']}, {board['availability_zone']}"
            if server not in servers_seen:
                servers_seen.add(server)
                print(f"New server answered: {server}")

    @task(1)
    def replace_note(self):
        """Delete our note and post another, so the boards do not keep growing."""
        if self.note_id:
            self.client.delete(f"{self.notes_url}/{self.note_id}", name="Delete a note")
        self.post_note()

    def post_note(self):
        text = "The health check kept failing because it needed the database."
        reply = self.client.post(self.notes_url, json={"text": text}, name="Post a note")
        self.note_id = reply.json()["note_id"] if reply.ok else None
