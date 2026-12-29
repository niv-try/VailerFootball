# puts up to four work pictures on one sheet: four.ps1 -Names a,b,c,d -Out sheet
param([string]$Names,[string]$Out='sheet')
Add-Type -A System.Drawing; $w=(Resolve-Path "$PSScriptRoot\..\..\..\Saved\Review\players\work").Path
$o=New-Object Drawing.Bitmap 1920,1080; $g=[Drawing.Graphics]::FromImage($o); $g.InterpolationMode='HighQualityBicubic'; $i=0
foreach($n in $Names.Split(',')){ $b=[Drawing.Image]::FromFile("$w\$n.png"); $g.DrawImage($b,($i%2)*960,[math]::Floor($i/2)*540,960,540); $b.Dispose(); $i++ }
$g.Dispose(); $o.Save("$w\$Out.png"); $o.Dispose()
