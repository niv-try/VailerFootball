# Like run.ps1, but in the full editor, offscreen. It closes itself when the script ends.
param([string]$Py,[string]$Tag,[int]$Max=1500,[string]$Extra='-NoMetaHumanAccountPortalLoginFallback')
$proj='C:\Users\liamm\Documents\Unreal Projects\VailerMatch'; $log="$proj\Saved\Logs\mh-$Tag.log"; $t=Get-Date; $s=$PSScriptRoot.Replace('\','/')
$u=Start-Process 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' -ArgumentList "`"$proj\VailerMatch.uproject`" `"-ExecutePythonScript=$s/$Py`" -EnablePlugins=MetaHumanCharacter,GeometryScripting -RenderOffscreen -unattended -nosplash -nosound -log=mh-$Tag.log $Extra" -PassThru -WindowStyle Hidden
$null=$u.Handle; try{$u.PriorityClass='BelowNormal'}catch{}
if(-not $u.WaitForExit($Max*1000)){ "stopping my unreal $($u.Id) after $Max s"; Stop-Process -Id $u.Id -Force }
"took $([int]((Get-Date)-$t).TotalSeconds)s exit $($u.ExitCode)"
Select-String $log -Pattern 'LogPython: MH |LogPython: Error|MetaHuman[A-Za-z]*: Error|Fatal error|not initialised' | Select-Object -First 200 | % { $_.Line.Substring(0,[Math]::Min(300,$_.Line.Length)) }
