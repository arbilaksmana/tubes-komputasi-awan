#!/usr/bin/env bash
# Jalankan di MASING-MASING instance WEB SERVER (Ubuntu 24.04).
#   sudo bash setup-web.sh <PRIVATE_IP_DB> <INSTANCE_ID>
# Web-1: sudo bash setup-web.sh 172.31.10.20 1
# Web-2: sudo bash setup-web.sh 172.31.10.20 2
set -euo pipefail

DB_IP="${1:?Pemakaian: setup-web.sh <PRIVATE_IP_DB> <INSTANCE_ID 1|2>}"
INSTANCE_ID="${2:?INSTANCE_ID harus 1 atau 2}"
APP_PASS="${APP_PASS:-labapp-secret}"   # harus sama dengan yang dipakai setup-db.sh

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y apache2 php libapache2-mod-php php-mysql

# Deploy kode aplikasi (upload folder app/ ke instance ini dulu, atau git clone repo).
APP_DIR="$(cd "$(dirname "$0")/../app" && pwd)"
rm -rf /var/www/html/*
cp -r "${APP_DIR}/." /var/www/html/
chown -R www-data:www-data /var/www/html

# Environment untuk PHP-FPM/mod_php via Apache: SetEnv di vhost.
cat > /etc/apache2/sites-available/000-default.conf <<EOF
<VirtualHost *:80>
    DocumentRoot /var/www/html
    SetEnv DB_HOST ${DB_IP}
    SetEnv DB_NAME labku
    SetEnv DB_USER labapp
    SetEnv DB_PASS ${APP_PASS}
    SetEnv INSTANCE_ID ${INSTANCE_ID}
    <Directory /var/www/html>
        AllowOverride None
        Require all granted
    </Directory>
    ErrorLog \${APACHE_LOG_DIR}/labku_error.log
    CustomLog \${APACHE_LOG_DIR}/labku_access.log combined
</VirtualHost>
EOF

systemctl restart apache2
systemctl enable apache2

echo "OK. Web-${INSTANCE_ID} siap, DB di ${DB_IP}."
curl -fsS http://localhost/health.php && echo
