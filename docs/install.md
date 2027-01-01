# Installing reNix-devtools

The tools come with [Nix](https://nixos.org/download/), which installs on
any Linux distribution and on macOS, next to the system's own packages:

```sh
sh <(curl -L https://nixos.org/nix/install) --daemon
```

Then enable flakes, once: add `experimental-features = nix-command flakes`
to `~/.config/nix/nix.conf`. (The
[Determinate Systems installer](https://github.com/DeterminateSystems/nix-installer)
does both in one step.)

To try the tools without installing them:

```sh
nix shell github:cyprienruffino/reNix-devtools
```

To install them in your user's profile:

```sh
nix profile add github:cyprienruffino/reNix-devtools
```

(`nix profile install` with older versions of Nix.) Or, if you manage your
system or home with Nix, add the flake as an input
(`inputs.renix-devtools.url =
"github:cyprienruffino/reNix-devtools"`) and import its module:

- home-manager, on any Linux or macOS:
  `renix-devtools.homeModules.default`;
- nix-darwin: `renix-devtools.darwinModules.default`;
- NixOS: `renix-devtools.nixosModules.default`;

then set `programs.renix-devtools.enable = true;`. The overlay
(`renix-devtools.overlays.default`) adds
`pkgs.renix-devtools` and each tool by name.

The commands that talk to the tablet use SSH, as the host `remarkable`
(set `RM_HOST` to use another, e.g. `RM_HOST=root@10.11.99.1` over USB).
xovi and AppLoad must be installed on the tablet.


## The dev shell

```sh
nix develop github:cyprienruffino/reNix-devtools
```

or, in a project's own flake, `renix-devtools.devShells.${system}.default`.
It has:

- a cross compiler for the tablet, and `$RM_TOOLCHAIN_FILE` for CMake
  (`cmake -B build -DCMAKE_TOOLCHAIN_FILE=$RM_TOOLCHAIN_FILE`). On Linux
  it's GCC (`aarch64-unknown-linux-gnu-gcc` and `g++`); on macOS, clang and
  lld (`aarch64-remarkable-linux-gnu-clang` and `clang++`), with the same
  glibc and libstdc++. Binaries use the tablet's dynamic linker and link
  libstdc++ statically, so they only need the tablet's glibc;
- Qt 6's `rcc`, `qml` and `qmltestrunner`, to pack, preview and test QML;
- CMake, Ninja, pkg-config and Python;
- the tools below.

