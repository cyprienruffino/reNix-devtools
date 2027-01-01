# Releasing an app

Building takes Nix, but installing a release doesn't: the reusable workflow
[appload-release.yml](../.github/workflows/appload-release.yml) builds an app
in its repository's dev shell when a release is published on GitHub, and
attaches it to the release as `NAME-aarch64.tar.gz`, with `SHA256SUMS`. Its
header shows the workflow to add to an app's repository; the template has
it. Then anyone installs the latest release from a PC with:

```sh
curl -L https://github.com/OWNER/REPO/releases/latest/download/NAME-aarch64.tar.gz | ssh root@10.11.99.1 'tar -xzf - -C /home/root/xovi/exthome/appload/'
```

and taps Reload in AppLoad's menu.


## Packages built with Nix

Apps and extensions that reNix builds (xovi extensions, apps with Nix
libraries) release with
[renix-release.yml](../.github/workflows/renix-release.yml) instead: it
builds the repo's reNix package on an arm64 runner, then runs a script of
the repo's that packs the files to attach. Its header has an example. It
builds with reNix's and reNix-devtools' latest commits, which it writes in
a `BUILDINFO` file attached to the release; its `renix-rev` and
`devtools-rev` inputs build with given ones instead, to build a release
again the same.

For an app linked against Nix's libraries, `bundle-nix-app SRC DEST PREFIX`
(`nix run .#bundle-nix-app`) makes its folder self-contained: it copies the
libraries its programs need, glibc included, into `DEST/lib`, and points
the programs at them, for a folder installed at `PREFIX`.
