# Runs the real game with drive.cjs ON THE REAL SCREEN, full screen, sound muted. Only when nobody is at the computer.
# Takes desktop pictures only while the game is the front window. Closes everything when the mouse is in use for several seconds, or another program stays in front for 4 s.
param([string]$Tag='s1',[int]$Sec=1500,[double]$Every=4)
$win='C:\Users\liamm\Documents\Unreal Projects\VailerTest\win'; $out="C:\Users\liamm\Documents\Unreal Projects\VailerMatch\Saved\Review\realgame\$Tag"; New-Item -ItemType Directory -Force $out | Out-Null
Add-Type @'
using System;using System.Text;using System.Collections.Generic;using System.Runtime.InteropServices;
public static class HD{
[StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)]public struct SI{public int cb;public string r,desk,title;public int x,y,xs,ys,xc,yc,fa,flags;public short show,cb2;public IntPtr r2,i,o,e;}
[StructLayout(LayoutKind.Sequential)]public struct PI{public IntPtr p,t;public int pid,tid;}
[StructLayout(LayoutKind.Sequential)]public struct R{public int l,t,r,b;}
[StructLayout(LayoutKind.Sequential)]struct BL{public long a,b;public uint f;public UIntPtr c,d;public uint n;public UIntPtr af;public uint pc,sc;}
[StructLayout(LayoutKind.Sequential)]struct EL{public BL b;public ulong i1,i2,i3,i4,i5,i6;public UIntPtr m1,m2,m3,m4;}
[DllImport("user32.dll",CharSet=CharSet.Unicode,SetLastError=true)]static extern IntPtr CreateDesktop(string n,IntPtr a,IntPtr b,int f,uint acc,IntPtr s);
[DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]static extern bool CreateProcess(string a,StringBuilder c,IntPtr x,IntPtr y,bool inh,uint fl,IntPtr env,string dir,ref SI s,out PI p);
[DllImport("kernel32.dll",CharSet=CharSet.Unicode)]static extern IntPtr CreateJobObject(IntPtr a,string n);
[DllImport("kernel32.dll")]static extern bool SetInformationJobObject(IntPtr j,int c,ref EL i,int n);
[DllImport("kernel32.dll")]static extern bool AssignProcessToJobObject(IntPtr j,IntPtr p);
[DllImport("kernel32.dll")]static extern uint ResumeThread(IntPtr t);
[DllImport("kernel32.dll")]public static extern uint WaitForSingleObject(IntPtr h,uint ms);
delegate bool E(IntPtr h,IntPtr l);[DllImport("user32.dll")]static extern bool EnumDesktopWindows(IntPtr d,E e,IntPtr l);
[DllImport("user32.dll")]static extern bool IsWindowVisible(IntPtr h);[DllImport("user32.dll")]static extern bool GetWindowRect(IntPtr h,out R r);
[DllImport("user32.dll",CharSet=CharSet.Unicode)]static extern int GetClassName(IntPtr h,StringBuilder s,int n);
[DllImport("user32.dll",EntryPoint="GetWindowLongPtrW")]static extern IntPtr GWL(IntPtr h,int i);
static IntPtr desk,job;[StructLayout(LayoutKind.Sequential)]public struct P{public int x,y;}[DllImport("user32.dll")]public static extern bool GetCursorPos(out P p);[DllImport("user32.dll")]public static extern IntPtr GetForegroundWindow();[DllImport("user32.dll")]static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();[DllImport("user32.dll")]static extern bool SetForegroundWindow(IntPtr h);[DllImport("user32.dll")]public static extern bool ShowWindow(IntPtr h,int c);[DllImport("user32.dll")]public static extern void keybd_event(byte k,byte s,uint f,UIntPtr x);[DllImport("user32.dll")]static extern bool AttachThreadInput(uint a,uint b,bool on);[DllImport("kernel32.dll")]static extern uint GetCurrentThreadId();public static void Raise(IntPtr h){uint q;uint f=GetWindowThreadProcessId(GetForegroundWindow(),out q),me=GetCurrentThreadId();AttachThreadInput(me,f,true);SetForegroundWindow(h);AttachThreadInput(me,f,false);}public static int Front(){uint p;GetWindowThreadProcessId(GetForegroundWindow(),out p);return (int)p;}
public static PI Run(string cmd,string dir){desk=IntPtr.Zero;
 job=CreateJobObject(IntPtr.Zero,null);var l=new EL();l.b.f=0x2000;SetInformationJobObject(job,9,ref l,Marshal.SizeOf(typeof(EL)));
 var s=new SI();s.cb=Marshal.SizeOf(typeof(SI));PI p;if(!CreateProcess(null,new StringBuilder(cmd),IntPtr.Zero,IntPtr.Zero,false,0x08000004,IntPtr.Zero,dir,ref s,out p))throw new Exception("start "+Marshal.GetLastWin32Error());AssignProcessToJobObject(job,p.p);ResumeThread(p.t);return p;}
