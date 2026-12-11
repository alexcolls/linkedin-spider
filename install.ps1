# Install the `linkedin-spider` command on Windows. macOS and Linux: install.sh.
#
#   powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/alexcolls/linkedin-spider/main/install.ps1 | iex"
#
# Run like that, it installs the latest GitHub release. Run as
# .\install.ps1 from a checkout, it installs that checkout.
#
# The command goes into its own isolated environment with uv (installed first
# if it's missing), so it runs from any folder and can be upgraded or removed
# cleanly with: uv tool uninstall linkedin-spider-package

$ErrorActionPreference = "Stop"

# Piped into iex there's no script file, and no checkout to install from
if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot "pyproject.toml"))) {
    $Package = $PSScriptRoot + "[excel]"
    Write-Host "Installing linkedin-spider from $PSScriptRoot" -ForegroundColor Cyan
} else {
    $Tag = (Invoke-RestMethod https://api.github.com/repos/alexcolls/linkedin-spider/releases/latest).tag_name
    $Package = "linkedin-spider-package[excel] @ https://github.com/alexcolls/linkedin-spider/archive/refs/tags/$Tag.zip"
    Write-Host "Installing linkedin-spider $Tag from GitHub" -ForegroundColor Cyan
}

$NewPath = $false
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "Installing uv, which installs and isolates Python tools (https://docs.astral.sh/uv/)" -ForegroundColor Cyan
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
    $env:Path = (Join-Path $HOME ".local\bin") + [IO.Path]::PathSeparator + $env:Path
    $NewPath = $true
}

# Up to 0.3.0 the package was linkedin-tarantula, with the same command: remove it
if (Test-Path (Join-Path (uv tool dir) "linkedin-tarantula")) {
    uv tool uninstall linkedin-tarantula
    Write-Host "Removed the old linkedin-tarantula package" -ForegroundColor Green
}

# uv fetches a suitable Python itself if there's none or it's too old
uv tool install --force --python ">=3.11.5" $Package
if ($LASTEXITCODE -ne 0) { throw "uv couldn't install linkedin-spider (exit code $LASTEXITCODE)" }
Write-Host "Installed the linkedin-spider command" -ForegroundColor Green

if ($NewPath) {
    Write-Warning "uv added its folder to your PATH: open a new terminal before running linkedin-spider."
} elseif (-not (Get-Command linkedin-spider -ErrorAction SilentlyContinue)) {
    Write-Warning "linkedin-spider isn't on your PATH yet. Run 'uv tool update-shell', then open a new terminal."
}

$Chrome = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
) | Where-Object { Test-Path $_ }
if (-not $Chrome -and -not (Get-Command chrome, chromium -ErrorAction SilentlyContinue)) {
    Write-Warning "Google Chrome is needed: https://www.google.com/chrome (or: winget install Google.Chrome)"
}

Write-Host @"

Next steps:
  mkdir ~\job-hunt; cd ~\job-hunt
  linkedin-spider init      # writes config.yaml and your private .env here
  linkedin-spider doctor    # checks Chrome and your credentials
  linkedin-spider           # opens the chat
"@
