# Shows, as it happens, what an AppLoad app sends xochitl to draw: each area
# it asks to refresh (and its share of the screen) and each refresh-mode change.
# For finding what makes an app refresh too much, or flash.
#   rm-qtfb-trace [PATTERN] [SECONDS]
# PATTERN picks the app among xochitl's child processes, by its command line
# (default: the most recently started one). Stops after SECONDS, or Ctrl-C.
# Copies a static strace to the tablet when it changed.
# RM_HOST picks the ssh host (default: remarkable).

set -euo pipefail
if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    echo "Usage: rm-qtfb-trace [PATTERN] [SECONDS]"
    exit 0
fi
host="${RM_HOST:-remarkable}"
pattern="${1:-}"
seconds="${2:-0}"
case "$seconds" in *[!0-9]*) echo "rm-qtfb-trace: SECONDS must be a number" >&2; exit 1 ;; esac
remote=/home/root/.local/bin/rm-strace
binary="@strace@/bin/strace"

checksum=$(md5sum "$binary" | cut -d' ' -f1)
if ! ssh "$host" "echo '$checksum  $remote' | md5sum -c -s 2>/dev/null"; then
    ssh "$host" "mkdir -p $(dirname "$remote")"
    scp -q "$binary" "$host:$remote.new"
    ssh "$host" "chmod +x $remote.new && mv $remote.new $remote"
fi

# On the tablet: find the app (xochitl's newest matching child, not a shell),
# print the screen size, then trace it
quoted="'$(printf '%s' "$pattern" | sed "s/'/'\\\\''/g")'"
ssh "$host" "pattern=$quoted; seconds=$seconds; remote=$remote; "'
x=$(pidof xochitl) || { echo "rm-qtfb-trace: xochitl is not running" >&2; exit 1; }
pid=""
for p in $(ls -d /proc/[0-9]* | sed "s|/proc/||" | sort -n); do
    [ "$(sed -n "s/^PPid:\t//p" /proc/$p/status 2>/dev/null)" = "$x" ] || continue
    cmd=$(tr "\0" " " < /proc/$p/cmdline 2>/dev/null) || continue
    case "$cmd" in /bin/sh*|sh\ *|"") continue ;; esac
    if [ -z "$pattern" ] || printf "%s" "$cmd" | grep -q -e "$pattern"; then pid=$p; picked=$cmd; fi
done
[ -n "$pid" ] || { echo "rm-qtfb-trace: no app found among xochitl'"'"'s children" >&2; exit 1; }
echo "rm-qtfb-trace: tracing $pid: $(printf "%s" "$picked" | cut -c1-100)" >&2
if grep -qi chiappa /proc/device-tree/model 2>/dev/null; then echo "954 1696"; else echo "1620 2160"; fi
if [ "$seconds" -gt 0 ]; then
    exec timeout "$seconds" "$remote" -p "$pid" -f -tt -e trace=sendto -e signal=none -xx -s 64 2>&1
else
    exec "$remote" -p "$pid" -f -tt -e trace=sendto -e signal=none -xx -s 64 2>&1
fi' | {
    read -r width height
    python3 @decoder@ "$width" "$height"
}
