# Waits until the mouse has been still for $Still seconds, no game runs and none of my own Unreal jobs runs, then runs onscreen.ps1.
# The game data of the test goes to its own folder (VF_DATA): VailerTest\win\data belongs to the owner and is never touched.
param([string]$Tag='s2',[int]$Still=600,[int]$Sec=1200,[double]$Every=4,[int]$Give=10800)
$r='C:\Users\liamm\Documents\Unreal Projects'; . "$PSScriptRoot\busy.ps1"; Add-Type 'using System;using System.Runtime.InteropServices;public class Q{public struct P{public int x,y;}[DllImport("user32.dll")]public static extern bool GetCursorPos(out P p);}'
$mx=New-Object Threading.Mutex($false,'Local\VFUnreal'); $have=$false; $p=New-Object Q+P; $l=''; $t=Get-Date; $t0=$t; $bt=$t
while($true){ [void][Q]::GetCursorPos([ref]$p); $s="$($p.x),$($p.y)"; if($s -ne $l){ $l=$s; $t=Get-Date }
 if(((Get-Date)-$bt).TotalSeconds -gt 10){ $bt=Get-Date; if($b=Get-Busy){ $t=Get-Date; if($b -ne $lb){"$(Get-Date -f HH:mm:ss) waiting, a game runs: $b"}; $lb=$b } }
 if(((Get-Date)-$t).TotalSeconds -ge $Still){ if(-not $have){ try{ $have=$mx.WaitOne(500) }catch [Threading.AbandonedMutexException]{ $have=$true } }else{ if($b=Get-Busy){$t=Get-Date;continue}; break } }
 elseif($have){ $mx.ReleaseMutex(); $have=$false }
 if(((Get-Date)-$t0).TotalSeconds -gt $Give){'gave up waiting';exit 1}
 Start-Sleep -Milliseconds 500 }
$env:VF_DATA="$r\VailerTest\data-auto-$(Get-Date -f HHmmss)"; New-Item -ItemType Directory -Force $env:VF_DATA | Out-Null
"starts $(Get-Date -f HH:mm:ss), data $env:VF_DATA"; & "$PSScriptRoot\onscreen.ps1" -Tag $Tag -Sec $Sec -Every $Every
Start-Sleep 1; "left running: " + (@(Get-Process VailerFootball-Test,VailerMatch -EA SilentlyContinue).Count); $mx.ReleaseMutex()