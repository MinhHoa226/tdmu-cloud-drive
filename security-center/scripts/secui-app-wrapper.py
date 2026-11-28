#!/usr/bin/env python3
import ipaddress
import json
import os
import re
import shlex
import subprocess
import sys

ALLOWED_ACTIONS = {
    "infra-status",
    "health",
    "f2b-status",
    "f2b-unban",
    "nc-bf-attempts",
    "nc-bf-reset",
    "nc-logs",
}
ALLOWED_JAILS = {"sshd"}
NEXTCLOUD_DIR = "/opt/cloud/nextcloud"
CMD_TIMEOUT = 15
MAX_OUTPUT = 131072


def emit(ok: bool, action: str, data=None, error: str = None, code: int = 0):
    payload = {"ok": ok, "action": action, "data": data, "error": error}
    print(json.dumps(payload, ensure_ascii=False))
    sys.exit(code)


def run_cmd(cmd: list, cwd: str = None):
    try:
        res = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=CMD_TIMEOUT,
            shell=False,
        )
        stdout = (res.stdout or "")[:MAX_OUTPUT]
        stderr = (res.stderr or "")[:MAX_OUTPUT]
        return res.returncode, stdout, stderr
    except subprocess.TimeoutExpired:
        return 124, "", "Command timed out"
    except Exception as exc:
        return 1, "", str(exc)


def validate_ip(raw_ip: str) -> str:
    try:
        return str(ipaddress.ip_address(raw_ip.strip()))
    except ValueError:
        emit(False, "validate", error="Invalid IP address format", code=2)


def validate_int(raw_val: str, min_v: int, max_v: int, name: str) -> int:
    try:
        val = int(raw_val)
    except ValueError:
        emit(False, "validate", error=f"Invalid {name}", code=2)
    if val < min_v or val > max_v:
        emit(False, "validate", error=f"{name} must be between {min_v} and {max_v}", code=2)
    return val


def parse_f2b_status(output: str) -> dict:
    data = {
        "currently_failed": 0,
        "total_failed": 0,
        "currently_banned": 0,
        "total_banned": 0,
        "banned_ips": [],
    }
    for line in output.splitlines():
        line = line.strip()
        if "Currently failed:" in line:
            m = re.search(r"Currently failed:\s*(\d+)", line)
            if m:
                data["currently_failed"] = int(m.group(1))
        elif "Total failed:" in line:
            m = re.search(r"Total failed:\s*(\d+)", line)
            if m:
                data["total_failed"] = int(m.group(1))
        elif "Currently banned:" in line:
            m = re.search(r"Currently banned:\s*(\d+)", line)
            if m:
                data["currently_banned"] = int(m.group(1))
        elif "Total banned:" in line:
            m = re.search(r"Total banned:\s*(\d+)", line)
            if m:
                data["total_banned"] = int(m.group(1))
        elif "Banned IP list:" in line:
            parts = line.split("Banned IP list:", 1)[1].strip()
            data["banned_ips"] = parts.split() if parts else []
    return data


def handle_health():
    rc_f2b, out_f2b, _ = run_cmd(["/usr/bin/systemctl", "is-active", "fail2ban"])
    rc_ufw, out_ufw, _ = run_cmd(["/usr/sbin/ufw", "status"])
    ufw_active = "Status: active" in out_ufw if rc_ufw == 0 else False

    rc_nc, out_nc, _ = run_cmd(
        ["/usr/bin/docker", "compose", "exec", "-T", "-u", "www-data", "app", "php", "occ", "status", "--output=json"],
        cwd=NEXTCLOUD_DIR,
    )
    nc_status = "offline"
    nc_version = None
    if rc_nc == 0:
        try:
            parsed = json.loads(out_nc)
            if parsed.get("installed") and not parsed.get("maintenance"):
                nc_status = "online"
            elif parsed.get("maintenance"):
                nc_status = "maintenance"
            nc_version = parsed.get("versionstring")
        except json.JSONDecodeError:
            nc_status = "unknown"

    emit(
        True,
        "health",
        data={
            "server": "cloud-app",
            "fail2ban": out_f2b.strip() if rc_f2b == 0 else "inactive",
            "ufw": "active" if ufw_active else "inactive",
            "nextcloud": nc_status,
            "nextcloud_version": nc_version,
        },
    )


def handle_f2b_status(args: list):
    if len(args) != 1 or args[0] not in ALLOWED_JAILS:
        emit(False, "f2b-status", error="Jail not allowed", code=2)
    jail = args[0]
    rc, out, err = run_cmd(["/usr/bin/fail2ban-client", "status", jail])
    if rc != 0:
        emit(False, "f2b-status", error=err.strip() or "Failed to query Fail2ban", code=1)
    parsed = parse_f2b_status(out)
    parsed["jail"] = jail
    emit(True, "f2b-status", data=parsed)


