#!/usr/bin/env bash
set -euo pipefail
if [[ $EUID -ne 0 ]]; then echo "Run with sudo: sudo ./install.sh"; exit 1; fi
ROOT="$(cd "$(dirname "$0")" && pwd)"
source "$ROOT/config.env"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y nftables python3 python3-venv

id fwproject >/dev/null 2>&1 || useradd --system --home /opt/fwproject --shell /usr/sbin/nologin fwproject
install -d -o root -g root -m 0755 /opt/fwproject /opt/fwproject/templates
install -m 0644 "$ROOT/app.py" /opt/fwproject/app.py
install -m 0644 "$ROOT/demo_server.py" /opt/fwproject/demo_server.py
install -m 0644 "$ROOT/config.env" /opt/fwproject/config.env
install -m 0644 "$ROOT/templates/index.html" /opt/fwproject/templates/index.html
install -m 0755 "$ROOT/fwproject-firewall" /usr/local/sbin/fwproject-firewall

python3 -m venv /opt/fwproject/venv
/opt/fwproject/venv/bin/pip install --upgrade pip
/opt/fwproject/venv/bin/pip install Flask

cat >/etc/sudoers.d/fwproject <<'SUDO'
fwproject ALL=(root) NOPASSWD: /usr/local/sbin/fwproject-firewall status
fwproject ALL=(root) NOPASSWD: /usr/local/sbin/fwproject-firewall allow *
fwproject ALL=(root) NOPASSWD: /usr/local/sbin/fwproject-firewall block *
fwproject ALL=(root) NOPASSWD: /usr/local/sbin/fwproject-firewall delete-allow *
fwproject ALL=(root) NOPASSWD: /usr/local/sbin/fwproject-firewall delete-block *
SUDO
chmod 0440 /etc/sudoers.d/fwproject
visudo -cf /etc/sudoers.d/fwproject

cat >/etc/systemd/system/fwproject-firewall.service <<EOF
[Unit]
Description=Firewall Protection Project nftables rules
After=network-pre.target
Wants=network-pre.target
Before=network.target

[Service]
Type=oneshot
EnvironmentFile=/opt/fwproject/config.env
ExecStart=/usr/local/sbin/fwproject-firewall apply --mgmt-cidr \${MGMT_CIDR} --dashboard-port \${DASHBOARD_PORT} --tcp-port \${TCP_DEMO_PORT} --udp-port \${UDP_DEMO_PORT}
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

cat >/etc/systemd/system/fwproject-dashboard.service <<EOF
[Unit]
Description=Firewall Protection Project Dashboard
After=network-online.target fwproject-firewall.service
Wants=network-online.target

[Service]
Type=simple
User=fwproject
Group=fwproject
WorkingDirectory=/opt/fwproject
EnvironmentFile=/opt/fwproject/config.env
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=/opt/fwproject/venv/bin/python /opt/fwproject/app.py
Restart=on-failure
RestartSec=3
NoNewPrivileges=false
PrivateTmp=true
ProtectSystem=full
ProtectHome=true

[Install]
WantedBy=multi-user.target
EOF

cat >/etc/systemd/system/fwproject-demo.service <<EOF
[Unit]
Description=Firewall Protection Project TCP and UDP demo services
After=network.target fwproject-firewall.service

[Service]
Type=simple
User=nobody
Group=nogroup
EnvironmentFile=/opt/fwproject/config.env
ExecStart=/usr/bin/python3 /opt/fwproject/demo_server.py
Restart=on-failure
RestartSec=3
NoNewPrivileges=true
ProtectSystem=full
ProtectHome=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now nftables
systemctl enable --now fwproject-firewall.service
systemctl enable --now fwproject-dashboard.service
systemctl enable --now fwproject-demo.service

echo
echo "Installed. Dashboard URL: http://<UBUNTU_VM_IP>:${DASHBOARD_PORT}"
echo "Verify with: sudo nft list table inet fwproject"
