#!/usr/bin/env bash
# Runs one lab tick inside the lead's cloud session and saves state, as .github/workflows/agent.yml does.
# Used while GitHub Actions minutes are exhausted (2026-12-09 .. 2027-01-01). Usage: lead/tick_here.sh [--no-llm]
set -u
cd "$(dirname "$0")/.."
exec 9>/tmp/lab-tick.lock; flock -n 9 || { echo "another tick is running"; exit 0; }
git pull -q --rebase --autostash origin main || { echo "pull failed"; exit 1; }
[ -d .venv ] || { python3 -m venv .venv && .venv/bin/pip -q install -r requirements.txt; }
K=/tmp/claude-0/s/223964932425/scratchpad/bookrec/export_key2
[ -s "$K" ] && export BOOKREC_KEY="$(cat "$K")"
.venv/bin/python -I lab/tick.py "$@"; rc=$?
for p in experiments screens knowledge reports lab/state lab/registry.json lab/status.json lab/widget.json lab/tracker.json lab/macfetch.json lab/bookdata; do
  [ -e "$p" ] && git add -A -- "$p"
done
if ! git diff --cached --quiet; then
  git -c user.name=lab-bot -c user.email=lab-bot@users.noreply.github.com commit -qm "lab: $(date -u +%Y-%m-%dT%H:%MZ)"
  git pull -q --rebase --autostash origin main && git push -q origin HEAD:main || echo "push failed"
fi
exit $rc
