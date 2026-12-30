"""All calls to AWS live in this file, so the rest of the app never uses boto3 directly."""
from datetime import datetime, timezone
from functools import lru_cache

import boto3
from botocore.exceptions import ClientError

REGION = "us-east-1"
USERS_TABLE = "classboard-users"
SECRET_KEY_PARAMETER = "/classboard/secret-key"


@lru_cache
def dynamodb():
    """Return one shared DynamoDB client. Creating a new one per request would waste CPU.

    The client taken from a boto3 resource accepts plain Python values, so we can
    write "abc" instead of {"S": "abc"}.
    """
    return boto3.resource("dynamodb", region_name=REGION).meta.client


def now_iso():
    """Return the current UTC time as text, for example 2027-01-02T09:30:00.123456+00:00."""
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def get_secret_key():
    """Read the cookie signing key that every instance shares."""
    ssm = boto3.client("ssm", region_name=REGION)
    reply = ssm.get_parameter(Name=SECRET_KEY_PARAMETER, WithDecryption=True)
    return reply["Parameter"]["Value"]


def create_user(email, password_hash, display_name):
    """Save a new board owner. Return False if the email is already registered."""
    try:
        dynamodb().put_item(
            TableName=USERS_TABLE,
            Item={
                "email": email,
                "password_hash": password_hash,
                "display_name": display_name,
                "created_at": now_iso(),
            },
            # DynamoDB checks this and saves in one action, so two people registering
            # the same email at the same moment cannot overwrite each other.
            ConditionExpression="attribute_not_exists(email)",
        )
    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise
    return True


def get_user(email):
    """Return the owner with this email, or None."""
    return dynamodb().get_item(TableName=USERS_TABLE, Key={"email": email}).get("Item")
