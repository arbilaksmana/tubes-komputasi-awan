#!/usr/bin/env bash
# Jalankan di instance LOAD BALANCER (Ubuntu 24.04).
#   sudo bash setup-lb.sh <PRIVATE_IP_WEB_1> <PRIVATE_IP_WEB_2>
set -euo pipefail

WEB1_IP="${1:?Pemakaian: setup-lb.sh <PRIVATE_IP_WEB_1> <PRIVATE_IP_WEB_2>}"
WEB2_IP="${2:?Pemakaian: setup-lb.sh <PRIVATE_IP_WEB_1> <PRIVATE_IP_WEB_2>}"

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y nginx

cat > /etc/nginx/sites-available/labku-lb <<EOF
upstream labku_web {
    # round-robin (default): request bergantian ke Web-1 dan Web-2
    server ${WEB1_IP}:80 max_fails=2 fail_timeout=5s;
    server ${WEB2_IP}:80 max_fails=2 fail_timeout=5s;
}

server {
    listen 80 default_server;
    server_name _;

    location / {
        proxy_pass http://labku_web;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;

        # Failover otomatis ke instance sehat
        proxy_next_upstream error timeout http_502 http_503 http_504;
        proxy_connect_timeout 3s;
        proxy_read_timeout 15s;
    }
}
EOF

rm -f /etc/nginx/sites-enabled/default
ln -sf /etc/nginx/sites-available/labku-lb /etc/nginx/sites-enabled/labku-lb

# Satu worker: round-robin bergantian sejak request pertama (dengan
# worker_processes auto, tiap worker mulai dari upstream pertama).
sed -i 's/^worker_processes.*/worker_processes 1;/' /etc/nginx/nginx.conf
nginx -t
systemctl restart nginx
systemctl enable nginx

echo "OK. Load Balancer aktif di port 80 → ${WEB1_IP}, ${WEB2_IP}."
