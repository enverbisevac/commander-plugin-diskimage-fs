#!/bin/sh
set -eu

case "$(uname -s)" in
  Darwin) destination="$HOME/Library/Application Support/Commander/plugins/diskimage-fs" ;;
  Linux) destination="${XDG_DATA_HOME:-$HOME/.local/share}/commander/plugins/diskimage-fs" ;;
  *) echo "On Windows, copy this folder to %APPDATA%\\Commander\\plugins\\diskimage-fs" >&2; exit 1 ;;
esac

mkdir -p "$destination"
cp "$(dirname "$0")/plugin.json" "$(dirname "$0")/diskimagefs.py" "$destination/"
echo "Installed diskimage-fs in $destination"
