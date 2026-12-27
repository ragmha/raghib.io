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
# The writer's number is kept as a link on the lab's own disk, so a leftover can't point at someone else's mount or process.
ours() { mountpoint -q "$D" && [ -L "$D/.writer" ] || { echo "No lab is running. Use start first."; exit 1; }; }
stop_writer() {
  local p; p=$(readlink "$D/.writer")
  [ "$(readlink "/proc/$p/fd/9" 2>/dev/null)" = "$D/logs/app.log (deleted)" ] && kill "$p" || true
}
case "${1:-}" in
start)
  mkdir "$D" || { echo "Run stop first, or remove $D if it is yours."; exit 1; }
  mount -t tmpfs -o size=64m tmpfs "$D" || { rmdir "$D"; exit 1; }
  mkdir "$D/logs"
  for i in 1 2 3; do head -c 3M /dev/zero > "$D/logs/app.log.$i"; done
  # A writer keeps a deleted file open: rotated by hand, never told to reopen.
  bash -c "exec 9>$D/logs/app.log; head -c 48M /dev/zero >&9; rm $D/logs/app.log; exec sleep 3600" &
  ln -s "$!" "$D/.writer"; sleep 2; use ;;
check)
  ours; use
  echo "files we can see: $(du -sm "$D" | cut -f1) MB"
  echo "deleted but still open:"
  for f in /proc/[0-9]*/fd/*; do
    t=$(readlink "$f" 2>/dev/null) || continue
    case "$t" in "$D"*"(deleted)") p=${f#/proc/}; p=${p%%/*}
      echo "  pid $p ($(cat /proc/$p/comm)) $(( $(stat -Lc %s "$f") / 1048576 )) MB $t";; esac
  done ;;
wrong) ours; rm -f "$D"/logs/app.log.*; use ;;
right) ours; stop_writer; sleep 1; use ;;
stop)  ours; stop_writer; sleep 1; umount "$D"; rmdir "$D" ;;
*) sed -n 2,8p "$0" ;;
esac
