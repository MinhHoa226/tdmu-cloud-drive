import os
import sys
import json
import time
import subprocess

from datetime import datetime, timezone
from pathlib import Path


PROFILES = {
    "app": {
        "server": "cloud-app",
        "containers": (
            "nextcloud-app-1",
            "nextcloud-cron-1",
            "nextcloud-db-1",
            "nextcloud-redis-1",
        ),
        "services": (
            "docker",
            "tailscaled",
            "fail2ban",
            "cloudflared",
        ),
    },
    "ops": {
        "server": "cloud-ops",
        "containers": (
            "garaged",
        ),
        "services": (
            "docker",
            "tailscaled",
            "nginx",
            "secui",
            "garage-s3",
            "fail2ban",
            "cloudflared",
        ),
    },
}


def warning_level(percent, warning=80, critical=95):
    if percent is None:
        return "unknown"
    if percent >= critical:
        return "critical"
    if percent >= warning:
        return "warning"
    return "normal"


def read_cpu():
    line = Path("/proc/stat").read_text().splitlines()[0]
    values = [int(x) for x in line.split()[1:9]]

    total = sum(values)
    idle = values[3] + values[4]

    return total, idle


def get_cpu():
    total1, idle1 = read_cpu()

    time.sleep(0.4)

    total2, idle2 = read_cpu()

    total_delta = total2 - total1
    idle_delta = idle2 - idle1

    percent = None

    if total_delta > 0:
        percent = round(
            (1 - idle_delta / total_delta) * 100,
            2
        )
        percent = max(0, min(100, percent))

    load1, load5, load15 = os.getloadavg()

    return {
        "logical_cores": os.cpu_count(),
        "usage_percent": percent,
        "load_1m": round(load1, 2),
        "load_5m": round(load5, 2),
        "load_15m": round(load15, 2),
        "warning_level": warning_level(percent)
    }


def read_memory():
    values = {}

    for line in Path("/proc/meminfo").read_text().splitlines():
        parts = line.split()

        if len(parts) >= 2:
            key = parts[0].rstrip(":")
            values[key] = int(parts[1]) * 1024

    return values


def get_memory():
    values = read_memory()

    total = values["MemTotal"]
    available = values["MemAvailable"]
    used = total - available

    percent = round(used / total * 100, 2)

    return {
        "total_bytes": total,
        "used_bytes": used,
        "available_bytes": available,
        "usage_percent": percent,
        "warning_level": warning_level(percent)
    }


def get_swap():
    values = read_memory()

    total = values.get("SwapTotal", 0)
    free = values.get("SwapFree", 0)
    used = total - free

    percent = round(used / total * 100, 2) if total else None

    return {
        "enabled": total > 0,
        "total_bytes": total,
        "used_bytes": used,
        "available_bytes": free,
        "usage_percent": percent,
        "warning_level": (
            warning_level(percent, 50, 80)
            if total else "disabled"
        )
    }


def get_disk():
    st = os.statvfs("/")

    total = st.f_blocks * st.f_frsize
    used = (st.f_blocks - st.f_bfree) * st.f_frsize
    available = st.f_bavail * st.f_frsize

    usable = used + available

    percent = round(used / usable * 100, 2) if usable else None

    return {
        "mount": "/",
        "total_bytes": total,
        "used_bytes": used,
        "available_bytes": available,
        "usage_percent": percent,
        "warning_level": warning_level(percent)
    }


def get_uptime():
    seconds = float(
        Path("/proc/uptime").read_text().split()[0]
    )

    return int(seconds)


def run_readonly(cmd, timeout=3):
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        shell=False
    )


def get_containers(expected):
    try:
        res = run_readonly([
            "/usr/bin/docker",
            "ps",
            "-a",
            "--format",
            "{{.Names}}"
        ])

        if res.returncode != 0:
            raise RuntimeError("Docker unavailable")

        existing = set(res.stdout.splitlines())

        names = [
            name for name in expected
            if name in existing
        ]

        states = {}

        if names:
            res = run_readonly([
                "/usr/bin/docker",
                "inspect",
                "--format",
                "{{json .Name}}\t{{json .State}}",
                *names
            ])

            if res.returncode != 0:
                raise RuntimeError("Docker inspect failed")

            for line in res.stdout.splitlines():
                name, state = line.split("\t", 1)
                name = json.loads(name).lstrip("/")
                states[name] = json.loads(state)

        containers = []

        for name in expected:
            state = states.get(name)

            if state is None:
                containers.append({
                    "name": name,
                    "status": "missing",
                    "health": "unknown",
                    "warning_level": "critical"
                })
                continue

            status = state.get("Status", "unknown")
            health_data = state.get("Health") or {}

            health = health_data.get(
                "Status", "not-configured"
            )

            if status == "running":
                if health == "unhealthy":
                    level = "critical"
                elif health == "starting":
                    level = "warning"
                elif health in ("healthy", "not-configured"):
                    level = "normal"
                else:
                    level = "unknown"

            elif status in ("restarting", "created"):
                level = "warning"
            else:
                level = "critical"

            containers.append({
                "name": name,
                "status": status,
                "health": health,
                "warning_level": level
            })

        return {
            "available": True,
            "expected": len(expected),
            "running": sum(
                c["status"] == "running"
                for c in containers
            ),
            "containers": containers
        }

    except Exception:
        return {
            "available": False,
            "expected": len(expected),
            "running": None,
            "containers": [],
            "error": "Docker monitoring unavailable"
        }


def get_services(expected):
    try:
        res = run_readonly([
            "/usr/bin/systemctl",
            "show",
            "--property=Id,ActiveState",
            *[name + ".service" for name in expected]
        ])

        found = {}

        for block in res.stdout.split("\n\n"):
            fields = {}

            for line in block.splitlines():
                if "=" in line:
                    key, value = line.split("=", 1)
                    fields[key] = value

            if "Id" in fields:
                name = fields["Id"].removesuffix(".service")
                found[name] = fields.get(
                    "ActiveState", "unknown"
                )

        services = []

        for name in expected:
            status = found.get(name, "unknown")

            if status == "active":
                level = "normal"
            elif status in ("activating", "reloading"):
                level = "warning"
            elif status in ("failed", "inactive", "deactivating"):
                level = "critical"
            else:
                level = "unknown"

            services.append({
                "name": name,
                "status": status,
                "warning_level": level
            })

        return {
            "available": bool(found),
            "services": services
        }

    except Exception:
        return {
            "available": False,
            "services": [],
            "error": "Service monitoring unavailable"
        }


def collect(profile):
    if profile not in PROFILES:
        raise ValueError("Profile not allowed")

    cfg = PROFILES[profile]

    return {
        "server": cfg["server"],
        "cpu": get_cpu(),
        "memory": get_memory(),
        "swap": get_swap(),
        "disk": get_disk(),
        "uptime_seconds": get_uptime(),
        "docker": get_containers(cfg["containers"]),
        "system_services": get_services(cfg["services"]),
        "updated_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in PROFILES:
        print(json.dumps({
            "error": "Invalid server profile"
        }))
        sys.exit(2)

    try:
        print(json.dumps(
            collect(sys.argv[1]),
            ensure_ascii=False
        ))
    except Exception:
        print(json.dumps({
            "error": "Infrastructure monitoring failed"
        }))
        sys.exit(1)
