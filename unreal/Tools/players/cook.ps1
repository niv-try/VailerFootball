# Cooks the whole game for Windows and packs it, without a window and at low priority, then adds up the size. Nothing is installed.
param([int]$Max=3000,[string]$Out='C:\Users\liamm\Documents\Unreal Projects\VailerMatch\Saved\Packed')
$proj=(Resolve-Path "$PSScriptRoot\..\..").Path; $t=Get-Date; $log="$proj\Saved\Logs\cook-players.txt"
(Get-Process -Id $PID).PriorityClass='BelowNormal'
# the same answer to the .NET Framework check as in Tools\build.ps1, for this process only
if(-not $env:UE_SDKS_ROOT){ $sdk="$proj\Intermediate\AutoSDK"; if(Test-Path $sdk){ $env:UE_SDKS_ROOT=(Resolve-Path $sdk).Path } }
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat' VailerMatch Win64 Development "-Project=$proj\VailerMatch.uproject" -WaitMutex | Select-String 'error|Result|Total execution' | Select-Object -First 12 | % { "$_".Substring(0,[Math]::Min(260,"$_".Length)) }
$env:UE_SDKS_ROOT=$null
$u=Start-Process 'cmd.exe' -ArgumentList "/c `"`"C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat`" BuildCookRun -project=`"$proj\VailerMatch.uproject`" -noP4 -unattended -utf8output -nocompileeditor -skipbuildeditor -platform=Win64 -clientconfig=Development -skipbuild -cook -iterate -stage -pak -iostore -compressed -stagingdirectory=`"$Out`" -NoDebugInfo -additionalcookeroptions=`"-ini:Engine:[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=70`" > `"$log`" 2>&1`"" -PassThru -WindowStyle Hidden
$null=$u.Handle; try{$u.PriorityClass='BelowNormal'}catch{}
if(-not $u.WaitForExit($Max*1000)){"still running after $Max s, stopping my cook"; taskkill /PID $u.Id /T /F | Out-Null}
"took $([int]((Get-Date)-$t).TotalSeconds)s exit $($u.ExitCode)"
Select-String $log -Pattern 'Error:|ERROR|BUILD SUCCESSFUL|BUILD FAILED|Warning/Error Summary' | Select-Object -First 25 | % { $_.Line.Substring(0,[Math]::Min(260,$_.Line.Length)) }
if($u.ExitCode -eq 0){ & "$proj\Tools\runtime.ps1" "$Out\Windows" }
if(Test-Path $Out){ "packed: {0:N0} MB" -f ((Get-ChildItem $Out -Recurse -File | Measure-Object Length -Sum).Sum/1MB); Get-ChildItem $Out -Recurse -File | Sort-Object Length -Descending | Select-Object -First 8 | % { "{0,8:N1} MB {1}" -f ($_.Length/1MB),$_.Name } }
$c="$proj\Saved\Cooked\Windows\VailerMatch\Content\VF"; if(Test-Path $c){ Get-ChildItem $c -Directory | % { "{0,8:N1} MB cooked {1}" -f ((Get-ChildItem $_.FullName -Recurse -File | Measure-Object Length -Sum).Sum/1MB),$_.Name }
 Get-ChildItem "$c\Players" -File -ea 0 | Group-Object { if($_.Name -match '^SKM_Hair'){'hair meshes'}elseif($_.Name -match '^SKM_Head'){'head meshes'}elseif($_.Name -match '^SKM_Body'){'bodies'}elseif($_.Name -match '^T_Head'){'face textures'}elseif($_.Name -match '^T_Hair'){'hair textures'}elseif($_.Name -match '^T_'){'other textures'}else{'materials etc'} } | % { "{0,8:N1} MB {1} ({2} files)" -f (($_.Group|Measure-Object Length -Sum).Sum/1MB),$_.Name,$_.Count } }
"stray: " + ((Get-ChildItem "$proj\Saved\Cooked\Windows\VailerMatch\Content" -Directory -ea 0).Name -join ', ')
