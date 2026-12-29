# night speed of the packed game, offscreen: dry and rain, levels 3 and 2, TV and coach camera, $N runs each. Do not use the computer meanwhile
param([string]$Tag='sp1',[int]$N=3,[string]$Levels='3,2',[string[]]$Pre=@(),[string]$Kinds='rain,dry',[string]$Views='tv,coach')
$v='C:\Users\liamm\Documents\Unreal Projects\VailerMatch'; $w="$v\Saved\Review\players\work"; $env:PQ=$Levels; $env:PVIEWS=$Views
try{ foreach($r in 1..$N){ foreach($k in $Kinds.Split(',')){ $env:RAIN=if($k -eq 'rain'){'1'}else{$null}; $t0=Get-Date; $n1="$Tag-$k-$r"
 $o=& "$v\Tools\players\view\studio.ps1" -Tag $n1 -Recs night-who -Views '' -Prof 14 -Max 260 -Pre $Pre -Packed; "== $n1 $($o | Select-Object -Last 1)"
 "order: "+((Get-Content "$w\studio.txt" | ? {$_ -match '^PROF'} | % {$_.Substring(5)}) -join ', ')
 $f=@(Get-ChildItem $w -Filter "csv-$n1-*.csv" | ? LastWriteTime -ge $t0 | Sort-Object { [int]($_.BaseName -replace '.*-','') } | % FullName); if($f){ python "$v\Tools\players\view\csvstat.py" $f } } } }finally{ $env:RAIN=$null;$env:PQ=$null;$env:PVIEWS=$null }
