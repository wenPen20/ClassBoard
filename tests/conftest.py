"""Shared test setup. Moto pretends to be AWS, so the tests need no account."""
import os

# These must be set before app.py is imported, because it reads the secret key at startup.
os.environ.pop("AWS_ENDPOINT_URL", None)
os.environ.pop("AWS_PROFILE", None)
os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["CLASSBOARD_BUCKET"] = "classboard-exports-test"

import boto3
import pytest
from moto import mock_aws

import storage
from app import app
from create_local import create_tables


@pytest.fixture(autouse=True)
def aws():
    """Give every test its own empty, pretend AWS."""
    with mock_aws():
        storage.dynamodb.cache_clear()
        storage.s3.cache_clear()
        create_tables(boto3.client("dynamodb", region_name="us-east-1"))
        boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=os.environ["CLASSBOARD_BUCKET"])
        yield
    storage.dynamodb.cache_clear()
    storage.s3.cache_clear()


@pytest.fixture
def client():
    """A browser with its own cookies."""
    return app.test_client()
