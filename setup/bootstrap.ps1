# One-step install on Windows, from nothing: Git and Python (if missing), the skill itself, then every tool it needs.
# Works without cloning anything first, so an AI agent (or you) can run it from a fresh computer:
#
#   irm https://raw.githubusercontent.com/NeoTechify/video-editing-skill/main/setup/bootstrap.ps1 | iex
#       -> dry run: installs Git / Python / the skill if missing, then LISTS the tools it would install
#   $env:NEO_YES=1; irm https://raw.githubusercontent.com/NeoTechify/video-editing-skill/main/setup/bootstrap.ps1 | iex
#       -> the same, and installs the tools too (FFmpeg, Node.js, Python packages, HyperFrames, Remotion)
#
# Where the skill goes (NEO_SCOPE):
#   global (default)  %USERPROFILE%\.gemini\config\skills\neotechify-video-editor  -> Antigravity, every project
#   workspace         <current folder>\.agents\skills\neotechify-video-editor       -> Antigravity, this project only
#   claude            %USERPROFILE%\.claude\skills\neotechify-video-editor          -> Claude Code
#   or NEO_TARGET=<any folder>
# Running it again updates the skill (git pull). Your preferences and learned styles (user\) are never touched.
# (Settings come from environment variables, and everything runs inside one function that ends with `return`,
#  never `exit`: piped through `iex`, an exit would close the agent's terminal.)

function Refresh-Path {   # pick up programs installed a moment ago, without opening a new window
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}
function Has-Winget { return [bool](Get-Command winget -ErrorAction SilentlyContinue) }
function Winget-Install($id, $name) {
    if (-not (Has-Winget)) {
        Write-Host "!! winget is missing, so $name cannot be installed automatically."
        Write-Host "   Install 'App Installer' from the Microsoft Store (it adds winget), or install $name by hand, then run this again."
        return $false
    }
    Write-Host "Installing $name (Windows may ask for permission: click Yes)..."
    winget install -e --id $id --accept-source-agreements --accept-package-agreements --silent | Out-Host
    Refresh-Path
    return $true
}
function Find-Python {   # a real Python 3.9+, not the Microsoft Store shortcut that only opens the Store
    foreach ($c in @("python", "py")) {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        if (-not $cmd -or $cmd.Source -like "*WindowsApps*") { continue }
        try {
            $ok = & $c -c "import sys; print(sys.version_info >= (3, 9))" 2>$null
            if ($ok -eq "True") { return $c }
        } catch { }
    }
    return $null
}

function Install-NeoTechifyVideoEditor {
    $Repo = "https://github.com/NeoTechify/video-editing-skill"
    $Yes = ($env:NEO_YES -eq "1")
    $Scope = $(if ($env:NEO_SCOPE) { $env:NEO_SCOPE } else { "global" })
    $Target = $env:NEO_TARGET

    Write-Host "== 1/4 Git"
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { $null = Winget-Install "Git.Git" "Git" }
    $hasGit = [bool](Get-Command git -ErrorAction SilentlyContinue)
    Write-Host ($(if ($hasGit) { "   ok" } else { "   not available: the skill will be downloaded as a ZIP instead (updates then need this script again)" }))

    Write-Host "== 2/4 Python 3.9+"
    $py = Find-Python
    if (-not $py) { if (-not (Winget-Install "Python.Python.3.12" "Python 3.12")) { return }; $py = Find-Python }
    if (-not $py) {
        Write-Host "!! Python was installed but is not visible yet. Close this window (or restart Antigravity) and run this script again."
        return
    }
    Write-Host "   ok ($py)"

    Write-Host "== 3/4 The skill"
    if (-not $Target) {
        switch ($Scope) {
            "workspace" { $Target = Join-Path (Get-Location) ".agents\skills\neotechify-video-editor" }
            "claude"    { $Target = Join-Path $env:USERPROFILE ".claude\skills\neotechify-video-editor" }
            default     { $Target = Join-Path $env:USERPROFILE ".gemini\config\skills\neotechify-video-editor" }
        }
    }
    if (Test-Path (Join-Path $Target ".git")) {
        Write-Host "   already installed in $Target - updating"
        git -C $Target pull --ff-only
    } elseif (Test-Path (Join-Path $Target "SKILL.md")) {
        Write-Host "   already installed in $Target (ZIP copy) - keeping it"
    } else {
        New-Item -ItemType Directory -Force -Path (Split-Path $Target) | Out-Null
        if ($hasGit) {
            git clone $Repo $Target
        } else {
            $zip = Join-Path $env:TEMP "neotechify-video-editor.zip"
            Invoke-WebRequest "$Repo/archive/refs/heads/main.zip" -OutFile $zip
            $tmp = Join-Path $env:TEMP "neotechify-video-editor-unzip"
            if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
            Expand-Archive $zip -DestinationPath $tmp
            Move-Item (Join-Path $tmp "video-editing-skill-main") $Target
        }
    }
    Write-Host "   skill folder: $Target"

    Write-Host "== 4/4 Tools (FFmpeg, Node.js, Python packages, HyperFrames, Remotion)"
    $installArgs = @((Join-Path $Target "setup\install.py"))
    if ($Yes) { $installArgs += "--yes" }
    & $py @installArgs
    if (-not $Yes) {
        Write-Host ""
        Write-Host "Dry run for the tools above. To install them: run this again with NEO_YES=1"
        Write-Host "  (or: $py `"$Target\setup\install.py`" --yes)"
    }
    Write-Host ""
    Write-Host "Done. Start a NEW conversation in Antigravity so it sees the skill, then ask:"
    Write-Host "  Use the neotechify-video-editor skill to edit the video in <your project folder>"
}
Install-NeoTechifyVideoEditor
