import json
import subprocess
from app.config import Config

CMD_TIMEOUT = 15
MAX_OUTPUT = 131072


def _parse_wrapper_output(proc_result, fallback_action: str) -> dict:
    stdout = (proc_result.stdout or "")[:MAX_OUTPUT].strip()
    stderr = (proc_result.stderr or "")[:MAX_OUTPUT].strip()
    if not stdout:
        return {
            "ok": False,
            "action": fallback_action,
            "data": None,
            "error": stderr or f"Empty output (exit code {proc_result.returncode})",
        }
    try:
        parsed = json.loads(stdout)
        if isinstance(parsed, dict) and "ok" in parsed:
            return parsed
    except json.JSONDecodeError:
        pass
    return {
        "ok": False,
        "action": fallback_action,
        "data": None,
        "error": "Invalid JSON response from security wrapper",
    }


def run_ops_action(args: list) -> dict:
    action = args[0] if args else "unknown"
    cmd = ["sudo", "-n", Config.OPS_WRAPPER] + [str(a) for a in args]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=CMD_TIMEOUT, shell=False)
        return _parse_wrapper_output(res, action)
    except subprocess.TimeoutExpired:
        return {"ok": False, "action": action, "data": None, "error": "OPS command timed out"}
    except Exception:
        return {"ok": False, "action": action, "data": None, "error": "Failed to execute OPS wrapper"}


def run_app_action(args: list) -> dict:
    action = args[0] if args else "unknown"
    remote_cmd = " ".join(str(a) for a in args)
    cmd = [
        "/usr/bin/ssh", "-i", Config.SSH_KEY_PATH, "-o", "BatchMode=yes",
        "-o", "ConnectTimeout=6", "-o", "StrictHostKeyChecking=yes",
        "-o", f"UserKnownHostsFile={Config.SSH_KNOWN_HOSTS}",
        "-o", "IdentitiesOnly=yes", f"{Config.APP_USER}@{Config.APP_HOST}", remote_cmd,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=CMD_TIMEOUT, shell=False)
        return _parse_wrapper_output(res, action)
    except subprocess.TimeoutExpired:
        return {"ok": False, "action": action, "data": None, "error": "CLOUD-APP SSH timed out"}
    except Exception:
        return {"ok": False, "action": action, "data": None, "error": "Failed to connect to CLOUD-APP"}
