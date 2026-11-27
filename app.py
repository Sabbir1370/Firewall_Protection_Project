import ipaddress
import json
import os
import subprocess
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template, request

APP_DIR = Path(__file__).resolve().parent
CONFIG = {}
for line in (APP_DIR / "config.env").read_text().splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        CONFIG[k.strip()] = v.strip()

HELPER = "/usr/local/sbin/fwproject-firewall"
LOGS = deque(maxlen=100)
app = Flask(__name__)

def helper(args):
    try:
        result = subprocess.run(
            ["sudo", "-n", HELPER] + args,
            text=True, capture_output=True, timeout=8
        )
        payload = json.loads(result.stdout or "{}")
        if result.returncode != 0:
            return {"ok": False, "error": payload.get("error") or result.stderr.strip() or "Firewall helper failed"}
        return payload
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

def record(message, source="dashboard"):
    LOGS.appendleft({
        "time": datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S"),
        "source": source,
        "message": message
    })

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/api/status")
def api_status():
    result = helper(["status"])
    return jsonify(result), (200 if result.get("active") else 503)

@app.get("/api/logs")
def api_logs():
    return jsonify(list(LOGS))

@app.post("/api/rules")
def api_rules():
    data = request.get_json(silent=True) or {}
    action = str(data.get("action", "")).lower()
    source = str(data.get("source", "")).strip()
    protocol = str(data.get("protocol", "")).lower()
    port = str(data.get("port", "")).strip()

    if action not in ("allow", "block"):
        return jsonify({"ok": False, "error": "Action must be allow or block."}), 400
    if protocol not in ("tcp", "udp"):
        return jsonify({"ok": False, "error": "Protocol must be TCP or UDP."}), 400
    try:
        ipaddress.ip_address(source)
        p = int(port)
        if not 1 <= p <= 65535:
            raise ValueError()
    except ValueError:
        return jsonify({"ok": False, "error": "Enter one valid source IP and a port from 1 to 65535."}), 400

    # Remove the opposite rule first, so a source/protocol/port is not both allowed and blocked.
    opposite = "delete-block" if action == "allow" else "delete-allow"
    helper([opposite, "--source", source, "--protocol", protocol, "--port", str(p)])
    result = helper([action, "--source", source, "--protocol", protocol, "--port", str(p)])
    if result.get("ok"):
        record(f"{action.upper()} {source} {protocol.upper()}/{p}")
        return jsonify(result)
    return jsonify(result), 500

@app.post("/api/rules/delete")
def api_delete_rule():
    data = request.get_json(silent=True) or {}
    action = str(data.get("action", "")).lower()
    source = str(data.get("source", "")).strip()
    protocol = str(data.get("protocol", "")).lower()
    port = str(data.get("port", "")).strip()
    if action not in ("allow", "block") or protocol not in ("tcp", "udp"):
        return jsonify({"ok": False, "error": "Invalid rule fields."}), 400
    try:
        ipaddress.ip_address(source)
        p = int(port)
        if not 1 <= p <= 65535:
            raise ValueError()
    except ValueError:
        return jsonify({"ok": False, "error": "Invalid IP or port."}), 400
    result = helper([f"delete-{action}", "--source", source, "--protocol", protocol, "--port", str(p)])
    if result.get("ok"):
        record(f"DELETE {action.upper()} {source} {protocol.upper()}/{p}")
        return jsonify(result)
    return jsonify(result), 500

if __name__ == "__main__":
    app.run(host=CONFIG.get("DASHBOARD_BIND", "127.0.0.1"),
            port=int(CONFIG.get("DASHBOARD_PORT", "5000")),
            debug=False)
