"""Create the tables and bucket in a local moto server. This never touches real AWS.

The tests also use create_tables, so both always have the same table design.
"""
import os
import sys
from urllib.parse import urlparse

import boto3

REGION = "us-east-1"


def key(name, key_type):
    return {"AttributeName": name, "KeyType": key_type}


def text(name):
    return {"AttributeName": name, "AttributeType": "S"}


def create_tables(dynamodb):
    dynamodb.create_table(
        TableName="classboard-users",
        KeySchema=[key("email", "HASH")],
        AttributeDefinitions=[text("email")],
        BillingMode="PAY_PER_REQUEST",
    )
    dynamodb.create_table(
        TableName="classboard-boards",
        KeySchema=[key("board_id", "HASH")],
        AttributeDefinitions=[text("board_id"), text("owner_email"), text("created_at")],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "owner-index",
                "KeySchema": [key("owner_email", "HASH"), key("created_at", "RANGE")],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    dynamodb.create_table(
        TableName="classboard-notes",
        KeySchema=[key("board_id", "HASH"), key("note_id", "RANGE")],
        AttributeDefinitions=[text("board_id"), text("note_id")],
        BillingMode="PAY_PER_REQUEST",
    )


def main():
    # Stop unless we are talking to this computer, so nobody creates real resources by mistake.
    endpoint = os.environ.get("AWS_ENDPOINT_URL", "")
    if urlparse(endpoint).hostname not in ("127.0.0.1", "localhost"):
        sys.exit("Set AWS_ENDPOINT_URL=http://127.0.0.1:5055 first. This script is for local use only.")
    bucket = os.environ.get("CLASSBOARD_BUCKET")
    if not bucket:
        sys.exit("Set CLASSBOARD_BUCKET first, for example classboard-exports-local.")

    # The endpoint is passed in directly, so no other AWS setting can send these calls elsewhere.
    create_tables(boto3.client("dynamodb", region_name=REGION, endpoint_url=endpoint))
    boto3.client("s3", region_name=REGION, endpoint_url=endpoint).create_bucket(Bucket=bucket)
    print("Created 3 tables and the bucket", bucket)


if __name__ == "__main__":
    main()
