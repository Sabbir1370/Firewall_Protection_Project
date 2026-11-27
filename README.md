# Ubuntu Firewall Protection Project

A defensive host-firewall lab using **nftables** and a small **Flask** management dashboard.

## Components

- `fwproject-firewall`: privileged helper that validates and applies rules with nftables.
- `app.py`: Flask dashboard bound to the lab interface (default port 5000).
- `demo_server.py`: harmless TCP/UDP echo services for connectivity tests.
- `install.sh` / `uninstall.sh`: install and remove the project.
- `tester/`: scripts for an authorized second machine.

## Lab topology

Example only; replace addresses to match your network.

| Machine | Example address |
|---|---|
| Ubuntu firewall VM | `192.168.1.105` |
| Tester | `192.168.1.101` |
| Management subnet | `192.168.1.0/24` |

Use a VirtualBox **Bridged Adapter** if a second physical machine must reach the VM. Do not expose the dashboard to the public Internet.

## 1. Prepare Ubuntu

Use a supported Ubuntu release. From the project directory:

```bash
sudo apt update
sudo apt install -y nftables python3 python3-venv python3-pip curl
```

Check your address and interface:

```bash
ip -br address
ip route
```

Edit `config.env` before installation if your network differs:

```bash
nano config.env
```

Important values:
- `MGMT_CIDR`: trusted management subnet.
- `DASHBOARD_BIND`: dashboard bind address. Keep it on the lab interface or localhost.
- `DASHBOARD_PORT`: dashboard port.

## 2. Install

```bash
chmod +x install.sh uninstall.sh
sudo ./install.sh
```

The installer creates a dedicated service account, a Python virtual environment, a narrowly scoped sudoers rule, and systemd units.

Check services:

```bash
sudo systemctl status fwproject-firewall.service --no-pager
sudo systemctl status fwproject-dashboard.service --no-pager
sudo systemctl status fwproject-demo.service --no-pager
sudo nft list table inet fwproject
```

Open the dashboard from a machine on the management subnet:

`http://192.168.1.105:5000`

## 3. Test from the second machine

Install Nmap and curl on the tester:

```bash
sudo apt update
sudo apt install -y nmap curl
```

Find the tester's source IP for the target:

```bash
ip route get 192.168.1.105
```

Look for `src X.X.X.X`; use that exact address in the dashboard.

Baseline TCP check:

```bash
nmap -n -Pn -sT --reason -p 22,5000,8080 192.168.1.105
```

In the dashboard create an **ALLOW** rule:
- Source IP: tester IP (one address, no CIDR needed)
- Protocol: TCP
- Destination port: `8080`

Then test:

```bash
curl --connect-timeout 3 http://192.168.1.105:8080/
```

Create a **BLOCK** rule for the same tester IP/protocol/port (the dashboard removes the opposite rule automatically), then repeat the curl test. A blocked connection should time out or fail.

UDP echo test:

```bash
python3 tester/udp_client.py 192.168.1.105 9999
```

Create an ALLOW UDP rule for the tester IP and port `9999`, then repeat. Create a BLOCK rule to demonstrate filtering.

## 4. View logs and rules

On Ubuntu:

```bash
sudo journalctl -k -g FWPROJECT --since "15 minutes ago" --no-pager
sudo nft list table inet fwproject
sudo systemctl status fwproject-dashboard.service --no-pager
```

Dashboard activity log is available from the page. Kernel firewall log messages are also written to the kernel journal.

## 5. Screenshot checklist

1. `ip -br address` showing the VM interface and address.
2. `sudo nft list table inet fwproject` showing the input chain and default-drop policy.
3. Dashboard showing firewall status.
4. Nmap baseline scan.
5. TCP 8080 after ALLOW (open / curl response).
6. TCP 8080 after BLOCK (filtered / curl failure).
7. UDP echo response after ALLOW.
8. Dashboard activity log and kernel log.

## 6. Troubleshooting

### Dashboard does not open
```bash
sudo systemctl status fwproject-dashboard --no-pager
sudo journalctl -u fwproject-dashboard -n 80 --no-pager
```

### Firewall service failed
```bash
sudo systemctl status fwproject-firewall --no-pager
sudo journalctl -u fwproject-firewall -n 80 --no-pager
sudo nft list ruleset
```

### Dashboard says firewall inactive
```bash
sudo /usr/local/sbin/fwproject-firewall status
sudo nft list table inet fwproject
sudo -l -U fwproject
```

### Tester cannot reach the VM
- Confirm both machines can reach each other on the same LAN.
- Confirm the VM adapter is Bridged if required.
- Confirm the VM IP has not changed.
- Confirm `MGMT_CIDR` includes the tester and the dashboard port is allowed.

## Safety notes

This project is intended only for systems and networks you own or are explicitly authorized to test. Keep the dashboard private to your lab. Do not use high-volume traffic tests; ordinary connection checks are sufficient to demonstrate allow/block behavior.

## Uninstall

```bash
sudo ./uninstall.sh
```

The uninstall script removes this project's services, helper, sudoers entry, and nftables table. It does not uninstall system packages.
