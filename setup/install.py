"""Install what setup/check.py reports missing. Skips everything already installed.

usage:
  python setup/install.py                 # dry run: prints what it WOULD install, changes nothing
  python setup/install.py --yes           # install the missing pieces
  python setup/install.py --yes --fonts bengali,devanagari,arabic   # + caption fonts for those scripts (Google Fonts, OFL)
  python setup/install.py --yes --model small                       # + pre-download a Whisper model (small/medium/large-v3)

Agents: show the user the dry-run list and get their OK before running with --yes (it installs system software).
Windows uses winget, macOS uses Homebrew, Linux uses apt / dnf / pacman (asks for sudo).
"""
import os
import platform
import shutil
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import check as checker  # noqa: E402

OS = platform.system()
FONTS = {   # Google Fonts repository, SIL Open Font License
    "bengali": [("HindSiliguri-Medium.ttf", "ofl/hindsiliguri/HindSiliguri-Medium.ttf"),
                ("HindSiliguri-SemiBold.ttf", "ofl/hindsiliguri/HindSiliguri-SemiBold.ttf"),
                ("HindSiliguri-Bold.ttf", "ofl/hindsiliguri/HindSiliguri-Bold.ttf"),
                ("OFL-HindSiliguri.txt", "ofl/hindsiliguri/OFL.txt")],
    "devanagari": [("Hind-SemiBold.ttf", "ofl/hind/Hind-SemiBold.ttf"), ("Hind-Bold.ttf", "ofl/hind/Hind-Bold.ttf"),
                   ("OFL-Hind.txt", "ofl/hind/OFL.txt")],
    "arabic": [("Cairo-Variable.ttf", "ofl/cairo/Cairo%5Bslnt,wght%5D.ttf"), ("OFL-Cairo.txt", "ofl/cairo/OFL.txt")],
}


def linux_pm():
    for pm, inst in (("apt-get", ["sudo", "apt-get", "install", "-y"]), ("dnf", ["sudo", "dnf", "install", "-y"]),
                     ("pacman", ["sudo", "pacman", "-S", "--noconfirm"]), ("zypper", ["sudo", "zypper", "install", "-y"])):
        if shutil.which(pm):
            return pm, inst
    return None, None


def system_cmd(name):
    if OS == "Windows":
        if not shutil.which("winget"):
            return None
        pkg = {"ffmpeg": "Gyan.FFmpeg", "node": "OpenJS.NodeJS.LTS"}[name]
        return ["winget", "install", "-e", "--id", pkg, "--accept-source-agreements", "--accept-package-agreements"]
    if OS == "Darwin":
        if not shutil.which("brew"):
            return None
        return ["brew", "install", {"ffmpeg": "ffmpeg", "node": "node"}[name]]
    pm, inst = linux_pm()
    if not pm:
        return None
    pkgs = {"ffmpeg": ["ffmpeg"], "node": ["nodejs", "npm"]}[name]
    if pm == "apt-get":
        return ["sh", "-c", "sudo apt-get update && " + " ".join(inst + pkgs)]
    return inst + pkgs


def plan(rows, fonts, model):
    miss = {r["name"] for r in rows if not r["ok"]}
    steps = []
    if "ffmpeg" in miss or "ffprobe" in miss or "ffmpeg libass (captions)" in miss:
        c = system_cmd("ffmpeg")
        steps.append(("FFmpeg", c) if c else ("FFmpeg", None))
    if "node" in miss or "npm / npx" in miss:
        c = system_cmd("node")
        steps.append(("Node.js LTS", c) if c else ("Node.js LTS", None))
    pip_missing = [r for r in rows if r["name"].startswith("python: ") and not r["ok"]]
    if pip_missing:
        steps.append(("Python packages (" + ", ".join(r["name"][8:] for r in pip_missing) + ")",
                      [sys.executable, "-m", "pip", "install", "-r", os.path.join(HERE, "requirements.txt")]))
    steps.append(("HyperFrames (npm cache)", ["npx", "-y", "hyperframes@latest", "--version"]))
    if "remotion (template deps)" in miss:
        steps.append(("Remotion template dependencies", ["npm", "install", "--no-audit", "--no-fund", "--prefix",
                                                          os.path.join(ROOT, "templates", "remotion")]))
    for f in fonts:
        if f in FONTS:
            steps.append((f"caption fonts: {f}", ("fonts", f)))
    if model:
        steps.append((f"Whisper model '{model}'", [sys.executable, "-c", f"from faster_whisper import WhisperModel; WhisperModel('{model}', device='cpu', compute_type='int8')"]))
    return steps


def get_fonts(which):
    d = os.path.join(ROOT, "assets", "fonts", "extra"); os.makedirs(d, exist_ok=True)
    for name, path in FONTS[which]:
        dst = os.path.join(d, name)
        if os.path.exists(dst):
            continue
        urllib.request.urlretrieve("https://github.com/google/fonts/raw/main/" + path, dst)
        print("   font:", name)


def refresh_path():
    """Windows: re-read PATH from the registry so programs winget just installed are found by the check below."""
    if OS != "Windows":
        return
    try:
        import winreg
        parts = []
        for root, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                          (winreg.HKEY_CURRENT_USER, "Environment")):
            with winreg.OpenKey(root, key) as k:
                parts.append(os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]))
        os.environ["PATH"] = os.pathsep.join(parts + [os.environ.get("PATH", "")])
    except Exception:
        pass


def run(cmd):
    if cmd and cmd[0] in ("npx", "npm"):
        cmd = [shutil.which(cmd[0]) or cmd[0]] + cmd[1:]
    print("   $", " ".join(cmd), flush=True)
    return subprocess.run(cmd).returncode


def main():
    a = sys.argv[1:]
    fonts = a[a.index("--fonts") + 1].split(",") if "--fonts" in a else []
    model = a[a.index("--model") + 1] if "--model" in a else None
    rows = checker.check()
    steps = plan(rows, fonts, model)
    print(f"{OS}: {len(steps)} step(s)")
    for name, cmd in steps:
        how = "MANUAL: see README 'Manual install'" if cmd is None else ("download from github.com/google/fonts" if isinstance(cmd, tuple) else " ".join(cmd))
        print(f" - {name}: {how}")
    if "--yes" not in a:
        print("\ndry run. Re-run with --yes to install.")
        return
    failed = []
    for name, cmd in steps:
        print(f"\n== {name}")
        if cmd is None:
            failed.append(name); continue
        try:
            rc = get_fonts(cmd[1]) or 0 if isinstance(cmd, tuple) else run(cmd)
        except Exception as e:
            print("   !!", e); rc = 1
        if rc:
            failed.append(name)
        refresh_path()                            # e.g. Node.js just installed -> npx is found by the next step
    refresh_path()
    print("\nnew terminal may be needed for PATH changes (Windows: open a new shell).")
    subprocess.run([sys.executable, os.path.join(HERE, "check.py")])
    if failed:
        print("could not install:", ", ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
