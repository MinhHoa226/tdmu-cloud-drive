#!/usr/bin/env python3
import ipaddress
import json
import os
import re
import subprocess
import sys

ALLOWED_ACTIONS = {"health", "f2b-status", "f2b-unban", "ops-logs", "garage-status", "infra-status"}
ALLOWED_JAILS = {"sshd"}
CMD_TIMEOUT = 10
MAX_OUTPUT = 65536


def emit(ok: bool, action: str, data=None, error: str = None, code: int = 0):
    payload = {"ok": ok, "action": action, "data": data, "error": error}
    print(json.dumps(payload, ensure_ascii=False))
    sys.exit(code)


def run_cmd(cmd: list):
    try:
        res = subprocess.run(
            cmd,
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
    emit(
        True,
        "health",
        data={
            "server": "cloud-ops",
            "fail2ban": out_f2b.strip() if rc_f2b == 0 else "inactive",
            "ufw": "active" if ufw_active else "inactive",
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


def is_ops_polling_noise(line):
    pattern = (
        r"(?:^|\s)sudo(?:\[\d+\])?:\s+secui\s*:\s*"
        r"PWD=/opt/cloud/security-center\s*;\s*"
        r"USER=root\s*;\s*"
        r"COMMAND=/usr/local/sbin/secui-ops-wrapper\.py\s+"
        r"(?:health|infra-status|garage-status|"
        r"f2b-status\s+sshd|ops-logs\s+\d+)\s*$"
    )

    return re.search(pattern, line) is not None


def read_ops_log_tail(path, limit=1000):
    result = subprocess.run(
        ["/usr/bin/tail", "-n", str(limit), "--", path],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=3,
        shell=False
    )

    if result.returncode != 0:
        raise OSError("Unable to read log source")

    return result.stdout.splitlines()


def classify_ops_log(source, line):
    low = line.lower()

    if source == "auth.log" and is_ops_polling_noise(line):
        return "polling"

    if source == "fail2ban.log":

        if re.search(r"\]\s+unban\s+", low):
            return "unban"

        if re.search(r"\]\s+ban\s+", low):
            return "ban"

        if re.search(r":\s+(error|critical)\s+", low):
            return "error"

        if re.search(r":\s+warning\s+", low):
            return "warning"

        if re.search(r"\]\s+found\s+", low):
            return "found"

        return "other"

    if re.search(r"\bsshd(?:\[\d+\])?:", low):

        if re.search(
            r"\baccepted (password|publickey)\b", low
        ):
            return "ssh_success"

        if any(x in low for x in (
            "failed password",
            "invalid user",
            "authentication failure"
        )):
            return "ssh_failure"

    if "authentication failure" in low:
        return "auth_failure"

    if "error" in low or "critical" in low:
        return "error"

    if (
        re.search(r"\bsudo(?:\[\d+\])?:", low)
        and "command=" in low
    ):
        return "sudo"

    if "session opened" in low or "session closed" in low:
        return "session"

    return "other"



def select_ops_events(events, limit):
    important = {
        "ssh_success",
        "ssh_failure",
        "auth_failure",
        "ban",
        "unban",
        "found",
        "warning",
        "error"
    }

    high = []
    normal = []

    for index, event in enumerate(events):
        if event["category"] in important:
            high.append(index)
        else:
            normal.append(index)

    chosen = high[-limit:]

    remaining = limit - len(chosen)

    if remaining > 0:
        chosen.extend(normal[-remaining:])

    return [
        events[index]
        for index in sorted(chosen)
    ]


def handle_ops_logs(args: list):
    n = 50

    if args:
        if len(args) != 1 or not args[0].isdigit():
            emit(False, "ops-logs",
                 error="Invalid log limit", code=2)

        n = int(args[0])

        if not 1 <= n <= 200:
            emit(False, "ops-logs",
                 error="Log limit must be 1-200", code=2)

    events = []
    sources = {}
    errors = []

    for path in (
        "/var/log/auth.log",
        "/var/log/fail2ban.log"
    ):
        source = os.path.basename(path)

        try:
            lines = read_ops_log_tail(path)
        except (OSError, subprocess.TimeoutExpired):
            errors.append(source)
            sources[source] = {
                "available": False,
                "sampled": 0,
                "returned": 0
            }
            continue

        regular = []
        polling = []

        for line in lines:
            line = line.rstrip()

            if not line:
                continue

            category = classify_ops_log(source, line)

            event = {
                "source": source,
                "category": category,
                "message": line[:350]
            }

            if category == "polling":
                polling.append(event)
            else:
                regular.append(event)

        # Preserve a minimum independent window for each source.
        # Limit the total payload for the executor.
        selected = select_ops_events(regular, min(n, 50))
        selected_polling = polling[-10:]

        events.extend(selected)
        events.extend(selected_polling)

        sources[source] = {
            "available": True,
            "sampled": len(lines),
            "returned": len(selected),
            "polling_sampled": len(polling),
            "polling_returned": len(selected_polling)
        }

    if len(errors) == 2:
        emit(False, "ops-logs",
             error="All log sources unavailable", code=1)

    visible = [
        e for e in events
        if e["category"] != "polling"
    ]

    # Keep the legacy lines field until the new frontend is deployed.
    payload = {
        "lines": [
            "[" + e["source"] + "] " + e["message"]
            for e in visible
        ],
        "events": events,
        "sources": sources,
        "partial": bool(errors),
        "unavailable_sources": errors,
        "count": len(visible),
        "polling_count": len(events) - len(visible)
    }

    # Prevent oversized responses from breaking the executor.
    if len(json.dumps(payload, ensure_ascii=False).encode("utf-8")) > 100000:
        emit(False, "ops-logs",
             error="Log response exceeds safe limit", code=1)

    emit(True, "ops-logs", data=payload)



def handle_garage_status(args):
    if args:
        emit(False, "garage-status",
             error="Arguments not allowed", code=2)

    try:
        res = subprocess.run(
            ["/usr/bin/python3", "-I",
             "/opt/cloud/secui-monitor/garage_monitor.py"],
            capture_output=True,
            text=True,
            timeout=12,
            shell=False
        )

        if res.returncode != 0:
            emit(False, "garage-status",
                 error="Garage monitor failed", code=1)

        data = json.loads(res.stdout)
        if not isinstance(data, dict):
            raise ValueError("Invalid monitor output")

        emit(True, "garage-status", data=data)

    except subprocess.TimeoutExpired:
        emit(False, "garage-status",
             error="Garage monitor timed out", code=1)

    except Exception:
        emit(False, "garage-status",
             error="Unable to collect Garage status", code=1)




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
                "ops"
            ],
            capture_output=True,
            text=True,
            timeout=12,
            shell=False
        )

        if result.returncode != 0:
            raise RuntimeError("Monitoring failed")

        data = json.loads(result.stdout)

        if data.get("server") != "cloud-ops":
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
    if len(sys.argv) < 2:
        emit(False, "unknown", error="Missing action", code=2)

    action = sys.argv[1]
    if action not in ALLOWED_ACTIONS:
        emit(False, action, error="Action not allowed", code=2)

    args = sys.argv[2:]
    if action == "health":
        handle_health()
    elif action == "f2b-status":
        handle_f2b_status(args)
    elif action == "f2b-unban":
        handle_f2b_unban(args)
    elif action == "ops-logs":
        handle_ops_logs(args)
    elif action == "infra-status":
        handle_infra_status(args)
    elif action == "garage-status":
        handle_garage_status(args)


if __name__ == "__main__":
    main()
