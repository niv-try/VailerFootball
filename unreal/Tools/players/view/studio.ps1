# Offscreen, below normal priority, one launch. Shots go to Review\look\<Tag>-<rec>-<view>.png
param([string]$Tag,[string]$Views='tv,tvzoom,coach,face,afro,body,keeper,goal,grass,line,boards,score,sky',[string]$Recs='day,night',[int]$Prof=0,[string]$Extra='',[string[]]$Pre=@(),[int]$Max=560,[switch]$Packed,[string]$PackRoot='C:\Users\liamm\Documents\Unreal Projects\VailerMatch\Saved\Packed\Windows')
$root='C:\Users\liamm\Documents\Unreal Projects'; $proj="$root\VailerMatch"; $S="$proj\Saved\Review\players\work"
$game="$root\VailerTrial\VailerFootball\VailerFootball.exe"; $out="$proj\Saved\Review\players\work"; New-Item -ItemType Directory -Force $out | Out-Null; $start=Get-Date
$rl=($Recs.Split(',') | % { "$proj\Tools\$_.rec" }) -join ','; $q=($Pre | % { '"'+$_+'"' }) -join ' '
if(-not $Prof -and -not $env:NOCAP){$q="`"t.MaxFPS 24`" $q"} # pictures need no speed: leave the graphics card to whoever uses the computer
. "$PSScriptRoot\..\room.ps1"; if(-not (Wait-Room $(if($env:NEED){[double]$env:NEED}elseif($env:LITE -and $env:FEW){4}else{5}))){return}; $start=Get-Date; $env:ELECTRON_RUN_AS_NODE='1'
$n=Start-Process $game -ArgumentList "`"$PSScriptRoot\$(if($env:SCRIPT){$env:SCRIPT}else{'studio.mjs'})`" 39011 `"$rl`" `"$Views`" $Prof $q" -PassThru -WindowStyle Hidden -RedirectStandardOutput "$S\studio.txt" -RedirectStandardError "$S\studio.err"
$env:ELECTRON_RUN_AS_NODE=$null; Start-Sleep 1
$pk="$PackRoot\VailerMatch"; $exe=if($Packed){(Get-ChildItem "$pk\Binaries\Win64" -Filter VailerMatch*.exe | Select-Object -First 1).FullName}else{'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'}; $first=if($Packed){''}else{"`"$proj\$(if($env:LITE){'VailerLite'}else{'VailerMatch'}).uproject`" -game"}
$u=Start-Process $exe -ArgumentList "$first -RenderOffscreen -unattended -nosplash -nosound -windowed -corelimit=$(if($env:CORES){$env:CORES}else{4}) -ForceRes $(if($env:RES){$env:RES}else{'-ResX=1920 -ResY=1080'}) -VFPort=39011 -VFToken=t `"-ini:Engine:[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=80`" -log=studio-$Tag.log $Extra" -PassThru -WindowStyle Hidden
$null=$u.Handle; try{$u.PriorityClass='BelowNormal'}catch{}
[double]$low=99; $g=0; while(-not $u.HasExited -and ((Get-Date)-$start).TotalSeconds -lt $Max){ Start-Sleep -Milliseconds 250; $rm=Get-Room; $low=[Math]::Min($low,$rm); if($env:TRACE){ $u.Refresh(); $w=@(Get-Process ShaderCompileWorker -ea 0); "T $([int]((Get-Date)-$start).TotalSeconds) free $rm mine $([math]::Round($u.PagedMemorySize64/1GB,2)) workers $($w.Count) $([math]::Round((($w|measure PagedMemorySize64 -Sum).Sum)/1GB,2))" }; if($rm -lt 1.3){"memory ran short, stopping my own Unreal"; Stop-Process -Id $u.Id -Force; break}; if($n.HasExited){$g++; if($g -gt 100){break}} }
if(-not $u.HasExited){"stopping hung unreal $($u.Id)"; Stop-Process -Id $u.Id -Force}; if(-not $n.HasExited){Stop-Process -Id $n.Id -Force}
$took="took $([int]((Get-Date)-$start).TotalSeconds)s exit $($u.ExitCode), least memory left $low GB"
$names=@(Get-Content "$S\studio.txt" | ? {$_ -match '^SHOT'} | % { $p=$_.Split(' '); "$($p[1])-$($p[2])" })
$pn=@(Get-ChildItem $(if($Packed){"$pk\Saved\Screenshots\Windows"}else{"$proj\Saved\Screenshots\WindowsEditor"}) -Filter *.png -ea 0 | ? LastWriteTime -ge $start | Sort-Object LastWriteTime,Name)
"shots $($pn.Count) of $($names.Count)"; for($i=0;$i -lt $pn.Count;$i++){ $nm=if($pn.Count -eq $names.Count){$names[$i]}else{"x$i"}; Move-Item $pn[$i].FullName "$out\$Tag-$nm.png" -Force }
foreach($r in $Recs.Split(',')){ $st=@(Get-Content "$S\studio.txt" | ? {$_ -match "^STAT $r "} | % { ($_ -replace '^STAT \S+ ','') | ConvertFrom-Json }); if($st.Count){ "$r fps avg $([math]::Round(($st.fps|measure -Average).Average,1)) min $(($st.fps|measure -Minimum).Minimum) gpu $([math]::Round(($st.gpu|measure -Average).Average,2)) ms $($st[0].w)x$($st[0].h)" } }
$c=@(Get-ChildItem $(if($Packed){"$pk\Saved\Profiling\CSV"}else{"$proj\Saved\Profiling\CSV"}) -Filter *.csv -ea 0 | ? LastWriteTime -ge $start | Sort-Object LastWriteTime); $k=0; foreach($f in $c){ Copy-Item $f.FullName "$S\csv-$Tag-$k.csv" -Force; $k++ }
Get-Content "$S\studio.err" | Select-Object -First 5
Select-String "$(if($Packed){$pk}else{$proj})\Saved\Logs\studio-$Tag.log" -Pattern 'LogVF\w*: (Warning|Error)|Fatal|Failed to compile|Error:' | ? { $_.Line -notmatch 'Callstack|LogOutputDevice' } | Select-Object -First 15 | % { $_.Line.Substring(0,[Math]::Min(260,$_.Line.Length)) }
$took
