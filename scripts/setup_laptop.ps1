<#
.SYNOPSIS
    One-click environment setup script when copying the DDET-MTD project to a new Windows laptop.
.DESCRIPTION
    Creates a fresh Python virtual environment in .\DDET-MTD\venv, installs requirements.txt,
    runs offline sanity checks, and prints exact LAN Ethernet setup instructions for IT7912P-350-90.
#>

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$VenvDir = Join-Path $ProjectRoot "DDET-MTD\venv"
$ReqFile = Join-Path $ProjectRoot "requirements.txt"

Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "   DDET-MTD + IT7912P PHIL Laptop Migration Setup               " -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "Project Root : $ProjectRoot"

# 1. Locate Python 3.10+
$PyCmd = $null
foreach ($cand in @("py -3.10", "py -3", "python")) {
    try {
        $ver = Invoke-Expression "$cand --version" 2>$null
        if ($LASTEXITCODE -eq 0 -and $ver -match "Python 3\.") {
            $PyCmd = $cand
            Write-Host "Found Python  : $ver (via '$cand')" -ForegroundColor Green
            break
        }
    } catch {}
}

if (-not $PyCmd) {
    Write-Error "Python 3.10+ not found on PATH. Install Python 3.10 or 3.11 from python.org and re-run."
}

# 2. Rebuild venv cleanly (copied Windows venvs break hardcoded python.exe paths)
if (Test-Path $VenvDir) {
    $VenvPython = Join-Path $VenvDir "Scripts\python.exe"
    $Working = $false
    if (Test-Path $VenvPython) {
        try {
            & $VenvPython -c "import torch, cvxpy, pypower, pyvisa" 2>$null
            if ($LASTEXITCODE -eq 0) { $Working = $true }
        } catch {}
    }
    if ($Working) {
        Write-Host "Existing venv at $VenvDir is already working on this machine." -ForegroundColor Green
    } else {
        $BackupDir = "$VenvDir`_old_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        Write-Host "Copied venv is tied to old path; moving to $BackupDir and creating fresh venv..." -ForegroundColor Yellow
        Move-Item -Path $VenvDir -Destination $BackupDir
        Invoke-Expression "$PyCmd -m venv `"$VenvDir`""
    }
} else {
    Write-Host "Creating fresh Python venv at $VenvDir..." -ForegroundColor Cyan
    Invoke-Expression "$PyCmd -m venv `"$VenvDir`""
}

$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

# 3. Install dependencies
Write-Host "`nInstalling dependencies from requirements.txt..." -ForegroundColor Cyan
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r $ReqFile

# 4. Run quick smoke verification
Write-Host "`nRunning offline smoke test (Solvers + PyTorch + PyPower + Mock PHIL Probe)..." -ForegroundColor Cyan
& $VenvPython -c "import torch, cvxpy as cp, pypower, pyvisa; print('Solvers:', cp.installed_solvers())"
& $VenvPython (Join-Path $ProjectRoot "scripts\it7912p_lan_probe.py") --mock

Write-Host "`n================================================================" -ForegroundColor Green
Write-Host " SETUP COMPLETE! Next steps in the lab on this laptop:" -ForegroundColor Green
Write-Host "================================================================" -ForegroundColor Green
Write-Host "1. Plug Ethernet cable from this laptop -> rear LAN port on IT7912P."
Write-Host "2. Set Ethernet adapter IPv4 to static IP: 192.168.29.10, Subnet: 255.255.255.0"
Write-Host "   (IT7912P is configured at 192.168.29.167, Socket Port 30000)."
Write-Host "3. Probe hardware safely (output stays OFF):"
Write-Host "   & `"$VenvPython`" `"$(Join-Path $ProjectRoot 'scripts\it7912p_lan_probe.py')`""
Write-Host "4. Run End-to-End Closed-Loop PHIL (confirm 3-phase load first!):"
Write-Host "   & `"$VenvPython`" `"$(Join-Path $ProjectRoot 'scripts\phil_closed_loop.py')`" --mode live --scenario all"