def handle_f2b_unban(args: list):
    if len(args) != 2 or args[0] not in ALLOWED_JAILS:
        emit(False, "f2b-unban", error="Invalid arguments or jail not allowed", code=2)
    jail = args[0]
    ip = validate_ip(args[1])
    rc, out, err = run_cmd(["/usr/bin/fail2ban-client", "set", jail, "unbanip", ip])
    if rc != 0:
        emit(False, "f2b-unban", error=err.strip() or "Unban failed", code=1)
    emit(True, "f2b-unban", data={"jail": jail, "ip": ip, "result": out.strip()})


def handle_nc_bf_attempts(args: list):
    if len(args) not in (1, 2):
        emit(False, "nc-bf-attempts", error="Usage: nc-bf-attempts <ip> [interval]", code=2)
    ip = validate_ip(args[0])
    interval = validate_int(args[1], 1, 48, "interval") if len(args) == 2 else 12
    cmd = [
        "/usr/bin/docker", "compose", "exec", "-T", "-u", "www-data", "app",
        "php", "occ", "security:bruteforce:attempts", "--output=json",
        f"--interval={interval}", ip,
    ]
    rc, out, err = run_cmd(cmd, cwd=NEXTCLOUD_DIR)
    if rc != 0:
        emit(False, "nc-bf-attempts", error=err.strip() or "OCC query failed", code=1)
    try:
        parsed = json.loads(out)
    except json.JSONDecodeError:
        parsed = {"raw": out.strip()}
    emit(True, "nc-bf-attempts", data={"ip": ip, "interval": interval, "result": parsed})


def handle_nc_bf_reset(args: list):
    if len(args) != 1:
        emit(False, "nc-bf-reset", error="Usage: nc-bf-reset <ip>", code=2)
    ip = validate_ip(args[0])
    cmd = [
        "/usr/bin/docker", "compose", "exec", "-T", "-u", "www-data", "app",
        "php", "occ", "security:bruteforce:reset", ip,
    ]
    rc, out, err = run_cmd(cmd, cwd=NEXTCLOUD_DIR)
    if rc != 0:
        emit(False, "nc-bf-reset", error=err.strip() or "OCC reset failed", code=1)
    emit(True, "nc-bf-reset", data={"ip": ip, "result": out.strip()})


def handle_nc_logs(args: list):
    limit = validate_int(args[0], 1, 200, "limit") if len(args) == 1 else 50
    if len(args) > 1:
        emit(False, "nc-logs", error="Too many arguments", code=2)
    cmd = [
        "/usr/bin/docker", "compose", "exec", "-T", "-u", "www-data", "app",
        "tail", "-n", str(limit), "/var/www/html/data/nextcloud.log",
    ]
    rc, out, err = run_cmd(cmd, cwd=NEXTCLOUD_DIR)
    if rc != 0:
        emit(False, "nc-logs", error=err.strip() or "Failed to read Nextcloud logs", code=1)

    events = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
            msg = str(entry.get("message", ""))[:300]
            events.append({
                "time": entry.get("time", ""),
                "remoteAddr": entry.get("remoteAddr", ""),
                "level": entry.get("level", 0),
                "app": entry.get("app", ""),
                "message": msg,
            })
        except json.JSONDecodeError:
            continue
    emit(True, "nc-logs", data={"count": len(events), "events": events})




def handle_infra_status(args):
    if args:
        emit(
            False,
            "infra-status",
            error="Arguments not allowed",
            code=2
        )

    try:
        result = subprocess.run(
            [
                "/usr/bin/python3",
                "-I",
                "/opt/cloud/secui-monitor/infra_monitor.py",
                "app"
            ],
            capture_output=True,
            text=True,
            timeout=12,
            shell=False
        )

        if result.returncode != 0:
            raise RuntimeError("Monitoring failed")

        data = json.loads(result.stdout)

        if data.get("server") != "cloud-app":
            raise RuntimeError("Invalid server profile")

    except Exception:
        emit(
            False,
            "infra-status",
            error="Infrastructure monitoring unavailable",
            code=1
        )

    emit(True, "infra-status", data=data)


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--from-ssh":
        orig = os.environ.get("SSH_ORIGINAL_COMMAND", "").strip()
        if not orig:
            emit(False, "ssh", error="Missing SSH_ORIGINAL_COMMAND", code=2)
        try:
            tokens = shlex.split(orig)
        except ValueError:
            emit(False, "ssh", error="Malformed command", code=2)
    else:
        tokens = shlex.split(sys.argv[1]) if len(sys.argv) == 2 and " " in sys.argv[1] else sys.argv[1:]

    if not tokens:
        emit(False, "unknown", error="Missing action", code=2)

    action = tokens[0]
    if action not in ALLOWED_ACTIONS:
        emit(False, action, error="Action not allowed", code=2)

    args = tokens[1:]
    if action == "health":
        handle_health()
    elif action == "f2b-status":
        handle_f2b_status(args)
    elif action == "f2b-unban":
        handle_f2b_unban(args)
    elif action == "nc-bf-attempts":
        handle_nc_bf_attempts(args)
    elif action == "nc-bf-reset":
        handle_nc_bf_reset(args)
    elif action == "infra-status":
        handle_infra_status(args)
    elif action == "nc-logs":
        handle_nc_logs(args)


if __name__ == "__main__":
    main()
