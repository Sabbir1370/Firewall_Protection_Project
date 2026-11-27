#!/usr/bin/env python3
"""Simple TCP and UDP echo services for a private firewall lab."""
import os
import socket
import threading

TCP_PORT = int(os.environ.get("TCP_DEMO_PORT", "8080"))
UDP_PORT = int(os.environ.get("UDP_DEMO_PORT", "9999"))

def tcp_server():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", TCP_PORT))
        s.listen(10)
        print(f"TCP demo listening on {TCP_PORT}", flush=True)
        while True:
            conn, addr = s.accept()
            with conn:
                conn.sendall(b"Firewall project TCP demo is reachable.\\n")
                data = conn.recv(1024)
                if data:
                    conn.sendall(b"Echo: " + data)

def udp_server():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("0.0.0.0", UDP_PORT))
        print(f"UDP demo listening on {UDP_PORT}", flush=True)
        while True:
            data, addr = s.recvfrom(1024)
            s.sendto(b"Echo: " + data, addr)

if __name__ == "__main__":
    threading.Thread(target=udp_server, daemon=True).start()
    tcp_server()
