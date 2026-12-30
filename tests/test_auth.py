import boto3
import pytest

import app as app_module
import storage
from app import app

OWNER = {"email": "owner@example.com", "display_name": "Ms Tan", "password": "correct-horse"}


def test_register_logs_in_and_saves_only_a_hash(client):
    response = client.post("/register", data=OWNER)

    assert response.status_code == 302
    assert response.location == "/boards"
    assert b"Ms Tan" in client.get("/boards").data
    user = storage.get_user("owner@example.com")
    assert "password" not in user
    assert OWNER["password"] not in user["password_hash"]


def test_duplicate_email_is_rejected_and_changes_nothing(client):
    client.post("/register", data=OWNER)
    before = storage.get_user("owner@example.com")

    # Different capital letters must still count as the same account.
    again = {"email": "OWNER@example.com", "display_name": "Someone", "password": "another-one"}
    response = app.test_client().post("/register", data=again)

    assert response.status_code == 409
    assert storage.get_user("owner@example.com") == before


@pytest.mark.parametrize(
    "change",
    [
        {"email": "not-an-email"},
        {"email": "a" * 250 + "@example.com"},
        {"display_name": "   "},
        {"display_name": "x" * 41},
        {"password": "short12"},
    ],
)
def test_bad_registration_is_rejected(client, change):
    response = client.post("/register", data={**OWNER, **change})

    assert response.status_code == 400
    assert client.get("/boards").status_code == 302


def test_login_with_correct_password(client):
    app.test_client().post("/register", data=OWNER)

    response = client.post("/login", data={"email": " Owner@Example.com ", "password": "correct-horse"})

    assert response.location == "/boards"
    assert client.get("/boards").status_code == 200


def test_wrong_password_and_unknown_email_look_the_same(client):
    app.test_client().post("/register", data=OWNER)

    wrong = client.post("/login", data={"email": "owner@example.com", "password": "wrong-password"})
    unknown = client.post("/login", data={"email": "nobody@example.com", "password": "wrong-password"})

    assert wrong.status_code == unknown.status_code == 401
    assert b"Wrong email or password." in wrong.data
    assert b"Wrong email or password." in unknown.data
    assert client.get("/boards").status_code == 302


def test_empty_login_is_rejected(client):
    assert client.post("/login", data={}).status_code == 401


def test_logout(client):
    client.post("/register", data=OWNER)

    assert client.get("/logout").status_code == 405  # changes must not use GET
    assert client.post("/logout").location == "/login"
    assert client.get("/boards").location == "/login"


def test_cookie_settings(client):
    cookie = client.post("/register", data=OWNER).headers["Set-Cookie"]

    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie
    assert "Secure" not in cookie


def test_display_name_is_escaped(client):
    client.post("/register", data={**OWNER, "display_name": "<script>x</script>"})

    page = client.get("/boards").data
    assert b"<script>" not in page
    assert b"&lt;script&gt;" in page


def test_secret_key_comes_from_parameter_store(monkeypatch):
    monkeypatch.delenv("SECRET_KEY")
    ssm = boto3.client("ssm", region_name="us-east-1")
    ssm.put_parameter(Name="/classboard/secret-key", Value="from-aws", Type="SecureString")

    assert app_module.load_secret_key() == "from-aws"


def test_missing_secret_key_gives_a_clear_error(monkeypatch):
    monkeypatch.delenv("SECRET_KEY")

    with pytest.raises(RuntimeError, match="No secret key"):
        app_module.load_secret_key()
