# Starts the packed game with exactly the arguments VailerFootball uses (app\unreal.cjs), lists its windows and children, and closes it as the game does. The window is put beyond the screens.
param([string]$Exe='C:\Users\liamm\Documents\Unreal Projects\VailerMatch\Saved\Packed\Windows\VailerMatch.exe',[int]$Sec=20)
. "$PSScriptRoot\..\room.ps1"; Lock-Room
Add-Type @'
using System;using System.Text;using System.Collections.Generic;using System.Runtime.InteropServices;
public static class VW{ delegate bool E(IntPtr h,IntPtr l);[DllImport("user32.dll")]static extern bool EnumWindows(E e,IntPtr l);[DllImport("user32.dll")]static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);[DllImport("user32.dll")]static extern bool IsWindowVisible(IntPtr h);[DllImport("user32.dll")]static extern int GetClassName(IntPtr h,StringBuilder s,int n);[DllImport("user32.dll")]static extern int GetWindowText(IntPtr h,StringBuilder s,int n);public struct R{public int l,t,r,b;}[DllImport("user32.dll")]static extern bool GetWindowRect(IntPtr h,out R r);
public static List<string> Of(uint[] ids){var o=new List<string>();EnumWindows((h,l)=>{uint p;GetWindowThreadProcessId(h,out p);if(Array.IndexOf(ids,p)>=0&&IsWindowVisible(h)){var c=new StringBuilder(200);var t=new StringBuilder(200);GetClassName(h,c,200);GetWindowText(h,t,200);R r;GetWindowRect(h,out r);o.Add(c+" '"+t+"' "+r.l+","+r.t+" "+(r.r-r.l)+"x"+(r.b-r.t));}return true;},IntPtr.Zero);return o;}}
'@
$l=New-Object Net.Sockets.TcpListener ([Net.IPAddress]::Loopback),0; $l.Start(); $port=$l.LocalEndpoint.Port; $t=Get-Date
$p=Start-Process $Exe -ArgumentList "-windowed -ResX=1280 -ResY=720 -WinX=-9000 -WinY=-9000 -nosplash -nosound -NoLoadingScreen -unattended -VFOverlay -VFPort=$port -VFToken=abc" -PassThru; $null=$p.Handle
$c=$null; $seen=@{}; $procs=@{}; $first=$null
while(((Get-Date)-$t).TotalSeconds -lt $Sec){ $all=Get-CimInstance Win32_Process -Filter "Name='VailerMatch.exe' or Name='conhost.exe' or Name='cmd.exe' or Name='CrashReportClient.exe'"; $ids=@($p.Id); for($k=0;$k -lt 3;$k++){ $ids+=@($all | ? { $ids -contains $_.ParentProcessId } | % ProcessId); $ids=@($ids|select -Unique) }; $all | ? { $ids -contains $_.ProcessId } | % { $procs["$($_.Name) $($_.ProcessId) $($_.ExecutablePath)"]=1 }
 foreach($w in [VW]::Of([uint32[]]$ids)){ if(-not $seen[$w]){ $seen[$w]=[math]::Round(((Get-Date)-$t).TotalSeconds,1) } }
 if(-not $c -and $l.Pending()){ $c=$l.AcceptTcpClient(); $s=$c.GetStream(); $b=New-Object byte[] 4096; $n=$s.Read($b,0,4096); "said after $([math]::Round(((Get-Date)-$t).TotalSeconds,1)) s: " + [Text.Encoding]::UTF8.GetString($b,4,$n-4) }
 Start-Sleep -Milliseconds 300 }
'processes:'; $procs.Keys; 'visible windows (first seen, s):'; $seen.GetEnumerator() | % { "$($_.Value) $($_.Key)" }
if($c){ $j=[Text.Encoding]::UTF8.GetBytes('{"k":"quit"}'); $m=New-Object byte[] (9+$j.Length); [BitConverter]::GetBytes([uint32](5+$j.Length)).CopyTo($m,0); $m[4]=1; [BitConverter]::GetBytes([uint32]$j.Length).CopyTo($m,5); $j.CopyTo($m,9); $s.Write($m,0,$m.Length); $s.Flush() } else {'NEVER CONNECTED'}
if($p.WaitForExit(15000)){"closed by itself, exit $($p.ExitCode)"}else{"did not close: stopping my own $($p.Id)"; Stop-Process -Id $p.Id -Force}
Start-Sleep 1; $left=@(Get-CimInstance Win32_Process -Filter "Name='VailerMatch.exe'"); "left over: $($left.Count)"; $l.Stop()
