# reNix-devtools

Tools for developing [AppLoad](https://github.com/asivery/rm-appload) apps
for the reMarkable Paper Pro and Paper Pro Move, on Linux or macOS.

## Features

- **A dev shell** with a cross compiler for the tablet and Qt's tools.
- **A template** for a new app, with a QML frontend and a C++ backend.
- **`appload-run`** runs an app on the PC, backend included, with or
  without a display. `qtfb-run` does it for native apps.
- **Commands for the tablet**: install apps and extensions, follow its
  logs, take screenshots, simulate touches, pen strokes and keys.
- **A release workflow** that builds an app into an archive anyone can
  install without Nix.

The tablet only needs xovi and AppLoad.

## Install

You need [Nix](https://nixos.org/download/), with flakes enabled
(`experimental-features = nix-command flakes` in
`~/.config/nix/nix.conf`). Then:

```sh
nix profile add github:cyprienruffino/reNix-devtools
```

or, to try the tools without installing them, `nix shell
github:cyprienruffino/reNix-devtools`. Modules for home-manager,
nix-darwin and NixOS: see [docs/install.md](docs/install.md).

The commands reach the tablet over SSH as the host `remarkable`; set
`RM_HOST` to use another (`RM_HOST=root@10.11.99.1` over USB).

## Use

```sh
nix flake init -t github:cyprienruffino/reNix-devtools   # a new app
nix develop                                             # its dev shell
```

The new app's README says how to build it. Then:

```sh
appload-run dist-pc/myapp     # run it on the PC
rm-deploy dist/myapp          # install it on the tablet, then tap Reload in AppLoad
rm-logs myapp                 # follow its logs
```

| Command | |
| --- | --- |
| `appload-run DIR` | runs an app on the PC ([docs/appload-run.md](docs/appload-run.md)) |
| `qtfb-run APP` | runs a native app on the PC, and shows what it refreshes ([docs/appload-run.md](docs/appload-run.md#native-apps)) |
| `rm-deploy DIR` | installs an app on the tablet |
| `rm-deploy-extension FILE.so` | installs a xovi extension, and restarts xochitl |
| `rm-logs [PATTERN]` | follows xochitl's log, where apps log |
| `rm-screenshot [FILE.png]` | takes a screenshot (needs the rm-shot extension) |
| `rm-input tap X Y`, `pen`, `key`, `type`... | simulates input |
| `rm-qtfb-trace [PATTERN] [SECONDS]` | shows the areas an app refreshes, as it happens |
| `qtfb-summary [FILE]` | adds up what `rm-qtfb-trace` or `qtfb-run` printed |
| `rm-flash-test` | installs an app that shows which refreshes flash |

## More

- [docs/appload-run.md](docs/appload-run.md): running and testing apps on
  the PC.
- [docs/tablet.md](docs/tablet.md): the tablet commands in detail, a
  development loop, pitfalls.
- [docs/releasing.md](docs/releasing.md): releasing an app for people
  without Nix.
- [docs/install.md](docs/install.md): installing Nix and the tools, the dev
  shell's contents.
