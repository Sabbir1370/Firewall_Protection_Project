#!/usr/bin/env bash
set -euo pipefail
TARGET="${1:-192.168.1.105}"
echo "Authorized lab connectivity checks against ${TARGET}"
echo "1) TCP scan:"
nmap -n -Pn -sT --reason -p 22,5000,8080 "${TARGET}"
echo
echo "2) TCP demo request (success expected only when TCP/8080 is allowed):"
curl --connect-timeout 3 "http://${TARGET}:8080/" || true
echo
echo "3) UDP echo (success expected only when UDP/9999 is allowed):"
python3 "$(dirname "$0")/udp_client.py" "${TARGET}" 9999 || true
