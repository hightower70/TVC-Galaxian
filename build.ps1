# Build: sprite data, assemble, wrap into a TVC .CAS file.
# Usage: .\build.ps1            normal game
#        .\build.ps1 -AutoPlay  the computer plays (for tests without a joystick)
#        .\build.ps1 -Timing    border colours show the time of drawing and logic
param([switch]$AutoPlay, [switch]$Timing)
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

& python tools\mksprites.py
if ($LASTEXITCODE -ne 0) { throw "mksprites failed" }

$defs = @()
if ($AutoPlay) { $defs += "-DAUTOPLAY=1" }
if ($Timing)   { $defs += "-DDEBUG_TIMING=1" }

& .\sjasmplus.exe -Wno-rdlow --nologo --raw=galaxian.bin --syntax=abf --lst=galaxian.lst --lstlab --sym=galaxian.sym @defs galaxian.a80
if ($LASTEXITCODE -ne 0) { throw "sjasmplus failed" }

if (Test-Path galaxian.cas) { Remove-Item galaxian.cas }
& .\TVCTape.exe galaxian.bin galaxian.cas -a 1 | Out-Null
if (-not (Test-Path galaxian.cas)) { throw "TVCTape failed" }
Write-Host "OK -> galaxian.cas"
