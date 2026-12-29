# Proof that a pack stands on its own: starts <Root>\VailerMatch.exe (the starter, as the game does) offscreen, plays match - room - match from room.rec (cycle.mjs, level 3, once)
# and lists where the loaded Microsoft runtime comes from. Nothing visible.
param([string]$Root=(Join-Path $PSScriptRoot '..\..\Saved\package-check'),[string]$Tag='proof',[int]$Max=150)
$Root=(Resolve-Path $Root).Path; $v=(Resolve-Path "$PSScriptRoot\..\..").Path; $o="$v\Saved\Review\realgame\$Tag"; New-Item -ItemType Directory -Force $o | Out-Null
. "$PSScriptRoot\busy.ps1"; if($b=Get-Busy){ "a game runs: $b"; return }; . "$PSScriptRoot\..\players\room.ps1"; if(-not (Wait-Room 5)){ return }
$t=Get-Date; $env:ELECTRON_RUN_AS_NODE='1'; $env:LEVELS='3'; $env:CYCLES='1'
$n=Start-Process 'C:\Users\liamm\Documents\Unreal Projects\VailerTrial\VailerFootball\VailerFootball.exe' -ArgumentList "`"$v\Tools\players\view\cycle.mjs`" 39011 `"$v\Tools\room.rec`"" -PassThru -WindowStyle Hidden -RedirectStandardOutput "$o\node.txt" -RedirectStandardError "$o\node.err"
$env:ELECTRON_RUN_AS_NODE=$null; Start-Sleep 1
$s=Start-Process "$Root\VailerMatch.exe" -ArgumentList "-RenderOffscreen -unattended -nosplash -nosound -windowed -ForceRes -ResX=1920 -ResY=1080 -VFPort=39011 -VFToken=t -log=$Tag.log" -PassThru -WindowStyle Hidden; $null=$s.Handle
$mods=@{}; $mem=0
while(-not $s.HasExited -and ((Get-Date)-$t).TotalSeconds -lt $Max){ Start-Sleep -Milliseconds 700; foreach($p in @(Get-Process VailerMatch -EA SilentlyContinue | ? { $_.Path -like "$Root\VailerMatch\*" })){ try{ $p.PriorityClass='BelowNormal' }catch{}; foreach($m in $p.Modules){ $mods[$m.FileName]=$m.FileVersionInfo.FileVersion } }; if($n.HasExited -and ((Get-Date)-$t).TotalSeconds -gt 100){ break } }
if(-not $s.HasExited){ 'did not end by itself, stopping my own'; Get-Process VailerMatch -EA SilentlyContinue | ? { $_.Path -like "$Root\*" } | Stop-Process -Force }else{ "starter ended by itself, exit $($s.ExitCode)" }
if(-not $n.HasExited){ Stop-Process -Id $n.Id -Force }
"took $([int]((Get-Date)-$t).TotalSeconds) s, modules seen: $($mods.Count)"; 'runtime:'; $mods.Keys | ? { $_ -match '\\(msvcp|vcruntime|concrt|vccorlib)\d+' } | Sort-Object | % { "  $_  $($mods[$_])" }
'other modules from the pack:'; $mods.Keys | ? { $_ -like "$Root*" -and $_ -notmatch '\\(msvcp|vcruntime)\d+' } | Sort-Object | % { "  $($_.Substring($Root.Length+1))" }
"runtime from elsewhere: $(@($mods.Keys | ? { $_ -match '\\(msvcp|vcruntime|concrt|vccorlib)\d+' -and $_ -notlike "$Root*" }).Count)"
'node:'; Get-Content "$o\node.txt","$o\node.err" | ? { $_ -notmatch '^ST ' }; $l="$Root\VailerMatch\Saved\Logs\$Tag.log"; Copy-Item $l $o -Force
'log, suspicious lines:'; Select-String $l -Pattern 'delay|\.dll|Fatal|Error:|LogVF\w*: Warning|Missing|Failed to' | Select-Object -First 25 | % { $_.Line.Substring(0,[Math]::Min(230,$_.Line.Length)) }
Get-ChildItem "$Root\VailerMatch\Saved\Screenshots\Windows" -Filter *.png -EA SilentlyContinue | Sort-Object LastWriteTime | % { Copy-Item $_.FullName $o -Force; "picture $o\$($_.Name)" }
