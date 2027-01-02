# Running an app on the PC

```sh
appload-run dist-pc/myapp
```

stands in for AppLoad: it provides the `net.asivery.AppLoad` QML module,
starts the app's backend over AppLoad's socket protocol, and shows the
frontend at the Paper Pro Move's resolution (`--size pro` for the Paper Pro,
or `WIDTHxHEIGHT`). xochitl's own QML modules that apps may use, and
xochitl-helpers' extension, are replaced by stand-ins that do nothing.

On macOS, which has no `SOCK_SEQPACKET` Unix sockets, `appload-run` and
backends built with xochitl-helpers' `appload.h` carry the same messages
over a stream socket instead. A backend built for the PC must also avoid
Linux-only APIs; xochitl-helpers' headers already do (there, `pen_strokes.h`
finds no digitizer).

To test without a display:

```sh
QT_QPA_PLATFORM=offscreen appload-run --tap 477,890 --screenshot shot.png dist-pc/myapp
```

`--tap X,Y` clicks and `--stroke X1,Y1:X2,Y2:...` drags like a pen, before
`--screenshot` saves the window and quits. With `--control SOCKET` the app
stays open and takes commands one at a time: `appload-run --send SOCKET tap
477,890`, `stroke ...`, `screenshot shot.png`, `quit`.

## Native apps

`appload-run` runs QML apps. For an app that draws in AppLoad's framebuffer
itself (`"qtfb": true` in its `external.manifest.json`), on Linux:

```sh
qtfb-run --screenshot shot.png ./myapp
```

gives it a framebuffer of the size it asks for, without a display, and
prints each area it refreshes and each refresh-mode change. Its standard
input takes commands that play the user (`touch`, `pen`, `drag`, `key`,
`type`, `rotate`, `wait`, `screenshot`, `quit`...: see `qtfb-run --help`), so
a whole test can be piped in, and `qtfb-summary` adds up what was refreshed
after each `mark`:

```sh
qtfb-run ./myapp << 'END' | qtfb-summary
wait 2
mark typing
type 0.5 hello
mark stopped
wait 3
quit
END
```

