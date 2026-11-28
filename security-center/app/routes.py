import secrets
from functools import wraps
from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for
from app.db import get_audit_logs, write_audit
from app.services.auth import get_user, toggle_mfa, verify_login
from app.services.executor import run_app_action, run_ops_action
from app.validators import validate_interval, validate_ip, validate_jail, validate_reason, validate_server

bp = Blueprint("secui", __name__)

@bp.after_request
def security_cache_headers(response):
    if (
        request.path in ("/", "/login")
        or request.path.startswith("/api/")
    ):
        response.headers["Cache-Control"] = (
            "no-store, no-cache, must-revalidate, private"
        )
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

    return response


def _client_ip():
    import ipaddress

    peer = request.remote_addr or ""

    try:
        peer_ip = ipaddress.ip_address(peer)
    except ValueError:
        return "unknown"

    # Trust forwarded IP only from the local reverse proxy.
    if not peer_ip.is_loopback:
        return str(peer_ip)

    forwarded = request.headers.get(
        "X-Forwarded-For", ""
    ).strip()

    # Nginx supplies exactly one client address.
    if not forwarded or "," in forwarded or "%" in forwarded:
        return str(peer_ip)

    try:
        return str(ipaddress.ip_address(forwarded))
    except ValueError:
        return str(peer_ip)

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        username = session.get("user")

        user = get_user(username) if username else None

        if not user or user.get("role") not in ("admin", "viewer"):
            session.clear()

            if request.path.startswith("/api/"):
                response = jsonify({
                    "ok": False,
                    "error": "Authentication required"
                })
                response.headers["Cache-Control"] = "no-store"
                return response, 401

            return redirect(url_for("secui.login_page"))

        session["role"] = user["role"]
        session.permanent = True

        return fn(*args, **kwargs)

    return wrapper



def audit_denied(action, reason):
    actor = session.get("user")

    if not actor:
        return

    try:
        write_audit(
            _client_ip(),
            "cloud-ops",
            action,
            request.endpoint or "unknown",
            reason,
            "DENIED",
            "Request rejected before execution",
            actor
        )
    except Exception:
        import logging
        logging.getLogger(__name__).exception(
            "Unable to record denied request"
        )


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            audit_denied(
                "rbac-denied",
                "Administrator access required"
            )
            response = jsonify({
                "ok": False,
                "error": "Administrator access required"
            })

            response.headers["Cache-Control"] = "no-store"

            return response, 403

        return fn(*args, **kwargs)

    return wrapper


def csrf_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        tok = request.headers.get("X-CSRF-Token", "")
        expected = session.get("csrf_token", "")

        valid = (
            isinstance(tok, str)
            and isinstance(expected, str)
            and bool(tok)
            and bool(expected)
            and tok.isascii()
            and expected.isascii()
            and secrets.compare_digest(tok, expected)
        )

        if not valid:
            audit_denied(
                "csrf-denied",
                "Invalid CSRF token"
            )
            response = jsonify({
                "ok": False,
                "error": "Invalid CSRF token"
            })
            response.headers["Cache-Control"] = "no-store"
            return response, 403
        return fn(*args, **kwargs)
    return wrapper

@bp.route("/login", methods=["GET"])
def login_page():
    return redirect(url_for("secui.dashboard")) if session.get("user") else render_template("login.html")

@bp.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "ok": False,
            "error": "Invalid request"
        }), 400

    username = data.get("username", "")
    password = data.get("password", "")
    otp = data.get("otp", "")

    if (
        not isinstance(username, str)
        or not isinstance(password, str)
        or not isinstance(otp, str)
        or len(username) > 128
        or len(password) > 4096
        or len(otp) > 32
    ):
        return jsonify({
            "ok": False,
            "error": "Invalid login parameters"
        }), 400

    user_in = username.strip()
    ok, msg, user = verify_login(user_in, password, otp)
    if not ok:
        if msg == "MFA_REQUIRED":
            return jsonify({"ok": False, "mfa_required": True, "error": "MFA code required"}), 200
        write_audit(_client_ip(), "cloud-ops", "login", user_in or "unknown", "Web login attempt", "FAILED", "Login rejected", "anonymous")
        return jsonify({"ok": False, "error": msg}), 401
    session.clear()
    session["user"] = user["username"]
    session["role"] = user["role"]
    session["csrf_token"] = secrets.token_hex(24)
    write_audit(_client_ip(), "cloud-ops", "login", user["username"], "Web login", "SUCCESS", "Logged in", user["username"])
    return jsonify({"ok": True, "user": user["username"]})

@bp.route("/api/logout", methods=["POST"])
@login_required
@csrf_required
def api_logout():
    u = session["user"]
    write_audit(_client_ip(), "cloud-ops", "logout", u, "Web logout", "SUCCESS", "", u)
    session.clear()
    return jsonify({"ok": True})

@bp.route("/api/mfa/toggle", methods=["POST"])
@login_required
@csrf_required
def api_mfa_toggle():
    data = request.get_json(silent=True) or {}
    u = session["user"]
    if not isinstance(data, dict):
        return jsonify({
            "ok": False,
            "error": "Invalid request"
        }), 400

    enabled = data.get("enabled")
    code = data.get("code", "")

    if type(enabled) is not bool or not isinstance(code, str):
        return jsonify({
            "ok": False,
            "error": "Invalid MFA parameters"
        }), 400

    ok, msg = toggle_mfa(u, enabled, code)
    write_audit(_client_ip(), "cloud-ops", "mfa-toggle", u, "Toggle TOTP MFA", "SUCCESS" if ok else "FAILED", msg, u)
    return jsonify({"ok": ok, "message": msg}), (200 if ok else 400)

