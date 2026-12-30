"""ClassBoard: a small sticky note board for classrooms."""
import os
import re
from functools import wraps

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import storage

MIN_PASSWORD_LENGTH = 8
MAX_NAME_LENGTH = 40
MAX_EMAIL_LENGTH = 254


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


# Gunicorn is started with "app:app", which means the object named app in app.py.
app = Flask(__name__)
app.config.update(
    SECRET_KEY=load_secret_key(),
    SESSION_COOKIE_HTTPONLY=True,  # JavaScript cannot read the cookie
    SESSION_COOKIE_SAMESITE="Lax",  # other sites cannot send POST requests as our user
    SESSION_COOKIE_SECURE=False,  # the site runs on HTTP, so True would break login
)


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
    session.pop("owner_email", None)
    session.pop("owner_name", None)
    return redirect(url_for("login"))


@app.get("/boards")
@login_required
def boards():
    return render_template("boards.html")
