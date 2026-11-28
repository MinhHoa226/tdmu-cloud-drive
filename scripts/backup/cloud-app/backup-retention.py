#!/usr/bin/python3

import fcntl
import gzip
import hashlib
import re
import shutil
import socket
import sys

from pathlib import Path

KEEP = 7
APPLY = "--apply" in sys.argv

host = socket.gethostname()

if host == "cloud-app":
    mode = "app"
    base = Path("/opt/cloud/backups/nextcloud-db")
    lock = "/run/lock/nextcloud-db-backup.lock"

elif host == "cloud-ops":
    mode = "ops"
    base = Path("/opt/cloud/backups/ops-apps-daily")
    lock = "/run/lock/ops-apps-backup.lock"

else:
    raise SystemExit("Unsupported hostname")


def regular_file(p):
    return p.is_file() and not p.is_symlink()


def digest(p):
    h = hashlib.sha256()

    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)

    return h.hexdigest()


def verify_manifest(manifest, directory, expected):
    if not regular_file(manifest):
        return False

    found = {}

    for line in manifest.read_text().splitlines():
        match = re.fullmatch(
            r"([0-9a-fA-F]{64}) [ *](.+)",
            line
        )

        if not match:
            return False

        checksum, name = match.groups()
        path = Path(name)

        if path.is_absolute():
            if path != directory / path.name:
                return False

        elif name != path.name:
            return False

        if path.name not in expected:
            return False

        if path.name in found:
            return False

        found[path.name] = checksum.lower()

    if set(found) != set(expected):
        return False

    for name, checksum in found.items():
        path = directory / name

        if not regular_file(path):
            return False

        if digest(path) != checksum:
            return False

    return True


def verify_app(path):
    manifest = Path(str(path) + ".sha256")

    if not verify_manifest(
        manifest, base, {path.name}
    ):
        return False

    with gzip.open(path, "rb") as f:
        while f.read(1048576):
            pass

    return True


def verify_ops(path):
    expected = {
        "secui.db",
        "kuma.db",
        "kuma-compose.yaml"
    }

    if path.is_symlink():
        return False

    if {p.name for p in path.iterdir()} != (
        expected | {"SHA256SUMS"}
    ):
        return False

    return verify_manifest(
        path / "SHA256SUMS",
        path,
        expected
    )


with open(lock, "a") as lockfile:

    fcntl.flock(
        lockfile,
        fcntl.LOCK_EX | fcntl.LOCK_NB
    )

    valid = []
    invalid = []

    print("HOST:", host)
    print("DIRECTORY:", base)
    print("KEEP:", KEEP)
    print("MODE:", "APPLY" if APPLY else "DRY RUN")

    for path in sorted(base.iterdir()):

        if mode == "app":
            if not re.fullmatch(
                r"nextcloud-db-\d{8}-\d{6}\.sql\.gz",
                path.name
            ):
                continue

            if not regular_file(path):
                continue

            verify = verify_app

        else:
            if not re.fullmatch(
                r"\d{8}-\d{6}", path.name
            ):
                continue

            if not path.is_dir() or path.is_symlink():
                continue

            verify = verify_ops

        try:
            ok = verify(path)
        except Exception:
            ok = False

        if ok:
            valid.append(path)
            print("VALID:", path.name)
        else:
            invalid.append(path)
            print("PRESERVE INVALID:", path.name)

    valid.sort(key=lambda p: p.name)

    expired = valid[:-KEEP]

    for path in expired:

        if not APPLY:
            print("WOULD DELETE:", path.name)
            continue

        if mode == "app":
            path.unlink()
            Path(str(path) + ".sha256").unlink()
        else:
            shutil.rmtree(path)

        print("DELETED:", path.name)

    print("VALID BACKUPS:", len(valid))
    print("INVALID PRESERVED:", len(invalid))
    print("ELIGIBLE FOR DELETION:", len(expired))
    print("RETENTION COMPLETED")
