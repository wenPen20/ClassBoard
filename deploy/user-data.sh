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

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now classboard
