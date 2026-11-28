# Cloud Security Control Center

Cổng giám sát và phản ứng sự cố bảo mật tập trung cho cụm 2 máy chủ Linux (`CLOUD-OPS` và `CLOUD-APP`) vận hành trên mạng riêng ảo **Tailscale VPN**.

## Kiến trúc tổng quan
- **CLOUD-OPS (`100.64.0.20`)**: Chạy Nginx Reverse Proxy (`HTTPS :8443` chỉ bind trên IP Tailscale), Gunicorn (`127.0.0.1:8090`), Python Flask Backend, SQLite Audit DB (`/var/lib/secui/data/secui.db`) và `/usr/local/sbin/secui-ops-wrapper.py`.
- **CLOUD-APP (`100.64.0.10` / `10.10.20.10`)**: Chạy Nextcloud Core (`v35.0.3`, công khai qua Cloudflare Tunnel), Fail2ban (`sshd`), UFW và `/usr/local/sbin/secui-app-wrapper.py` thông qua SSH Forced Command.

## Triển khai & Rollback
Xem chi tiết cấu hình mẫu tại thư mục `deploy/`, `.env.example` và script `create_admin.py`.
