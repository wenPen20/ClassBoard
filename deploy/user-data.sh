#!/bin/bash
set -euxo pipefail
dnf install -y git python3.11 python3.11-pip
git clone --depth 1 --branch deploy https://github.com/wenPen20/ClassBoard.git /opt/classboard
python3.11 -m venv /opt/classboard/venv
/opt/classboard/venv/bin/pip install -r /opt/classboard/requirements.txt
cat > /etc/systemd/system/classboard.service <<'EOF'
[Unit]
Description=ClassBoard
Wants=network-online.target
After=network-online.target

[Service]
User=ec2-user
WorkingDirectory=/opt/classboard
Environment=AWS_DEFAULT_REGION=us-east-1
Environment=CLASSBOARD_BUCKET=classboard-exports-g15-2026
ExecStart=/opt/classboard/venv/bin/gunicorn --workers 2 --bind 0.0.0.0:8000 app:app
Restart=on-failure
StandardOutput=append:/var/log/classboard.log
StandardError=append:/var/log/classboard.log

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now classboard

# Copy the app's log to CloudWatch, so it is still there after this server is replaced.
# This comes last, and a problem here does not stop the site.
{
  dnf install -y amazon-cloudwatch-agent &&
  cat > /opt/aws/amazon-cloudwatch-agent/etc/classboard.json <<'EOF' &&
{
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [
          {
            "file_path": "/var/log/classboard.log",
            "log_group_name": "/classboard/app",
            "log_stream_name": "{instance_id}",
            "retention_in_days": 14
          }
        ]
      }
    }
  }
}
EOF
  /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s \
    -c file:/opt/aws/amazon-cloudwatch-agent/etc/classboard.json
} || echo "The app is running, but its log is not being copied to CloudWatch."
