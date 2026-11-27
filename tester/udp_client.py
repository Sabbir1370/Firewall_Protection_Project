#!/usr/bin/env python3
import socket
import sys

if len(sys.argv) != 3:
    print(f"Usage: {sys.argv[0]} TARGET_IP UDP_PORT")
    raise SystemExit(2)

target, port = sys.argv[1], int(sys.argv[2])
message = b"firewall-project-udp-test"
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.settimeout(3)
    s.sendto(message, (target, port))
    try:
        data, _ = s.recvfrom(2048)
        print(data.decode(errors="replace"))
    except socket.timeout:
        print("No UDP response within 3 seconds (possibly blocked or service unavailable).")
        raise SystemExit(1)
