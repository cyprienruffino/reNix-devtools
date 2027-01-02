"""Adds up what an AppLoad app refreshed: reads what rm-qtfb-trace (on the
tablet) or qtfb-run (on a PC) printed.

  qtfb-summary [--large PERCENT] [FILE]

For each part between two marks (qtfb-run's "mark" command): the refreshes
sent in each mode, and when the large ones were, in seconds since the mark,
with their share of the screen. A large area refreshed in the UI or content
mode is what flashes; small ones and changes of mode don't.
"""
import argparse
import re
import sys

parser = argparse.ArgumentParser(prog="qtfb-summary", description=__doc__, usage=argparse.SUPPRESS,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--large", type=float, default=5, metavar="PERCENT", help="large from this share of the screen (5)")
parser.add_argument("file", nargs="?", metavar="FILE", help="the standard input by default")
options = parser.parse_args()

parts = []  # [name, start, changes of mode, {mode: [(time, share)]}]
mode = "UI"  # AppLoad's, until the app asks for another
day = 0
last = None


def part(name, time):
    parts.append([name, time, 0, {}])


with open(options.file) if options.file else sys.stdin as source:
    for line in source:
        m = re.match(r"(\d+):(\d+):([\d.]+) (.*)", line)
        if not m:
            continue
        time = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) + day
        if last is not None and time < last - 43200:  # past midnight
            day += 86400
            time += 86400
        last, event = time, m[4]
        if event.startswith("mark "):
            part(event[5:], time)
            continue
        if not parts:
            part("start", time)
        if event.startswith("refresh mode "):
            new = event[13:]
            parts[-1][2] += new != mode
            mode = new
        elif u := re.match(r"update \w+ \S+ \d+x\d+ \((\d+)%\)", event):
            parts[-1][3].setdefault(mode, []).append((time - parts[-1][1], int(u[1])))

if not parts:
    sys.exit("qtfb-summary: no refreshes in there")
for name, _, changes, modes in parts:
    print(f"{name}: {changes} changes of mode")
    for what, updates in sorted(modes.items()):
        large = [f"{share}% at {time:.1f}s" for time, share in updates if share >= options.large]
        print(f"  {what:8}{len(updates):4} refreshes, {len(large)} large" + (": " + ", ".join(large) if large else ""))
