# Disk Image Filesystem for Commander

A small, cross-platform [Commander](https://enver.bisevac.com/commander) protocol-v1
plugin that lets you browse disk images and foreign filesystems as a read-only pane —
ISO, IMG/DD, FAT, NTFS, ext, HFS, VHD/VHDX, VMDK, WIM, squashfs, and more — by driving
the 7-Zip command-line tool.

## Requirements

A 7-Zip CLI on your `PATH`: `7z`, `7zz`, or `7za`. The plugin probes for each in turn.

- macOS: `brew install sevenzip` (provides `7zz`).
- Linux: `apt install p7zip-full` / `dnf install p7zip` (provides `7z`/`7za`).
- Windows: install [7-Zip](https://www.7-zip.org/) and ensure `7z.exe` is on `PATH`.

When the tool is missing the plugin returns `{"ok":false,...}` and Commander falls back
gracefully.

## Install

Python 3.9 or newer is recommended (only used to shell out to 7-Zip).

```sh
./install.sh
```

Restart Commander. Select a supported image and choose **Browse as folder** from the
entry menu; the pane opens the image under the `diskimg://` scheme. It is read-only:
files can be previewed and copied out, but the image is never modified.

To install manually, copy this directory to Commander's user plugin folder:

- macOS: `~/Library/Application Support/Commander/plugins/diskimage-fs`
- Linux: `${XDG_DATA_HOME:-~/.local/share}/commander/plugins/diskimage-fs`
- Windows: `%APPDATA%\Commander\plugins\diskimage-fs`

## Test and develop

Run the fs methods directly:

```sh
python3 diskimagefs.py fs.list '{"uri":"diskimg:///<percent-encoded-image-path>/"}'
python3 diskimagefs.py fs.read '{"uri":"diskimg:///<percent-encoded-image-path>/inner/file"}'
```

The program writes exactly one JSON reply to stdout. Diagnostics belong on stderr.

## Protocol

Commander drives a plugin as a one-shot subprocess: `<exec...> <method> <paramsJson>`,
reading one JSON object from stdout. This plugin implements the read-only `fs` capability
(`fs.list`, `fs.read`) for the `diskimg` scheme. The full wire protocol and catalog
schema live in the [Commander documentation](https://enver.bisevac.com/commander).

## Packaging

A marketplace entry points at a zip of `plugin.json` + the executable at its root, plus
the archive's SHA-256 checksum. The [commander-plugins](https://github.com/enverbisevac/commander-plugins)
catalog builds that automatically from the pinned submodule.

## License

MIT. 7-Zip itself is distributed separately under its own license.
