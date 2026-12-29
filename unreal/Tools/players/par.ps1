# Runs several of the scripts at once: par.ps1 -Jobs 'heads2.py|h1|-VFHeads=P,A','textures.py|tex|' ; each in its own hidden Unreal, below normal priority
param([string[]]$Jobs,[int]$Max=600)
$free=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB; if($free -lt 4*$Jobs.Count){"only $([math]::Round($free,1)) GB free for $($Jobs.Count) jobs"; return}
$r=foreach($j in $Jobs){$p,$t,$x=$j.Split('|'); Start-Job -ArgumentList "$PSScriptRoot\run.ps1",$p,$t,"-NoMetaHumanAccountPortalLoginFallback $x",$Max -ScriptBlock{param($s,$p,$t,$x,$m) Set-ExecutionPolicy -Scope Process Bypass -Force -ErrorAction SilentlyContinue; "=== $p $x"; & $s -Py $p -Tag $t -Extra $x -Max $m}; Start-Sleep 3}
$r|Wait-Job|Receive-Job; $r|Remove-Job
