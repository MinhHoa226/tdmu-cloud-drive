import ipaddress

ALLOWED_SERVERS = {"cloud-ops", "cloud-app"}
ALLOWED_JAILS = {"sshd"}


def validate_ip(raw_ip: str) -> str:
    if not isinstance(raw_ip, str) or not raw_ip.strip():
        raise ValueError("Địa chỉ IP không được để trống")
    try:
        return str(ipaddress.ip_address(raw_ip.strip()))
    except ValueError as exc:
        raise ValueError("Địa chỉ IPv4 hoặc IPv6 không hợp lệ") from exc


def validate_server(server: str) -> str:
    if server not in ALLOWED_SERVERS:
        raise ValueError("Máy chủ không nằm trong danh sách cho phép")
    return server


def validate_jail(jail: str) -> str:
    if jail not in ALLOWED_JAILS:
        raise ValueError("Jail không nằm trong danh sách cho phép")
    return jail


def validate_interval(raw_interval) -> int:
    try:
        val = int(raw_interval)
    except (TypeError, ValueError) as exc:
        raise ValueError("Khoảng thời gian không hợp lệ") from exc
    if val < 1 or val > 48:
        raise ValueError("Khoảng thời gian phải từ 1 đến 48 giờ")
    return val


def validate_reason(raw_reason: str) -> str:
    if not isinstance(raw_reason, str):
        raise ValueError("Lý do không hợp lệ")
    cleaned = " ".join(raw_reason.strip().split())
    if len(cleaned) < 5 or len(cleaned) > 250:
        raise ValueError("Lý do thao tác phải từ 5 đến 250 ký tự")
    return cleaned
