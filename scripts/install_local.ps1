# Local setup wrapper for IP-SAKTI Sahayak on Windows PowerShell (Task Su-04).
# Run from the repository root:
#   powershell -ExecutionPolicy Bypass -File scripts/install_local.ps1
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Push-Location $RepoRoot
try {
    python -B scripts/install_local.py @args
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
