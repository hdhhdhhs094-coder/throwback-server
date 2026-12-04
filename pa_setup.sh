#!/usr/bin/env bash
# PythonAnywhere one-shot setup: clone/update the server and wire up the
# web app's WSGI file automatically. Run from a Bash console:
#   bash ~/throwback-server/pa_setup.sh
# or bootstrap in one line:
#   curl -sL https://raw.githubusercontent.com/hdhhdhhs094-coder/throwback-server/main/pa_setup.sh | bash
set -e

DIR="$HOME/throwback-server"
REPO="https://github.com/hdhhdhhs094-coder/throwback-server"

echo "==> Getting the server code"
if [ -d "$DIR/.git" ]; then
  git -C "$DIR" pull --ff-only || true
else
  git clone --depth 1 "$REPO" "$DIR"
fi

echo "==> Making sure Flask is available"
python3 -c "import flask" 2>/dev/null || pip install --user flask >/dev/null 2>&1 || true

echo "==> Wiring up the web app"
WSGI="$(ls /var/www/*_wsgi.py 2>/dev/null | head -1 || true)"
if [ -z "$WSGI" ]; then
  echo
  echo "!! No web app found yet."
  echo "   On the Web tab: Add a new web app -> Manual configuration -> Python 3.10,"
  echo "   finish it, then run this again:  bash ~/throwback-server/pa_setup.sh"
  exit 1
fi

cat > "$WSGI" <<EOF
import sys
path = '$DIR'
if path not in sys.path:
    sys.path.insert(0, path)
from server import app as application
EOF

HOST="$(basename "$WSGI" _wsgi.py | sed 's/_/./g')"
echo
echo "============================================================"
echo " Done. WSGI file set: $WSGI"
echo
echo " Now click the green RELOAD button on the Web tab, then open:"
echo "   http://$HOST/action.php?action=check_version"
echo " It should show:  no"
echo "============================================================"
