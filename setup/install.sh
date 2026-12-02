#!/usr/bin/env sh
# macOS / Linux bootstrap: makes sure Python 3 exists, then runs the cross-platform installer.
# usage (from the repo folder):  sh setup/install.sh [--yes]
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 not found. Installing..."
  if [ "$(uname)" = "Darwin" ]; then
    command -v brew >/dev/null 2>&1 || { echo "Install Homebrew first: https://brew.sh"; exit 1; }
    brew install python
  elif command -v apt-get >/dev/null 2>&1; then sudo apt-get update && sudo apt-get install -y python3 python3-pip
  elif command -v dnf >/dev/null 2>&1; then sudo dnf install -y python3 python3-pip
  elif command -v pacman >/dev/null 2>&1; then sudo pacman -S --noconfirm python python-pip
  else echo "Please install Python 3.9+ and run again."; exit 1; fi
fi
python3 "$DIR/install.py" "$@"
