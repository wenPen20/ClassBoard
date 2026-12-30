"""All calls to AWS live in this file, so the rest of the app never uses boto3 directly."""
import os
import secrets
import time
from datetime import datetime, timezone
from functools import lru_cache

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

REGION = "us-east-1"
USERS_TABLE = "classboard-users"
BOARDS_TABLE = "classboard-boards"
NOTES_TABLE = "classboard-notes"
SECRET_KEY_PARAMETER = "/classboard/secret-key"

# No 0, 1, i, l or o, because they are easy to mix up when read from a projector.
JOIN_CODE_LETTERS = "abcdefghjkmnpqrstuvwxyz23456789"
JOIN_CODE_LENGTH = 8

EXPORT_LINK_SECONDS = 5 * 60
DIAGNOSTICS_ID = "_diagnostics"  # never a real board, because join codes have no underscore


@lru_cache
def dynamodb():
    """Return one shared DynamoDB client. Creating a new one per request would waste CPU.

    The client taken from a boto3 resource accepts plain Python values, so we can
    write "abc" instead of {"S": "abc"}.
    """
    return boto3.resource("dynamodb", region_name=REGION).meta.client


@lru_cache
def s3():
    """Return one shared S3 client.

    s3v4 is the current way to sign links. Without it, boto3 can use an old way that
    new buckets reject.
    """
    return boto3.client("s3", region_name=REGION, config=Config(signature_version="s3v4"))


def bucket():
    """Return the export bucket's name, which the startup script sets."""
    return os.environ["CLASSBOARD_BUCKET"]


def now_iso():
    """Return the current UTC time as text, for example 2027-01-02T09:30:00.123456+00:00."""
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def get_secret_key():
    """Read the cookie signing key that every instance shares."""
    ssm = boto3.client("ssm", region_name=REGION)
    reply = ssm.get_parameter(Name=SECRET_KEY_PARAMETER, WithDecryption=True)
    return reply["Parameter"]["Value"]


def condition_failed(error):
    """Tell "DynamoDB refused because our condition was false" apart from a real error."""
    return error.response["Error"]["Code"] == "ConditionalCheckFailedException"


def put_new(table, key, item):
    """Save an item only if its key is unused. Return False if it is taken.

    DynamoDB checks and saves in one action, so two requests at the same moment
    cannot overwrite each other.
    """
    try:
        dynamodb().put_item(TableName=table, Item=item, ConditionExpression=f"attribute_not_exists({key})")
    except ClientError as error:
        if condition_failed(error):
            return False
        raise
    return True


def query_all(**query):
    """Return every item a query matches. One reply holds at most 1 MB, so ask until it is done."""
    items = []
    while True:
        reply = dynamodb().query(**query)
        items += reply["Items"]
        if "LastEvaluatedKey" not in reply:
            return items
        query["ExclusiveStartKey"] = reply["LastEvaluatedKey"]


# ---------- Users ----------


def create_user(email, password_hash, display_name):
    """Save a new board owner. Return False if the email is already registered."""
    user = {
        "email": email,
        "password_hash": password_hash,
        "display_name": display_name,
        "created_at": now_iso(),
    }
    return put_new(USERS_TABLE, "email", user)


def get_user(email):
    """Return the owner with this email, or None."""
    return dynamodb().get_item(TableName=USERS_TABLE, Key={"email": email}).get("Item")


# ---------- Boards ----------


def create_board(owner_email, title):
    """Save a new open board and return it."""
    while True:
        board = {
            "board_id": "".join(secrets.choice(JOIN_CODE_LETTERS) for _ in range(JOIN_CODE_LENGTH)),
            "owner_email": owner_email,
            "title": title,
            "is_open": True,
            "created_at": now_iso(),
        }
        # In the very rare case that the join code is taken, try another one.
        if put_new(BOARDS_TABLE, "board_id", board):
            return board


def get_board(board_id):
    """Return the board with this join code, or None."""
    reply = dynamodb().get_item(TableName=BOARDS_TABLE, Key={"board_id": board_id}, ConsistentRead=True)
    return reply.get("Item")


