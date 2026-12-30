"""ClassBoard: a small sticky note board for classrooms."""
from flask import Flask

# Gunicorn is started with "app:app", which means the object named app in app.py.
app = Flask(__name__)


@app.get("/health")
def health():
    """Answer the load balancer's health check.

    This must not call DynamoDB, S3 or anything else. If it did, a short database
    problem would make every instance look unhealthy, and Auto Scaling would
    replace servers that are working fine.
    """
    return {"status": "ok"}
