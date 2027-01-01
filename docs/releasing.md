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

