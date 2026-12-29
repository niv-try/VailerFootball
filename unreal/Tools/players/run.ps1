# Runs one Python file in Unreal without a window, below normal priority. MetaHuman plugins are on for this run only.
param([string]$Py,[string]$Tag,[int]$Max=300,[string]$Extra='-NoMetaHumanAccountPortalLoginFallback',[int]$Idle=$(if($env:VFIDLE){[int]$env:VFIDLE}else{80}))  # Idle: percent of the processor's threads that compile no shaders; each one costs memory
$proj='C:\Users\liamm\Documents\Unreal Projects\VailerMatch'; $log="$proj\Saved\Logs\mh-$Tag.log"; $t=Get-Date
. "$PSScriptRoot\room.ps1"; if(-not (Wait-Room $(if($env:NEED){[double]$env:NEED}else{5}))){ return }; $t=Get-Date; [double]$low=99
# the materials need none of the MetaHuman plugins, and without them Unreal takes much less memory
$Plug=if($Py -match 'materials.py|mats.py|room.py'){''}else{'-EnablePlugins=MetaHumanCharacter,GeometryScripting'}
$u=Start-Process 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' -ArgumentList "`"$proj\VailerMatch.uproject`" -run=pythonscript `"-script=$($PSScriptRoot.Replace('\','/'))/$Py`" $Plug -unattended -nosplash -nosound -AllowCommandletRendering -corelimit=4 `"-ini:Engine:[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=$Idle`" -log=mh-$Tag.log $Extra" -PassThru -WindowStyle Hidden
$null=$u.Handle; try{$u.PriorityClass='BelowNormal'}catch{}
while(-not $u.WaitForExit(250) -and ((Get-Date)-$t).TotalSeconds -lt $Max){ $k=Get-Room; $low=[Math]::Min($low,$k); if($k -lt 1.3){ 'memory ran short, stopping my own Unreal'; Stop-Process -Id $u.Id -Force; break } }
if(-not $u.HasExited){ "stopping my unreal $($u.Id) after $Max s"; Stop-Process -Id $u.Id -Force }
"took $([int]((Get-Date)-$t).TotalSeconds)s exit $($u.ExitCode), least memory left $low GB"
Select-String $log -Pattern 'LogPython.*MH |LogPython: Error|MetaHumanCharacterEditor: (Error|Warning)|Fatal error|Unable to find plugin' | Select-Object -First 400 | % { $_.Line.Substring(0,[Math]::Min(700,$_.Line.Length)) }
