#!/usr/bin/env bash
set -euo pipefail
if [[ $EUID -ne 0 ]]; then echo "Run with sudo: sudo ./uninstall.sh"; exit 1; fi
systemctl disable --now fwproject-dashboard.service fwproject-demo.service fwproject-firewall.service 2>/dev/null || true
rm -f /etc/systemd/system/fwproject-dashboard.service /etc/systemd/system/fwproject-demo.service /etc/systemd/system/fwproject-firewall.service
rm -f /etc/sudoers.d/fwproject /usr/local/sbin/fwproject-firewall
systemctl daemon-reload
nft delete table inet fwproject 2>/dev/null || true
rm -rf /opt/fwproject
echo "Project removed. System nftables package and other firewall rules were left intact."
