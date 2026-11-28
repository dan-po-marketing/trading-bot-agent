#!/bin/bash
# Installs or updates the Mac fetcher (lab/macfetch.py) on Daniel's Mac. Run from a lab checkout:
#   bash lab/macfetch_install.sh
# It copies lab/macfetch.py to a fixed place, so code pushed to the repo later never runs on the Mac until a
# session reruns this script. The job gets its own clone (it reads lab/macfetch.json there and pushes lab/macdata)
# and its own venv. Stop it: launchctl bootout gui/$(id -u)/com.endless.tradingbot.macfetch
set -euo pipefail

LABEL=com.endless.tradingbot.macfetch
DIR="${MACFETCH_DIR:-$HOME/work/tradingbot-macfetch}"
PY="${MACFETCH_PYTHON:-$(command -v python3.11 || command -v python3)}"
SRC="$(cd "$(dirname "$0")/.." && pwd)"
URL="$(git -C "$SRC" remote get-url origin)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOGDIR="$HOME/Library/Logs/TradingBotMacFetch"   # launchd creates the log file itself (macos-launchd.md)

mkdir -p "$DIR" "$LOGDIR"
[ -d "$DIR/repo/.git" ] || git clone -q "$URL" "$DIR/repo"
git -C "$DIR/repo" checkout -q main
git -C "$DIR/repo" pull -q --rebase origin main
[ -x "$DIR/venv/bin/python" ] || "$PY" -m venv "$DIR/venv"
"$DIR/venv/bin/pip" install -q --disable-pip-version-check -r "$SRC/requirements.txt"
install -m 644 "$SRC/lab/macfetch.py" "$DIR/macfetch.py"

"$DIR/venv/bin/python" -I - "$PLIST" "$LABEL" "$DIR" "$LOGDIR" <<'EOF'
import plistlib, sys
plist, label, d, logs = sys.argv[1:5]
with open(plist, "wb") as f:
    plistlib.dump({
        "Label": label,
        "ProgramArguments": [f"{d}/venv/bin/python", "-I", f"{d}/macfetch.py"],
        "WorkingDirectory": d,
        "EnvironmentVariables": {"MACFETCH_REPO": f"{d}/repo", "PYTHONUNBUFFERED": "1",
                                 "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"},
        # Every 30 min of awake time, catching up after a wake (macos-launchd.md #2, #7): slots, not wall-clock.
        "StartInterval": 1800,
        "RunAtLoad": True,
        "ProcessType": "Background",
        "StandardOutPath": f"{logs}/macfetch.log",
        "StandardErrorPath": f"{logs}/macfetch.log",
    }, f)
EOF
plutil -lint "$PLIST"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "installed $LABEL: fetcher $DIR/macfetch.py, clone $DIR/repo, log $LOGDIR/macfetch.log"