@bp.route("/", methods=["GET"])
@login_required
def dashboard():
    u = get_user(session["user"])
    return render_template("dashboard.html", user=u, csrf_token=session.get("csrf_token", ""))

@bp.route("/api/status", methods=["GET"])
@login_required
def api_status():
    return jsonify({"ok": True, "ops": run_ops_action(["health"]), "app": run_app_action(["health"])})

@bp.route("/api/fail2ban/status", methods=["GET"])
@login_required
def api_f2b_status():
    return jsonify({
        "ok": True,
        "ops": run_ops_action(["f2b-status", "sshd"]),
        "app": run_app_action(["f2b-status", "sshd"]),
    })

@bp.route("/api/fail2ban/unban", methods=["POST"])
@login_required
@admin_required
@csrf_required
def api_f2b_unban():
    data = request.get_json(silent=True) or {}
    try:
        srv = validate_server(str(data.get("server", "")).strip())
        jail = validate_jail(str(data.get("jail", "sshd")).strip())
        ip = validate_ip(str(data.get("ip", "")))
        reason = validate_reason(str(data.get("reason", "")))
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    res = run_ops_action(["f2b-unban", jail, ip]) if srv == "cloud-ops" else run_app_action(["f2b-unban", jail, ip])
    write_audit(_client_ip(), srv, "f2b-unban", f"{jail}:{ip}", reason, "SUCCESS" if res.get("ok") else "FAILED", "Unban completed" if res.get("ok") else "Unban failed", session["user"])
    return jsonify(res), (200 if res.get("ok") else 400)

@bp.route("/api/nextcloud/bruteforce/attempts", methods=["GET"])
@login_required
def api_nc_bf_attempts():
    try:
        ip = validate_ip(request.args.get("ip", ""))
        interval = validate_interval(request.args.get("interval", 12))
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    res = run_app_action(["nc-bf-attempts", ip, str(interval)])
    return jsonify(res), (200 if res.get("ok") else 400)

@bp.route("/api/nextcloud/bruteforce/reset", methods=["POST"])
@login_required
@admin_required
@csrf_required
def api_nc_bf_reset():
    data = request.get_json(silent=True) or {}
    try:
        ip = validate_ip(str(data.get("ip", "")))
        reason = validate_reason(str(data.get("reason", "")))
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    res = run_app_action(["nc-bf-reset", ip])
    write_audit(_client_ip(), "cloud-app", "nc-bf-reset", ip, reason, "SUCCESS" if res.get("ok") else "FAILED", "Reset completed" if res.get("ok") else "Reset failed", session["user"])
    return jsonify(res), (200 if res.get("ok") else 400)

@bp.route("/api/logs/nextcloud", methods=["GET"])
@login_required
@admin_required
def api_nc_logs():
    res = run_app_action(["nc-logs", "40"])
    return jsonify(res), (200 if res.get("ok") else 400)

@bp.route("/api/logs/ops", methods=["GET"])
@login_required
@admin_required
def api_ops_logs():
    res = run_ops_action(["ops-logs", "50"])
    return jsonify(res), (200 if res.get("ok") else 400)

@bp.route("/api/audit", methods=["GET"])
@login_required
@admin_required
def api_audit():
    return jsonify({"ok": True, "logs": get_audit_logs(100)})

@bp.route("/api/garage/status", methods=["GET"])
@login_required
def api_garage_status():

    res = run_ops_action(["garage-status"])

    if not res.get("ok"):
        return jsonify({
            "ok": False,
            "error": "Garage monitoring unavailable"
        }), 503

    response = jsonify(res)
    response.headers["Cache-Control"] = "no-store"
    return response

@bp.route("/api/infrastructure/status", methods=["GET"])
@login_required
def api_infrastructure_status():
    from concurrent.futures import ThreadPoolExecutor


    def collect_server(runner, expected_server):
        try:
            result = runner(["infra-status"])

            if not isinstance(result, dict):
                raise RuntimeError("Invalid response")

            data = result.get("data")

            if (
                result.get("ok") is True
                and isinstance(data, dict)
                and data.get("server") == expected_server
            ):
                return {
                    "ok": True,
                    "data": data,
                    "error": None
                }

        except Exception:
            pass

        return {
            "ok": False,
            "data": None,
            "error": "Infrastructure monitoring unavailable"
        }

    with ThreadPoolExecutor(max_workers=2) as executor:
        app_future = executor.submit(
            collect_server,
            run_app_action,
            "cloud-app"
        )

        ops_future = executor.submit(
            collect_server,
            run_ops_action,
            "cloud-ops"
        )

        app_result = app_future.result()
        ops_result = ops_future.result()

    available = sum([
        app_result["ok"],
        ops_result["ok"]
    ])

    response = jsonify({
        "ok": available > 0,
        "partial": available == 1,
        "available_servers": available,
        "expected_servers": 2,
        "app": app_result,
        "ops": ops_result
    })

    response.headers["Cache-Control"] = "no-store"

    return response, 200 if available > 0 else 503
