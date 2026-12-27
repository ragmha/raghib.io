#!/usr/bin/env bash
# A full disk with a tempting wrong answer. Run as root on a throwaway Linux machine.
#   sudo ./disk-lab.sh start    fill a 64 MB test disk
#   sudo ./disk-lab.sh check    the evidence that tells the two causes apart
#   sudo ./disk-lab.sh wrong    try the plausible fix: delete the old logs
#   sudo ./disk-lab.sh right    try the fix the evidence supports
#   sudo ./disk-lab.sh stop     clean up
set -euo pipefail
D=/tmp/disk-lab
use() { df -m --output=used,avail,pcent "$D" | tail -1 | awk '{print "disk: "$1" MB used, "$2" MB free, "$3}'; }
case "${1:-}" in
start)
  mkdir -p "$D"; mountpoint -q "$D" || mount -t tmpfs -o size=64m tmpfs "$D"
  mkdir -p "$D/logs"
  for i in 1 2 3; do head -c 3M /dev/zero > "$D/logs/app.log.$i"; done
  # A writer keeps a deleted file open: rotated by hand, never told to reopen.
  bash -c "exec 9>$D/logs/app.log; head -c 48M /dev/zero >&9; rm $D/logs/app.log; exec sleep 3600" &
  echo $! > /tmp/disk-lab.pid; sleep 2; use ;;
check)
  use
  echo "files we can see: $(du -sm "$D" | cut -f1) MB"
  echo "deleted but still open:"
  for f in /proc/[0-9]*/fd/*; do
    t=$(readlink "$f" 2>/dev/null) || continue
    case "$t" in "$D"*"(deleted)") p=${f#/proc/}; p=${p%%/*}
      echo "  pid $p ($(cat /proc/$p/comm)) $(( $(stat -Lc %s "$f") / 1048576 )) MB $t";; esac
  done ;;
wrong) rm -f "$D"/logs/app.log.*; use ;;
right) kill "$(cat /tmp/disk-lab.pid)"; sleep 1; use ;;
stop)  kill "$(cat /tmp/disk-lab.pid)" 2>/dev/null || true; umount "$D"; rmdir "$D"; rm -f /tmp/disk-lab.pid ;;
*) sed -n 2,8p "$0" ;;
esac
