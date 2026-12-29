# Several settings against each other in one launch, no window: ab.ps1 -Tag x -AB 'base=|nofans=VF.Hide 1|...' -Views tv -Sec 5. Prints average, slowest 1 % and GPU time per setting.
param([string]$Tag='ab',[string]$AB,[string]$Views='tv',[string]$Recs='night-who',[int]$Sec=5,[string]$Level='3',[int]$Max=200,[string]$Shots='',[string[]]$Pre=@())
if(Get-Process cs2 -ea 0){'cs2 is running: not measuring'; exit 2}
$w="$PSScriptRoot\..\..\Saved\Review\players\work"; $env:PQ=$Level; $env:PVIEWS=$Views; $env:PAB=$AB; $env:SETTLE='2500'; $t0=Get-Date
try{ & "$PSScriptRoot\..\players\view\studio.ps1" -Tag $Tag -Recs $Recs -Views $Shots -Prof $Sec -Max $Max -Pre $Pre }finally{ $env:PQ=$env:PVIEWS=$env:PAB=$env:SETTLE=$null }
$n=@(Get-Content "$w\studio.txt" | ? {$_ -match '^PROF'} | % { $_.Substring(5) }); $f=@(Get-ChildItem $w -Filter "csv-$Tag-*.csv" | ? LastWriteTime -ge $t0 | Sort-Object { [int]($_.BaseName -replace '.*-','') } | % FullName)
if($f){ $i=0; python "$PSScriptRoot\..\players\view\csvstat.py" $f | % { "{0,-34} {1}" -f $n[$i],(($_ -replace '^\S+ ','') -replace 'GPUMem\S+ \S+ ?',''); $i++ } }
