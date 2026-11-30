#!/bin/bash
# Amazon Linux 2023 user data. Paste this as the instance user data.
# Set REPO_URL to the GitHub repo before you launch. The repo must be public.
set -euo pipefail

REPO_URL="https://github.com/cs390f26/order-race.git"
APP_DIR=/home/ec2-user/order-race

dnf install -y git mariadb105-server python3.12 python3.12-pip

systemctl enable --now mariadb

for _ in $(seq 1 30); do
    mysqladmin ping --silent && break
    sleep 1
done
mysqladmin ping --silent

PASSWORD=$(openssl rand -hex 16)

mysql --user=root <<SQL
CREATE USER IF NOT EXISTS 'root'@'127.0.0.1' IDENTIFIED BY '${PASSWORD}';
ALTER USER 'root'@'127.0.0.1' IDENTIFIED BY '${PASSWORD}';
GRANT ALL PRIVILEGES ON *.* TO 'root'@'127.0.0.1' WITH GRANT OPTION;
ALTER USER 'root'@'localhost' IDENTIFIED BY '${PASSWORD}';
FLUSH PRIVILEGES;
SQL

sudo -u ec2-user git clone "$REPO_URL" "$APP_DIR"
sudo -u ec2-user touch "$APP_DIR/orders.log"

printf 'MYSQL_PASSWORD=%s\n' "$PASSWORD" > "$APP_DIR/.env"
chown ec2-user:ec2-user "$APP_DIR/.env"
chmod 600 "$APP_DIR/.env"

sudo -u ec2-user python3.12 -m venv "$APP_DIR/.venv"
sudo -u ec2-user "$APP_DIR/.venv/bin/pip" install -r "$APP_DIR/requirements.txt"
sudo -u ec2-user "$APP_DIR/.venv/bin/pip" install -e "$APP_DIR"

cp "$APP_DIR/deploy/order-race.service" /etc/systemd/system/order-race.service
systemctl daemon-reload

sudo -u ec2-user bash -c "cd '$APP_DIR' && .venv/bin/resetdb 8"

systemctl enable --now order-race
