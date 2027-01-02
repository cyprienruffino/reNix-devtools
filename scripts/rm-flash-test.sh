# Installs "Flash test" in AppLoad: an app that refreshes the screen in
# different ways, one every 5 seconds, to see which ones flash.
#   rm-flash-test            installs it
#   rm-flash-test --remove   removes it
# RM_HOST picks the ssh host (default: remarkable).

set -euo pipefail
case "${1:-}" in
-h|--help)
    echo "Usage: rm-flash-test [--remove]"
    ;;
--remove)
    ssh "${RM_HOST:-remarkable}" rm -rf /home/root/xovi/exthome/appload/flash-test
    echo "Removed. Tap Reload in AppLoad's menu now: opening an app that is gone can crash xochitl"
    ;;
"")
    rm-deploy "@app@/flash-test"
    cat <<'STEPS'
Then open "Flash test", and watch what flashes:
   0 s  the stripes appear
   5 s  a square: a small refresh, UI mode
  10 s  nothing to see: the change to fast mode
  15 s  a square: a small refresh, fast mode
  20 s  nothing to see: the change to UI mode
  25 s  a square: a small refresh, UI mode
  30 s  the stripes move: a large refresh, UI mode
  35 s  the stripes move: a large refresh, fast mode
It closes at 40 s. `rm-flash-test --remove` removes it.
STEPS
    ;;
*)
    echo "Usage: rm-flash-test [--remove]" >&2
    exit 1
    ;;
esac
