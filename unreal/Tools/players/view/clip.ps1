# Renders a recording offline, every picture once, no window: clip.ps1 -Rec file.rec.gz -Out folder [-From ms] [-Only "a-b,c-d"] [-Max seconds]
param([string]$Rec,[string]$Out,[double]$From=0,[string]$Only='',[double]$Blur=0.5,[int]$Max=3600,[string]$Extra='')
$root='C:\Users\liamm\Documents\Unreal Projects'; $proj="$root\VailerMatch"; $S="$proj\Saved\Review\players\work"
$game="$root\VailerTrial\VailerFootball\VailerFootball.exe"; New-Item -ItemType Directory -Force $Out | Out-Null
. "$PSScriptRoot\..\room.ps1"; if(-not (Wait-Room 6)){return}; $start=Get-Date
$env:ELECTRON_RUN_AS_NODE='1'; $env:ONLY=$Only
$n=Start-Process $game -ArgumentList "`"$PSScriptRoot\clip.mjs`" 39012 `"$Rec`"" -PassThru -WindowStyle Hidden -RedirectStandardOutput "$S\clip.txt" -RedirectStandardError "$S\clip.err"
$env:ELECTRON_RUN_AS_NODE=$null; $env:ONLY=$null; Start-Sleep 2
$u=Start-Process 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' -ArgumentList "`"$proj\VailerMatch.uproject`" -game -RenderOffscreen -unattended -nosplash -nosound -windowed -ForceRes -ResX=1920 -ResY=1080 -VFPort=39012 -VFToken=t -VFClip=`"$Out`" -VFClipFrom=$From -VFClipBlur=$Blur -dpcvars=r.PSOPrecache.ProxyCreationWhenPSOReady=0 -log=clip.log $Extra" -PassThru -WindowStyle Hidden
$null=$u.Handle; try{$u.PriorityClass='BelowNormal'}catch{}; "unreal $($u.Id), sender $($n.Id)"
while(-not $u.HasExited -and ((Get-Date)-$start).TotalSeconds -lt $Max){ Start-Sleep 1; if((Get-Room) -lt 1.3){'memory ran short, stopping my own Unreal'; break} }
if(-not $u.HasExited){"stopping my unreal $($u.Id)"; Stop-Process -Id $u.Id -Force}; if(-not $n.HasExited){Stop-Process -Id $n.Id -Force}
Get-Content "$S\clip.txt","$S\clip.err"; "pictures $(@(Get-ChildItem $Out -Filter f*.jpg).Count), took $([int]((Get-Date)-$start).TotalSeconds)s exit $($u.ExitCode)"
Select-String "$proj\Saved\Logs\clip.log" -Pattern 'LogVF\w*: .*(clip|scene|bowl|HEAD)|LogVF\w*: (Warning|Error)|Fatal|Failed to compile|Error:' | Select-Object -First 50 | % { $_.Line.Substring(0,[Math]::Min(230,$_.Line.Length)) }
