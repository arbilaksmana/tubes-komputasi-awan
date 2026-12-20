#!/usr/bin/env bash
# Jalankan di instance DATABASE SERVER (Ubuntu 24.04).
#   sudo bash setup-db.sh <PRIVATE_IP_WEB_1> <PRIVATE_IP_WEB_2>
# Contoh: sudo bash setup-db.sh 172.31.10.11 172.31.10.12
set -euo pipefail

WEB1_IP="${1:?Pemakaian: setup-db.sh <PRIVATE_IP_WEB_1> <PRIVATE_IP_WEB_2>}"
WEB2_IP="${2:?Pemakaian: setup-db.sh <PRIVATE_IP_WEB_1> <PRIVATE_IP_WEB_2>}"
APP_PASS="${APP_PASS:-labapp-secret}"   # ganti: APP_PASS='password-kuat' sudo -E bash ...

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y mysql-server

# MySQL hanya mendengar di private IP VPC (bukan publik).
PRIV_IP=$(hostname -I | awk '{print $1}')
mkdir -p /etc/mysql/mysql.conf.d
cat > /etc/mysql/mysql.conf.d/labku.cnf <<EOF
[mysqld]
bind-address = ${PRIV_IP}
EOF
systemctl restart mysql
systemctl enable mysql

# Skema + seed (upload folder sql/ ke instance ini dulu, atau git clone repo).
SQL_DIR="$(cd "$(dirname "$0")/../sql" && pwd)"
mysql --default-character-set=utf8mb4 < "${SQL_DIR}/schema.sql"
mysql --default-character-set=utf8mb4 < "${SQL_DIR}/seed.sql"

# Akun aplikasi hanya boleh connect dari 2 web instance (bukan '%').
mysql <<EOF
CREATE USER IF NOT EXISTS 'labapp'@'${WEB1_IP}' IDENTIFIED BY '${APP_PASS}';
CREATE USER IF NOT EXISTS 'labapp'@'${WEB2_IP}' IDENTIFIED BY '${APP_PASS}';
GRANT SELECT, INSERT, UPDATE, DELETE ON labku.* TO 'labapp'@'${WEB1_IP}';
GRANT SELECT, INSERT, UPDATE, DELETE ON labku.* TO 'labapp'@'${WEB2_IP}';
FLUSH PRIVILEGES;
EOF

echo "OK. Database 'labku' siap di ${PRIV_IP}:3306 (hanya untuk ${WEB1_IP}, ${WEB2_IP})."
mysql -e "SELECT user, host FROM mysql.user WHERE user='labapp';"
