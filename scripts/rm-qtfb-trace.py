# Decodes strace output (-tt -e trace=sendto -xx) of an AppLoad app's writes
# to xochitl's framebuffer socket (the QTFB protocol), as it comes.
#   rm-qtfb-trace-decode WIDTH HEIGHT < strace-output
import re
import struct
import sys

width, height = int(sys.argv[1]), int(sys.argv[2])
modes = {0: "ufast", 1: "fast", 2: "animate", 3: "content", 4: "UI"}
for line in sys.stdin:
    m = re.search(r'^(?:\[pid\s+\d+\] )?([\d:.]+ )?sendto\(\d+, "([^"]*)"', line)
    if not m:
        # strace's own messages (attached, detached, errors)
        if not line.startswith(("sendto(", "---", "+++")) and "resumed" not in line:
            print(line.rstrip(), file=sys.stderr)
        continue
    data = bytes(int(h, 16) for h in re.findall(r"\\x([0-9a-f]{2})", m.group(2)))
    time, kind = (m.group(1) or "").strip(), data[0] if data else -1
    # A message is a type byte, then (4-aligned) its contents
    if kind == 1 and len(data) >= 24:
        update, x, y, w, h = struct.unpack_from("<5i", data, 4)
        share = 100 * w * h / (width * height)
        print(f"{time} update {'partial' if update == 1 else 'all'} {x},{y} {w}x{h} ({share:.0f}%)", flush=True)
    elif kind == 5 and len(data) >= 8:
        mode = struct.unpack_from("<i", data, 4)[0]
        print(f"{time} refresh mode {modes.get(mode, mode)}", flush=True)
    elif kind == 6:
        print(f"{time} full refresh requested", flush=True)
    elif kind == 3:
        print(f"{time} terminate", flush=True)
    else:
        print(f"{time} message type {kind}", flush=True)