public static IntPtr Game(){IntPtr g=IntPtr.Zero;EnumDesktopWindows(desk,(h,l)=>{if(IsWindowVisible(h)){uint q;GetWindowThreadProcessId(h,out q);var c=new StringBuilder(200);GetClassName(h,c,200);if(c.ToString()=="Chrome_WidgetWin_1"&&Array.IndexOf(ids,(int)q)>=0){g=h;return false;}}return true;},IntPtr.Zero);return g;}public static int[] ids=new int[0];
[DllImport("user32.dll")]static extern IntPtr GetTopWindow(IntPtr h);[DllImport("user32.dll")]static extern IntPtr GetWindow(IntPtr h,uint c);[DllImport("user32.dll")]public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int t,uint f);[DllImport("dwmapi.dll")]static extern int DwmGetWindowAttribute(IntPtr h,int a,out int v,int n);
// sizes, classes and process numbers only, no titles: these can be the owner's windows
public static string Order(){var o=new List<string>();IntPtr h=GetTopWindow(IntPtr.Zero);IntPtr f=GetForegroundWindow();int n=0;while(h!=IntPtr.Zero&&n<14){if(IsWindowVisible(h)){int k=0;DwmGetWindowAttribute(h,14,out k,4);R r;GetWindowRect(h,out r);if(k==0&&r.r-r.l>50){uint q;GetWindowThreadProcessId(h,out q);var c=new StringBuilder(200);GetClassName(h,c,200);n++;o.Add("  "+(h==f?"*":" ")+h+" pid "+q+" "+c+" "+(r.r-r.l)+"x"+(r.b-r.t)+" ex "+GWL(h,-20).ToInt64().ToString("x"));}}h=GetWindow(h,2);}return string.Join("\n",o.ToArray());}
public static string Windows(){var o=new List<string>();EnumDesktopWindows(desk,(h,l)=>{if(IsWindowVisible(h)){var c=new StringBuilder(200);GetClassName(h,c,200);R r;GetWindowRect(h,out r);if(r.r-r.l>50)o.Add(c+" "+r.l+","+r.t+" "+(r.r-r.l)+"x"+(r.b-r.t)+" style "+GWL(h,-16).ToInt64().ToString("x")+" ex "+GWL(h,-20).ToInt64().ToString("x"));}return true;},IntPtr.Zero);o.RemoveAll(x=>!x.StartsWith("UnrealWindow")&&!x.StartsWith("Chrome_WidgetWin_1 0,0"));return string.Join(" | ",o.ToArray());}}
'@
Add-Type -A System.Drawing,System.Windows.Forms; [void][HD]::SetProcessDPIAware(); $B=[Windows.Forms.Screen]::PrimaryScreen.Bounds
# a plain pink window of my own behind the game: the owner's windows never get into a picture, and any gap in the game shows pink
$back=New-Object Windows.Forms.Form; $back.FormBorderStyle='None'; $back.StartPosition='Manual'; $back.Bounds=$B; $back.BackColor=[Drawing.Color]::FromArgb(255,0,255); $back.Text='VF test backdrop'; $back.TopMost=$true; $back.Show(); $back.TopMost=$false; [HD]::Raise($back.Handle); [Windows.Forms.Application]::DoEvents()
$env:ELECTRON_RUN_AS_NODE='1'; $exe="$win\VailerFootball-Test.exe"
$p=[HD]::Run("cmd /c `"`"$exe`" drive.cjs `"$exe`" `"$out`" --mute-audio > `"$out\log.txt`" 2>&1`"",$win)
$bmp=New-Object Drawing.Bitmap $B.Width,$B.Height; $g=[Drawing.Graphics]::FromImage($bmp)
$c0=New-Object HD+P; [void][HD]::GetCursorPos([ref]$c0); $c=$c0; $t=Get-Date; $last='';$lastN='';$nextT=0;$bad=0;$n=0;$raise=0;$cover=$null;$script:pink=0;$mv=@{};$badT=$null;$why='the test ended by itself'
# window test, asked for by drive.cjs with WINTEST=1: F11 out and in, my own pink window in front and back, minimise and restore. Step times in seconds
$wt=$null; $ws=0; $wm=''; $steps=@(@(1,'f11-out'),@(6,'f11-in'),@(12,'other-window'),@(16,'game-again'),@(22,'minimise'),@(26,'restore'),@(33,'end'))
function GameWin{ [HD]::ids=[int[]]@(Get-Process VailerFootball-Test -EA SilentlyContinue | % Id); [HD]::Game() }
function Step($s){ Add-Content "$out\windows.txt" "$(Get-Date -f HH:mm:ss.ff) TEST $s"; $script:wm=$s; if($s -like 'f11*'){ if((Get-Process -Id ([HD]::Front()) -EA SilentlyContinue).ProcessName -ne 'VailerFootball-Test'){Add-Content "$out\windows.txt" 'FAIL game not in front, F11 not sent'; return}; [HD]::keybd_event(0x7A,0x57,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 40; [HD]::keybd_event(0x7A,0x57,2,[UIntPtr]::Zero) }
 elseif($s -eq 'other-window'){$script:gw=GameWin; $back.TopMost=$true; $back.TopMost=$false; [HD]::Raise($back.Handle)} elseif($s -eq 'game-again'){[HD]::Raise($script:gw)}
 elseif($s -eq 'minimise'){$script:gw=GameWin; [void][HD]::ShowWindow($script:gw,6)} elseif($s -eq 'restore'){[void][HD]::ShowWindow($script:gw,9); [HD]::Raise($script:gw)} elseif($s -eq 'end'){ Set-Content "$out\win-done" 'x' } }
function Snap($name){ $g.CopyFromScreen($B.X,$B.Y,0,0,$B.Size); $k=0; foreach($i in 0..23){foreach($j in 0..13){$q=$bmp.GetPixel(40+$i*80,30+$j*78); if($q.R -gt 125 -and $q.G -lt 40 -and [math]::Abs($q.R-$q.B) -lt 10){$k++}}}; $script:pink=$k; if($k){Add-Content "$out\pink.txt" "$name $k of 336 points"}; $bmp.Save("$out\$name.jpg",[Drawing.Imaging.ImageFormat]::Jpeg) }
while([HD]::WaitForSingleObject($p.p,40) -ne 0){ $e=((Get-Date)-$t).TotalSeconds
 [Windows.Forms.Application]::DoEvents(); [void][HD]::GetCursorPos([ref]$c); if([math]::Abs($c.x-$c0.x)+[math]::Abs($c.y-$c0.y) -gt 3){$c0=$c; $mv[[int][math]::Floor($e)]=1}; $k6=@($mv.Keys | ? { $_ -gt $e-6 }).Count; if($k6 -ge 5){$why='the mouse was in use for several seconds';break}
 $fp=Get-Process -Id ([HD]::Front()) -EA SilentlyContinue; $mine=$fp.ProcessName -match '^(VailerFootball-Test|VailerMatch)$' -or $fp.Id -eq $PID
 # Windows sometimes leaves the backdrop in front of a game that was started from the background: bring the game forward, and say so
 if($null -eq $wt -and $fp.Id -eq $PID -and $raise -lt 5 -and $e -gt 3+2*$raise){ [HD]::ids=[int[]]@(Get-Process VailerFootball-Test -EA SilentlyContinue | % Id); $h=[HD]::Game(); if($h -ne [IntPtr]::Zero){ $raise++; $o1=[HD]::Order(); [HD]::Raise($h); Start-Sleep -Milliseconds 150; if([HD]::Front() -eq $PID){ [void][HD]::SetWindowPos($back.Handle,$h,0,0,0,0,0x13); Add-Content "$out\windows.txt" 'raising failed: backdrop put right under the game' }; if($raise -lt 3){Add-Content "$out\order.txt" "me $PID game $h backdrop $($back.Handle)`nbefore`n$o1`nafter`n$([HD]::Order())"}; Add-Content "$out\windows.txt" "$(Get-Date -f HH:mm:ss.ff) the test brought the game to the front ($raise)" } }
 if($null -eq $wt -and $fp.Id -eq $PID -and $script:pink -gt 300 -and $e -gt 12){ if($null -eq $cover){$cover=$e}; if($e-$cover -gt 8){$why='TEST FAULT: the backdrop covers the game, pictures are worthless';break} }else{$cover=$null}
 if($mine){$badT=$null}else{if($null -eq $badT){$badT=$e}; if($e-$badT -gt 4){$why="another program came to the front: $($fp.ProcessName)";break}}
 if((Test-Path "$out\win-test") -and $ws -lt $steps.Count){ if($null -eq $wt){$wt=$e}; if($e-$wt -ge $steps[$ws][0]){ Step $steps[$ws][1]; $ws++; $burst=$e+3 } }
 $w=[HD]::Windows()+" front=$($fp.ProcessName)"; $new=$w -ne $last; if($new){ Add-Content "$out\windows.txt" "$(Get-Date -f HH:mm:ss.ff) $w"; $last=$w; $burst=$e+3 }
 if($mine){ $s1=try{[IO.File]::ReadAllText("$out\now.txt")}catch{''}; if($s1 -and $s1 -ne $lastN){ $lastN=$s1; Snap "desk-$s1"; $burst=$e+2 } elseif($e -lt $burst -or $e -gt $nextT){ $n++; Snap ("t{0:0000.00}{1}" -f $e,$(if($wm){"-$wm"})); $nextT=$e+$Every } }
 if($e -gt $Sec -or (Test-Path "$out\stop")){$why='time or stop file';break} }
$back.Close(); "finished after $([int]((Get-Date)-$t).TotalSeconds) s: $why; $n running pictures"   # leaving this script closes the job object, and with it every program started here
