# Builds the match renderer: C++ first, then the assets. -Materials rebuilds only the materials
param([string]$UE = 'C:\Program Files\Epic Games\UE_5.8', [switch]$Materials, [switch]$CodeOnly)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\players\room.ps1"; Lock-Room
$proj = (Resolve-Path "$PSScriptRoot\..\VailerMatch.uproject").Path
New-Item -ItemType Directory -Force "$PSScriptRoot\..\Saved" | Out-Null
# UnrealBuildTool insists on a .NET Framework SDK for the engine's SwarmInterface module, which the installed engine ships precompiled,
# so nothing from that SDK is used. When none is installed, answer the check from Epic's AutoSDK lookup, for this process only.
$net = 'Microsoft\Microsoft SDKs\NETFXSDK'
if (-not $env:UE_SDKS_ROOT -and -not (Test-Path "HKLM:\SOFTWARE\WOW6432Node\$net") -and -not (Test-Path "HKLM:\SOFTWARE\$net")) {
  $sdk = "$PSScriptRoot\..\Intermediate\AutoSDK"
  $um = "$sdk\HostWin64\Win64\Windows Kits\NETFXSDK\4.6.2\Include\um"
  New-Item -ItemType Directory -Force $um, "$um\..\..\Lib\um\x64" | Out-Null
  Set-Content "$um\mscoree.h" '#error Placeholder made by Tools/build.ps1, not the real .NET Framework SDK'
  $env:UE_SDKS_ROOT = (Resolve-Path $sdk).Path
}
if (-not $Materials) {
  & "$UE\Engine\Build\BatchFiles\Build.bat" VailerMatchEditor Win64 Development "-Project=$proj" -WaitMutex
  if ($LASTEXITCODE) { throw "build failed: $LASTEXITCODE" }
}
if ($sdk) { $env:UE_SDKS_ROOT = $null } # the editor must not see the placeholder
if (-not $CodeOnly) {
  $extra = if ($Materials) { '-VFMaterialsOnly' } else { '' }
  & "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $proj -run=pythonscript "-script=$PSScriptRoot\setup.py" -unattended -nosplash -stdout -FullStdOutLogOutput -AllowCommandletRendering $extra | Tee-Object "$PSScriptRoot\..\Saved\setup.log" | Select-String 'VF |Error|Traceback'
}
