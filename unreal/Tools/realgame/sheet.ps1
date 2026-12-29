# contact sheet of the running pictures between two times (s)
param([string]$Tag,[double]$A,[double]$B,[string]$Out,[int]$Step=1,[int]$Max=30)
Add-Type -A System.Drawing; $d="C:\Users\liamm\Documents\Unreal Projects\VailerMatch\Saved\Review\realgame\$Tag"
$f=@(Get-ChildItem $d -Filter 't*.jpg' | Sort-Object Name | ? { $x=[double]$_.BaseName.Substring(1); $x -ge $A -and $x -le $B }); $f=@(for($i=0;$i -lt $f.Count;$i+=$Step){$f[$i]}) | Select-Object -First $Max
$S=New-Object Drawing.Bitmap 1920,([int]([math]::Ceiling($f.Count/5))*216); $g=[Drawing.Graphics]::FromImage($S); $ft=New-Object Drawing.Font 'Arial',12
for($i=0;$i -lt $f.Count;$i++){ $m=[Drawing.Image]::FromFile($f[$i].FullName); $x=($i%5)*384; $y=[int][math]::Floor($i/5)*216; $g.DrawImage($m,$x,$y,384,216); $g.FillRectangle([Drawing.Brushes]::Black,$x+150,$y+190,70,22); $g.DrawString($f[$i].BaseName.Substring(1),$ft,[Drawing.Brushes]::Yellow,$x+152,$y+191); $m.Dispose() }
$S.Save($Out,[Drawing.Imaging.ImageFormat]::Jpeg); "$($f.Count) pictures"
