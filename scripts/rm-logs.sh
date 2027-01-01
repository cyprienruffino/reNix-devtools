# Follows xochitl's logs on the tablet, where AppLoad apps log, optionally filtered.
#   rm-logs [pattern]
# RM_HOST picks the ssh host (default: remarkable).

set -euo pipefail
if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    echo "Usage: rm-logs [pattern]"
    exit 0
fi
host="${RM_HOST:-remarkable}"
if [ $# -gt 0 ]; then
    # Quoted for the tablet's shell: the pattern is grep's, whatever it holds
    pattern="'$(printf '%s' "$1" | sed "s/'/'\\\\''/g")'"
    ssh "$host" "journalctl -u xochitl -f -n 100 | grep -i -e $pattern"
else
    ssh "$host" journalctl -u xochitl -f -n 100
fi
