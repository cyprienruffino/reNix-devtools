# Working with the tablet

- **`rm-deploy [--restart] DIR`** installs an app folder as
  `~/xovi/exthome/appload/<name>`. Tap Reload in AppLoad's menu to load it.
  It only restarts xochitl if asked: restarting it while an app is open can
  crash it.
- **`rm-deploy-extension FILE.so`** installs a xovi extension and restarts
  xochitl to load it. It refuses while an app is open, and removes the
  extension again if xochitl doesn't come back.
- **`rm-logs [PATTERN]`** follows xochitl's log, where AppLoad and its apps
  log.
- **`rm-screenshot [FILE.png]`** takes a screenshot. It needs the
  [rm-shot](https://github.com/rmitchellscott/rm-shot) extension, and waits
  until xochitl has been up for 30 s, since rm-shot crashes it before.
- **`rm-input`** simulates input, in screen pixels, through the tablet's own
  input devices, so xochitl handles it like the real thing:
  - `rm-input tap X Y`, `rm-input swipe X1 Y1 X2 Y2 [MS]`;
  - `rm-input pen X1,Y1 X2,Y2 ... [/ X1,Y1 ...]`, a pen stroke (`/` lifts
    the pen);
  - `rm-input key KEY[+KEY...]` and `rm-input type TEXT`, on an attached
    Type Folio. Keys have their Linux names, so they go by position: on a
    French folio, `a` is the key printed Q;
  - `rm-input record [touch|pen|key]` prints what the real devices send.

  With `rm-screenshot`, that's enough to drive the tablet remotely. Take a
  fresh screenshot before each tap, since the screen may have changed. To
  close a fullscreen app, swipe down from the top center and tap the X
  before the title bar hides again.

- **`rm-qtfb-trace [PATTERN] [SECONDS]`** shows, as it happens, what an
  AppLoad app sends xochitl to draw: each area it asks to refresh, with its
  share of the screen, and each refresh-mode change. It's for finding what
  makes an app refresh too much or flash. PATTERN picks the app by its command
  line (by default, the most recently started one); it stops after SECONDS,
  or on Ctrl-C. It copies a static strace to the tablet, in
  `~/.local/bin/rm-strace`. With `rm-input`, it shows what one action costs:

  ```sh
  rm-qtfb-trace myapp 5 & sleep 2; rm-input tap 500 800; wait
  ```

  `rm-qtfb-trace myapp 20 | qtfb-summary` adds it up: how many refreshes in
  each mode, and when the large ones were.
- **`rm-flash-test`** installs "Flash test" in AppLoad, an app that refreshes
  the screen in different ways, one every 5 seconds, for someone to watch
  which flash (`--remove` removes it). On a Paper Pro with OS 3.29, small
  refreshes and changes of mode don't: what flashes is a large area
  refreshed in UI mode.

## A development loop

1. Build in the dev shell, for the PC and for the tablet.
2. Run it on the PC, e.g.
   `appload-run --delay 3000 --screenshot out.png dist-pc/myapp`, and check
   it prints no QML error: a frontend that doesn't load shows as a blank app
   on the tablet.
3. Stop the app's running backend: `ssh remarkable 'kill $(pidof entry)'`.
4. `rm-deploy dist/myapp`, then Reload in AppLoad's menu. Until then AppLoad
   keeps the old frontend, with the new backend.

Pitfalls:

- After removing an app's folder, tap Reload in AppLoad's menu: opening an
  entry whose program is gone can crash xochitl.
- An app that lists or reads xochitl's `qrc:` resources crashes xochitl.
- The window's `applicationID` in `main.qml` must match `manifest.json`'s
  id. `appload-run` doesn't check it.
- The QML engine has no `Array.flatMap`.
- A backend serving HTTP must use `send(…, MSG_NOSIGNAL)`, or a closed
  browser tab kills it with SIGPIPE.

## On the tablet

[tablet/appload-run](../tablet/appload-run) runs a QML app off-screen on the
tablet itself, to test it there (from a terminal, or an agent running on
the tablet). With [reNix](https://github.com/cyprienruffino/reNix), add it
to a tablet's home-manager configuration:

```nix
remarkable.packages = renix-devtools.renixPackages;
home.packages = [ config.remarkable.packages.appload-run.package ];
```
