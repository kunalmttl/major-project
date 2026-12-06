<#
.SYNOPSIS
    One-command lab execution runner for DDET-MTD + ITECH IT7912P-350-90 PHIL experiments.
.DESCRIPTION
    Safely executes the complete 3-stage hardware workflow using solo-lab unloaded defaults
    (110 V L-N, 5 A protection limit, automatic Virtual RL Load coupling when I_rms < 0.2 A):
      Stage 1: Non-intrusive LAN probe (output stays OFF; aborts safely if unreachable)
      Stage 2: Physical telemetry & L-step DAQ -> data\physical_it7912p_telemetry.csv
      Stage 3: Closed-loop PHIL defense (Normal -> Benign Sag -> Stealth FDIA) -> CSV + plot
#>

param(
    [string]$Ip = "192.168.29.167",
    [int]$Port = 30000,
    [double]$Vrms = 110.0,
    [double]$ILimit = 5.0,
    [int]$DaqSamples = 30,
    [double]$DaqInterval = 0.5,
    [ValidateSet("auto", "always", "never")]
    [string]$VirtualLoad = "auto",
    [ValidateSet("all", "normal", "benign_transient", "attack")]
    [string]$Scenario = "all",
    [switch]$Mock
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$VenvPython = Join-Path $ProjectRoot "DDET-MTD\venv\Scripts\python.exe"

if (Test-Path $VenvPython) {
    $PyExe = $VenvPython
} else {
    Write-Warning "Venv Python not found at $VenvPython; falling back to system 'python'. Run .\scripts\setup_laptop.ps1 first if imports fail."
    $PyExe = "python"
}

function Invoke-Stage {
    param(
        [string]$Label,
        [string[]]$PyArgs
    )
    Write-Host "`n================================================================" -ForegroundColor Cyan
    Write-Host " $Label" -ForegroundColor Cyan
    Write-Host "================================================================" -ForegroundColor Cyan
    & $PyExe @PyArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Stage failed ($Label) with exit code $LASTEXITCODE. Output safely stopped."
    }
}

Write-Host "================================================================" -ForegroundColor Green
Write-Host "   DDET-MTD + ITECH IT7912P-350-90 ONE-COMMAND LAB SUITE        " -ForegroundColor Green
Write-Host "================================================================" -ForegroundColor Green
Write-Host ("Mode: {0} | Target: {1}:{2} | V_LN: {3} V | I_lim: {4} A | VirtualLoad: {5}" -f `
    $(if ($Mock) { "MOCK" } else { "LIVE" }), $Ip, $Port, $Vrms, $ILimit, $VirtualLoad)

if ($Mock) {
    Invoke-Stage -Label "Stage 1/3: Mock LAN Probe" -PyArgs @(
        (Join-Path $ScriptDir "it7912p_lan_probe.py"), "--mock"
    )
    Invoke-Stage -Label "Stage 2/3: Mock Telemetry DAQ" -PyArgs @(
        (Join-Path $ScriptDir "it7900p_daq.py"), "--mock", "--samples", "6"
    )
    Invoke-Stage -Label "Stage 3/3: Closed-Loop PHIL Verification (Mock)" -PyArgs @(
        (Join-Path $ScriptDir "phil_closed_loop.py"),
        "--mode", "mock",
        "--v-rms", "$Vrms",
        "--i-limit", "$ILimit",
        "--virtual-load", $VirtualLoad,
        "--scenario", $Scenario
    )
} else {
    Invoke-Stage -Label "Stage 1/3: IT7912P LAN Safety Probe (Output stays OFF)" -PyArgs @(
        (Join-Path $ScriptDir "it7912p_lan_probe.py"),
        "--ip", $Ip,
        "--port", "$Port"
    )
    Invoke-Stage -Label "Stage 2/3: Physical Hardware Telemetry + L-Step DAQ" -PyArgs @(
        (Join-Path $ScriptDir "acquire_physical_telemetry.py"),
        "--ip", $Ip,
        "--port", "$Port",
        "--v-rms", "$Vrms",
        "--i-limit", "$ILimit",
        "--samples", "$DaqSamples",
        "--interval", "$DaqInterval",
        "--virtual-load", $VirtualLoad
    )
    Invoke-Stage -Label "Stage 3/3: Closed-Loop Live PHIL Experiment (Normal / Benign Sag / Stealth FDIA)" -PyArgs @(
        (Join-Path $ScriptDir "phil_closed_loop.py"),
        "--mode", "live",
        "--ip", $Ip,
        "--port", "$Port",
        "--v-rms", "$Vrms",
        "--i-limit", "$ILimit",
        "--virtual-load", $VirtualLoad,
        "--scenario", $Scenario
    )
}

Write-Host "`n================================================================" -ForegroundColor Green
Write-Host " LAB SUITE COMPLETE!" -ForegroundColor Green
Write-Host "================================================================" -ForegroundColor Green
if (-not $Mock) {
    Write-Host "Physical DAQ CSV  : $(Join-Path $ProjectRoot 'data\physical_it7912p_telemetry.csv')"
}
Write-Host "Closed-Loop CSV   : $(Join-Path $ProjectRoot 'data\phil_closed_loop_log.csv')"
Write-Host "Verification Plot : $(Join-Path $ProjectRoot 'figures\phil_closed_loop_demo.png')"
