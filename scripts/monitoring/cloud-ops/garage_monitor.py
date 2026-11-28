import os
import re
import subprocess
from datetime import datetime, timezone

DOCKER = "/usr/bin/docker"
MOUNT = "/srv/garage"

BUCKETS = ("nextcloud", "public-docs")


def garage_cmd(*args):
    result = subprocess.run(
        [DOCKER, "exec", "garaged", "/garage", *args],
        capture_output=True,
        text=True,
        timeout=3,
        shell=False
    )

    if result.returncode != 0:
        raise RuntimeError("Garage command failed")

    return result.stdout


def extract(pattern, text):
    match = re.search(pattern, text, re.MULTILINE)
    return match.group(1).strip() if match else None


def get_disk():
    if not os.path.ismount(MOUNT):
        raise RuntimeError("Garage disk is not mounted")

    st = os.statvfs(MOUNT)

    total = st.f_blocks * st.f_frsize
    free = st.f_bavail * st.f_frsize
    used = (st.f_blocks - st.f_bfree) * st.f_frsize
    usable = used + free

    percent = round(used / usable * 100, 2) if usable else None

    return {
        "mount": MOUNT,
        "total_bytes": total,
        "used_bytes": used,
        "available_bytes": free,
        "usage_percent": percent,
        "warning": percent is not None and percent >= 80
    }


def get_bucket(name):
    if name not in BUCKETS:
        raise ValueError("Bucket not allowed")

    output = garage_cmd("bucket", "info", name)

    size = extract(r"^Size:\s*(.+)$", output)
    objects = extract(r"^Objects:\s*(\d+)\s*$", output)
    quota = extract(r"^\s*maximum size:\s*(.+)$", output)

    if size is None or objects is None:
        raise RuntimeError("Unexpected bucket information")

    return {
        "name": name,
        "size": size,
        "objects": int(objects),
        "quota": quota
    }



def get_metrics():
    import json
    import http.client
    from pathlib import Path

    conn = None

    try:
        config = Path(
            "/opt/cloud/garage/garage.toml"
        ).read_text()

        match = re.search(
            r'(?m)^\s*metrics_token\s*=\s*("[^"\n]*")',
            config
        )

        if not match:
            raise RuntimeError("Token unavailable")

        token = json.loads(match.group(1))

        conn = http.client.HTTPConnection(
            "127.0.0.1", 3903, timeout=2
        )

        conn.request(
            "GET", "/metrics",
            headers={"Authorization": "Bearer " + token}
        )

        response = conn.getresponse()

        if response.status != 200:
            raise RuntimeError("Metrics unavailable")

        raw = response.read(2 * 1024 * 1024 + 1)

        if len(raw) > 2 * 1024 * 1024:
            raise RuntimeError("Metrics output too large")

        text = raw.decode()

        counts = {
            "PutObject": 0,
            "GetObject": 0,
            "DeleteObject": 0
        }

        errors = 0
        total_requests = 0
        request_found = False
        error_found = False

        pattern = re.compile(
            r'^(api_s3_request_counter|api_s3_error_counter)'
            r'(?:\{([^}]*)\})?\s+(\S+)'
        )

        for line in text.splitlines():
            m = pattern.match(line)

            if not m:
                continue

            metric, labels, value = m.groups()
            value = int(float(value))

            if value < 0:
                raise ValueError("Invalid counter")

            if metric == "api_s3_request_counter":
                request_found = True
                total_requests += value

                endpoint = re.search(
                    r'api_endpoint="([^"]+)"',
                    labels or ""
                )

                if endpoint and endpoint.group(1) in counts:
                    counts[endpoint.group(1)] += value

            elif metric == "api_s3_error_counter":
                error_found = True
                errors += value

        return {
            "available": True,
            "put_object": counts["PutObject"]
                if request_found else None,
            "get_object": counts["GetObject"]
                if request_found else None,
            "delete_object": counts["DeleteObject"]
                if request_found else None,
            "total_requests": total_requests
                if request_found else None,
            "api_errors": errors if error_found else None
        }

    except Exception:
        return {
            "available": False,
            "error": "Garage metrics unavailable"
        }

    finally:
        if conn is not None:
            conn.close()


def parse_binary_size(value):
    if not value:
        return None

    matches = re.findall(
        r"(\d+(?:\.\d+)?)\s*(TiB|GiB|MiB|KiB|B)\b",
        value
    )

    if not matches:
        return None

    amount, unit = matches[-1]

    factors = {
        "B": 1,
        "KiB": 1024,
        "MiB": 1024 ** 2,
        "GiB": 1024 ** 3,
        "TiB": 1024 ** 4
    }

    return float(amount) * factors[unit]


def get_bucket_usage(bucket):
    used = parse_binary_size(bucket.get("size"))
    quota = parse_binary_size(bucket.get("quota"))

    if used is None or quota is None or quota <= 0:
        bucket["usage_percent"] = None
        bucket["warning_level"] = "unknown"
        return bucket

    percent = used / quota * 100

    bucket["usage_percent"] = round(percent, 4)

    if percent >= 95:
        bucket["warning_level"] = "critical"
    elif percent >= 80:
        bucket["warning_level"] = "warning"
    else:
        bucket["warning_level"] = "normal"

    return bucket


def collect():
    status = garage_cmd("status")
    layout = garage_cmd("layout", "show")

    section = status.split("==== HEALTHY NODES ====", 1)

    healthy_nodes = None
    if len(section) == 2:
        healthy_section = section[1].split("====", 1)[0]

        healthy_nodes = len([
            line for line in healthy_section.splitlines()
            if re.match(r"^[0-9a-f]{16}\s+", line.strip())
        ])

    version = extract(r"\bv(\d+\.\d+\.\d+)\b", status)

    layout_version = extract(
        r"Current cluster layout version:\s*(\d+)",
        layout
    )

    capacity = extract(
        r"^[0-9a-f]{16}\s+\[.*?\]\s+\S+\s+(\d+(?:\.\d+)?\s+\w+)",
        layout
    )

    return {
        "expected_nodes": 1,
        "healthy_nodes": healthy_nodes,
        "version": version,
        "layout_version": layout_version,
        "layout_capacity": capacity,
        "disk": get_disk(),
        "buckets": [
            get_bucket_usage(get_bucket(name))
            for name in BUCKETS
        ],
        "metrics": get_metrics(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }


if __name__ == "__main__":
    import json
    print(json.dumps(collect(), ensure_ascii=False))
