# Speed and graphics memory in one launch, no window: every level x view x recording, then average and slowest 1 %.
param([string]$Tag='speed',[string]$Recs='night-who,day-who',[string]$Levels='3,2',[string]$Views='tv,coach',[int]$Sec=15,[int]$Max=420,[string]$Extra='',[string[]]$Pre=@())
if(Get-Process cs2 -ea 0){'cs2 is running: numbers would be wrong, not measuring'; exit 2}
$w="$PSScriptRoot\..\..\Saved\Review\players\work"; $t0=Get-Date
# graphics memory comes from the game's own record: asking Windows for it every 2 s made a burst of slow frames every 3 s and spoiled the slowest 1 %
$env:PQ=$Levels; $env:PVIEWS=$Views; $env:PSHOT='1'
try{ & "$PSScriptRoot\view\studio.ps1" -Tag $Tag -Recs $Recs -Views '' -Prof $Sec -Max $Max -Extra $Extra -Pre $Pre }finally{ $env:PQ=$null; $env:PVIEWS=$null; $env:PSHOT=$null }
"order: " + ((Get-Content "$w\studio.txt" | ? {$_ -match '^PROF'} | % { $_.Substring(5) }) -join ', ')
$f=@(Get-ChildItem $w -Filter "csv-$Tag-*.csv" | ? LastWriteTime -ge $t0 | Sort-Object { [int]($_.BaseName -replace '.*-','') } | % FullName); if($f){ python "$PSScriptRoot\view\csvstat.py" $f }
