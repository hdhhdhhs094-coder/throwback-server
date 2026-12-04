#!/usr/bin/env bash
#
# Throwback Server — one-shot VPS installer (Ubuntu/Debian).
# Installs the server, runs it on port 80, and keeps it running 24/7
# (auto-restart on crash, auto-start on reboot) via systemd.
#
# Usage, on a fresh VPS:
#   wget https://raw.githubusercontent.com/hdhhdhhs094-coder/throwback-server/main/install.sh
#   sudo bash install.sh
#
# The repo must be PUBLIC for the clone to work with no login. Make it public
# on GitHub first (Settings -> General -> Change visibility), or set REPO_URL
# below to an authenticated URL.

set -euo pipefail

REPO_URL="https://github.com/hdhhdhhs094-coder/throwback-server.git"
APP_DIR="/opt/throwback-server"
SVC_USER="throwback"
PORT=80

if [ "$(id -u)" != "0" ]; then
  echo "Please run with sudo:  sudo bash install.sh" >&2
  exit 1
fi

echo "==> Installing system packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y python3 python3-venv python3-pip git curl ufw

echo "==> Creating service user '$SVC_USER'"
id -u "$SVC_USER" >/dev/null 2>&1 || \
  useradd --system --create-home --shell /usr/sbin/nologin "$SVC_USER"

echo "==> Fetching the server into $APP_DIR"
if [ -d "$APP_DIR/.git" ]; then
  git -C "$APP_DIR" pull --ff-only
else
  rm -rf "$APP_DIR"
  git clone --depth 1 "$REPO_URL" "$APP_DIR"
fi

echo "==> Setting up the Python environment"
python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/pip" install --upgrade pip
"$APP_DIR/venv/bin/pip" install -r "$APP_DIR/requirements.txt"

# The service writes players.json and capture.log in APP_DIR, so it owns it.
chown -R "$SVC_USER:$SVC_USER" "$APP_DIR"

echo "==> Installing the systemd service"
cat >/etc/systemd/system/throwback-server.service <<UNIT
[Unit]
Description=Throwback Server (PG3D private backend)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$SVC_USER
WorkingDirectory=$APP_DIR
ExecStart=$APP_DIR/venv/bin/gunicorn server:app --workers 1 --bind 0.0.0.0:$PORT
# Lets a non-root service bind the privileged port 80.
AmbientCapabilities=CAP_NET_BIND_SERVICE
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

echo "==> Opening the firewall on port $PORT"
ufw allow "$PORT"/tcp >/dev/null 2>&1 || true

echo "==> Starting the service"
systemctl daemon-reload
systemctl enable --now throwback-server

sleep 2
systemctl --no-pager --full status throwback-server | head -n 12 || true

IP="$(curl -fsS https://api.ipify.org 2>/dev/null || hostname -I | awk '{print $1}')"
echo
echo "============================================================"
echo " Throwback Server is running 24/7."
echo " Server address:  http://$IP/"
echo
echo " Patch the game's host 'pixelgunserver.com' -> $IP"
echo " (an IP fits inside the old hostname, so it's a clean swap)."
echo "============================================================"
echo
echo " Handy commands:"
echo "   sudo systemctl status throwback-server     # is it running?"
echo "   sudo systemctl restart throwback-server    # restart it"
echo "   sudo journalctl -u throwback-server -f     # live logs"
echo "   tail -f $APP_DIR/capture.log               # what the game sends"
