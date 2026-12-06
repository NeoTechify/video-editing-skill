#!/usr/bin/env sh
# One-step install on macOS / Linux, from nothing: Git and Python (if missing), the skill itself, then every tool.
#
#   curl -fsSL https://raw.githubusercontent.com/NeoTechify/video-editing-skill/main/setup/bootstrap.sh | sh
#       -> dry run: installs Git / Python / the skill if missing, then LISTS the tools it would install
#   curl -fsSL https://raw.githubusercontent.com/NeoTechify/video-editing-skill/main/setup/bootstrap.sh | NEO_YES=1 sh
#       -> the same, and installs the tools too
#
# NEO_SCOPE=global (default: ~/.gemini/config/skills/neotechify-video-editor, Antigravity, every project)
#          =workspace (./.agents/skills/neotechify-video-editor)  =claude (~/.claude/skills/neotechify-video-editor)
# or NEO_TARGET=<any folder>. Running it again updates the skill; your user/ folder is never touched.
set -e
REPO="https://github.com/NeoTechify/video-editing-skill"
SCOPE="${NEO_SCOPE:-global}"
OS="$(uname)"

pm_install() {   # pm_install <apt/dnf/pacman package names...>
  if [ "$OS" = "Darwin" ]; then
    command -v brew >/dev/null 2>&1 || { echo "!! Homebrew is needed first: https://brew.sh"; exit 1; }
    brew install "$@"
  elif command -v apt-get >/dev/null 2>&1; then sudo apt-get update && sudo apt-get install -y "$@"
  elif command -v dnf >/dev/null 2>&1; then sudo dnf install -y "$@"
  elif command -v pacman >/dev/null 2>&1; then sudo pacman -S --noconfirm "$@"
  else echo "!! Please install $* yourself and run this again."; exit 1; fi
}

echo "== 1/4 Git"
if ! command -v git >/dev/null 2>&1; then
  if [ "$OS" = "Darwin" ]; then xcode-select --install 2>/dev/null || true; echo "Finish the Apple installer, then run this again."; exit 1; fi
  pm_install git
fi
echo "   ok"

echo "== 2/4 Python 3.9+"
if ! command -v python3 >/dev/null 2>&1 || ! python3 -c "import sys; sys.exit(sys.version_info < (3, 9))"; then
  if [ "$OS" = "Darwin" ]; then pm_install python; else pm_install python3 python3-pip; fi
fi
echo "   ok ($(python3 --version))"

echo "== 3/4 The skill"
if [ -z "$NEO_TARGET" ]; then
  case "$SCOPE" in
    workspace) NEO_TARGET="$(pwd)/.agents/skills/neotechify-video-editor" ;;
    claude)    NEO_TARGET="$HOME/.claude/skills/neotechify-video-editor" ;;
    *)         NEO_TARGET="$HOME/.gemini/config/skills/neotechify-video-editor" ;;
  esac
fi
if [ -d "$NEO_TARGET/.git" ]; then
  echo "   already installed in $NEO_TARGET - updating"; git -C "$NEO_TARGET" pull --ff-only
else
  mkdir -p "$(dirname "$NEO_TARGET")"; git clone "$REPO" "$NEO_TARGET"
fi
echo "   skill folder: $NEO_TARGET"

echo "== 4/4 Tools (FFmpeg, Node.js, Python packages, HyperFrames, Remotion)"
if [ "$NEO_YES" = "1" ]; then python3 "$NEO_TARGET/setup/install.py" --yes
else
  python3 "$NEO_TARGET/setup/install.py"
  echo; echo "Dry run for the tools above. To install them: run this again with NEO_YES=1"
fi
echo; echo "Done. Start a NEW conversation in Antigravity so it sees the skill, then ask:"
echo "  Use the neotechify-video-editor skill to edit the video in <your project folder>"