def list_boards(owner_email):
    """Return an owner's boards, newest first.

    An index is updated a moment after its table, so a change can take a moment to show here.
    """
    return query_all(
        TableName=BOARDS_TABLE,
        IndexName="owner-index",
        KeyConditionExpression="owner_email = :owner",
        ExpressionAttributeValues={":owner": owner_email},
        ScanIndexForward=False,
    )


def update_board(board_id, field, value):
    """Change the title or is_open of a board."""
    try:
        dynamodb().update_item(
            TableName=BOARDS_TABLE,
            Key={"board_id": board_id},
            UpdateExpression="SET #field = :value",
            # Without this, updating a board that was just deleted would bring back half of it.
            ConditionExpression="attribute_exists(board_id)",
            ExpressionAttributeNames={"#field": field},
            ExpressionAttributeValues={":value": value},
        )
    except ClientError as error:
        if not condition_failed(error):
            raise


def delete_board(board_id):
    """Delete a board and its notes.

    Close it first, so nobody adds notes while we delete. Remove the board itself last:
    if something fails halfway, it is still in the owner's list and they can try again.
    """
    update_board(board_id, "is_open", False)
    for note in list_notes(board_id):
        delete_note(board_id, note["note_id"])
    dynamodb().delete_item(TableName=BOARDS_TABLE, Key={"board_id": board_id})


# ---------- Notes ----------


def create_note(board_id, text, author_name, participant_id):
    """Save a note and return it."""
    note = {
        "board_id": board_id,
        # Milliseconds first, so notes sort by time. The random part keeps two notes
        # from the same millisecond apart.
        "note_id": f"{time.time_ns() // 1_000_000:013d}-{secrets.token_hex(4)}",
        "text": text,
        "author_name": author_name,
        "participant_id": participant_id,
        "created_at": now_iso(),
    }
    dynamodb().put_item(TableName=NOTES_TABLE, Item=note)
    return note


def get_note(board_id, note_id):
    """Return one note, or None."""
    reply = dynamodb().get_item(
        TableName=NOTES_TABLE, Key={"board_id": board_id, "note_id": note_id}, ConsistentRead=True
    )
    return reply.get("Item")


def list_notes(board_id):
    """Return a board's notes, oldest first."""
    return query_all(
        TableName=NOTES_TABLE,
        KeyConditionExpression="board_id = :board",
        ExpressionAttributeValues={":board": board_id},
        # Always include a note saved a moment ago. Otherwise it could flicker off the screen.
        ConsistentRead=True,
    )


def delete_note(board_id, note_id):
    dynamodb().delete_item(TableName=NOTES_TABLE, Key={"board_id": board_id, "note_id": note_id})


# ---------- Exports ----------


def save_export(board_id, csv_bytes):
    """Save a CSV file in the private bucket and return a link that works for 5 minutes."""
    now = datetime.now(timezone.utc)
    key = f"exports/{board_id}/{now:%Y%m%dT%H%M%SZ}.csv"
    s3().put_object(
        Bucket=bucket(),
        Key=key,
        Body=csv_bytes,
        ContentType="text/csv; charset=utf-8",
        # Makes the browser download the file instead of opening it over the board.
        ContentDisposition=f'attachment; filename="classboard-{board_id}.csv"',
    )
    # This only signs the address with our own permissions. It does not call AWS.
    return s3().generate_presigned_url(
        "get_object", Params={"Bucket": bucket(), "Key": key}, ExpiresIn=EXPORT_LINK_SECONDS
    )


# ---------- Diagnostics ----------

# Both checks use a fixed key, so each run replaces the last one and test data does not pile up.


def check_dynamodb():
    """Write one item and read it back. Any problem raises an error."""
    key = {"board_id": DIAGNOSTICS_ID, "note_id": "check"}
    dynamodb().put_item(TableName=NOTES_TABLE, Item={**key, "text": "ok", "created_at": now_iso()})
    if get_note(**key)["text"] != "ok":
        raise ValueError("DynamoDB returned the wrong text")


def check_s3():
    """Write one file and read it back. Any problem raises an error."""
    place = {"Bucket": bucket(), "Key": f"exports/{DIAGNOSTICS_ID}/check.txt"}
    s3().put_object(**place, Body=b"ok")
    if s3().get_object(**place)["Body"].read() != b"ok":
        raise ValueError("S3 returned the wrong text")
