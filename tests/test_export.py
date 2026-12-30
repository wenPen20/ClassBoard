"""CSV export, the diagnostics page and the server details in the footer."""
import csv
import io
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import boto3
import pytest

import app as app_module
import storage
from app import app
from test_boards import new_board, new_owner, new_student, post_note

BUCKET = os.environ["CLASSBOARD_BUCKET"]


def read_export(url):
    """Return the saved file and its rows. The link's path is the file's key in the bucket."""
    key = urlparse(url).path.lstrip("/")
    saved = boto3.client("s3").get_object(Bucket=BUCKET, Key=key)
    return saved, list(csv.reader(io.StringIO(saved["Body"].read().decode("utf-8-sig"), newline="")))


# ---------- Export ----------


def test_export_has_every_note():
    owner = new_owner()
    board_id = new_board(owner)
    post_note(new_student(board_id, "Aina"), board_id, 'Commas, "quotes"\nand two lines')
    post_note(new_student(board_id, "美玲"), board_id, "很好 👍")
    owner.post(f"/boards/{board_id}/close")  # a closed board can still be exported

    reply = owner.post(f"/api/boards/{board_id}/export")
    saved, rows = read_export(reply.get_json()["url"])

    assert reply.status_code == 200
    assert rows[0] == ["Time (UTC)", "Name", "Note"]
    assert [row[1:] for row in rows[1:]] == [["Aina", 'Commas, "quotes"\nand two lines'], ["美玲", "很好 👍"]]
    assert saved["ContentDisposition"].startswith("attachment")


def test_export_link_is_signed_the_new_way_and_expires():
    owner = new_owner()
    board_id = new_board(owner)
    url = owner.post(f"/api/boards/{board_id}/export").get_json()["url"]
    query = parse_qs(urlparse(url).query)

    assert urlparse(url).path.startswith(f"/exports/{board_id}/")
    assert query["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"]
    assert query["X-Amz-Expires"] == ["300"]


@pytest.mark.parametrize("start", ["=", "+", "-", "@"])
def test_export_never_contains_a_formula(start):
    owner = new_owner()
    board_id = new_board(owner)
    post_note(new_student(board_id, start + "name"), board_id, start + "1+1")
    _, rows = read_export(owner.post(f"/api/boards/{board_id}/export").get_json()["url"])

    assert rows[1][1:] == [f"'{start}name", f"'{start}1+1"]


def test_only_the_owner_can_export():
    board_id = new_board(new_owner())
    url = f"/api/boards/{board_id}/export"

    assert new_owner("other@example.com").post(url).status_code == 403
    assert new_student(board_id, "Aina").post(url).status_code == 403
    assert new_owner("third@example.com").post("/api/boards/nothere1/export").status_code == 404
    assert "Contents" not in boto3.client("s3").list_objects_v2(Bucket=BUCKET)


# ---------- Diagnostics ----------


def test_diagnostics_passes_and_does_not_pile_up():
    owner = new_owner()
    for _ in range(2):
        page = owner.get("/diagnostics").get_data(as_text=True)
        assert "DynamoDB: pass" in page
        assert "S3: pass" in page

    assert len(storage.list_notes("_diagnostics")) == 1
    assert boto3.client("s3").list_objects_v2(Bucket=BUCKET)["KeyCount"] == 1


def test_diagnostics_shows_which_service_failed(monkeypatch):
    monkeypatch.setenv("CLASSBOARD_BUCKET", "wrong-bucket")
    reply = new_owner().get("/diagnostics")

    assert reply.status_code == 200
    assert b"DynamoDB: pass" in reply.data
    assert b"S3: fail, NoSuchBucket" in reply.data


def test_diagnostics_needs_a_login(client):
    assert client.get("/diagnostics").location == "/login"
    assert new_student(new_board(new_owner()), "Aina").get("/diagnostics").location == "/login"
    assert storage.list_notes("_diagnostics") == []


# ---------- Server details ----------


class PretendMetadata(BaseHTTPRequestHandler):
    """Behaves like IMDSv2 on an EC2 instance: no token, no answer."""

    def answer(self, status, text=""):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(text.encode())

    def do_PUT(self):
        asked_properly = self.path == "/api/token" and self.headers["X-aws-ec2-metadata-token-ttl-seconds"]
        self.answer(200, "the-token") if asked_properly else self.answer(400)

    def do_GET(self):
        answers = {"/meta-data/instance-id": "i-0abc", "/meta-data/placement/availability-zone": "us-east-1b"}
        if self.headers["X-aws-ec2-metadata-token"] != "the-token":
            self.answer(401)
        else:
            self.answer(200, answers[self.path])

    def log_message(self, *args):
        pass


def test_reads_the_instance_details_with_a_token(monkeypatch):
    server = HTTPServer(("127.0.0.1", 0), PretendMetadata)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(app_module, "METADATA_URL", f"http://127.0.0.1:{server.server_port}")
    try:
        assert app_module.load_server_details() == {"instance_id": "i-0abc", "availability_zone": "us-east-1b"}
    finally:
        server.shutdown()
        server.server_close()


def test_says_local_when_not_on_ec2(monkeypatch):
    monkeypatch.setattr(app_module, "METADATA_URL", "http://127.0.0.1:1")  # nothing listens here

    assert app_module.load_server_details()["instance_id"] == "local"


def test_every_page_and_the_notes_reply_show_the_server(monkeypatch):
    monkeypatch.setitem(app_module.SERVER_DETAILS, "instance_id", "i-0abc")
    monkeypatch.setitem(app_module.SERVER_DETAILS, "availability_zone", "us-east-1b")
    owner = new_owner()
    board_id = new_board(owner)
    new_visitor = app.test_client()

    for browser, path in [
        (new_visitor, "/login"),
        (new_visitor, "/register"),
        (new_visitor, f"/b/{board_id}"),
        (new_visitor, "/b/nothere1"),
        (owner, "/boards"),
        (owner, f"/boards/{board_id}"),
        (owner, f"/b/{board_id}"),
        (owner, "/diagnostics"),
    ]:
        assert "i-0abc, us-east-1b" in browser.get(path).get_data(as_text=True), path

    reply = owner.get(f"/api/boards/{board_id}/notes").get_json()
    assert (reply["instance_id"], reply["availability_zone"]) == ("i-0abc", "us-east-1b")
