# build, pack, install into the test game, run it on the screen
param([string]$Tag='s3',[double]$Every=4)
$r='C:\Users\liamm\Documents\Unreal Projects'; $v="$r\VailerMatch"; $t=Get-Date
& "$v\Tools\build.ps1" -CodeOnly | Select-Object -Last 2; & "$v\Tools\players\cook.ps1" | Select-Object -First 5
if((Get-Item "$v\Saved\Logs\cook-players.txt").LastWriteTime -lt $t -or -not (Select-String "$v\Saved\Logs\cook-players.txt" -Pattern 'BUILD SUCCESSFUL' -Quiet)){ 'PACK FAILED'; exit 1 }
robocopy "$v\Saved\Packed\Windows" "$r\VailerTest\win\resources\app\game\unreal" /E /MT:8 /NFL /NDL /NJH /NJS | Out-Null
"installed after $([int]((Get-Date)-$t).TotalSeconds) s"; & "$PSScriptRoot\night.ps1" -Tag $Tag -Every $Every; exit 0
