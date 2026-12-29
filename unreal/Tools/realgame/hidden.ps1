# Runs the real game with drive.cjs on a separate, invisible Windows desktop: nothing on the owner's screen, no focus taken, sound muted.
# Lists the windows there (front to back) whenever they change. Stop: create the file <Out>\stop.
param([string]$Tag='h1',[int]$Sec=1500)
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
static IntPtr desk,job;
public static PI Run(string cmd,string dir){desk=CreateDesktop("VFHidden",IntPtr.Zero,IntPtr.Zero,0,0x10000000,IntPtr.Zero);if(desk==IntPtr.Zero)throw new Exception("desktop "+Marshal.GetLastWin32Error());
 job=CreateJobObject(IntPtr.Zero,null);var l=new EL();l.b.f=0x2000;SetInformationJobObject(job,9,ref l,Marshal.SizeOf(typeof(EL)));
 var s=new SI();s.cb=Marshal.SizeOf(typeof(SI));s.desk="VFHidden";PI p;if(!CreateProcess(null,new StringBuilder(cmd),IntPtr.Zero,IntPtr.Zero,false,0x08000004,IntPtr.Zero,dir,ref s,out p))throw new Exception("start "+Marshal.GetLastWin32Error());AssignProcessToJobObject(job,p.p);ResumeThread(p.t);return p;}
public static string Windows(){var o=new List<string>();EnumDesktopWindows(desk,(h,l)=>{if(IsWindowVisible(h)){var c=new StringBuilder(200);GetClassName(h,c,200);R r;GetWindowRect(h,out r);if(r.r-r.l>50)o.Add(c+" "+r.l+","+r.t+" "+(r.r-r.l)+"x"+(r.b-r.t)+" style "+GWL(h,-16).ToInt64().ToString("x")+" ex "+GWL(h,-20).ToInt64().ToString("x"));}return true;},IntPtr.Zero);return string.Join(" | ",o.ToArray());}}
'@
$env:ELECTRON_RUN_AS_NODE='1'; $exe="$win\VailerFootball-Test.exe"
$p=[HD]::Run("cmd /c `"`"$exe`" drive.cjs `"$exe`" `"$out`" --mute-audio > `"$out\log.txt`" 2>&1`"",$win)
$t=Get-Date; $last=''
while([HD]::WaitForSingleObject($p.p,250) -ne 0){ $e=((Get-Date)-$t).TotalSeconds; $w=[HD]::Windows(); if($w -ne $last){ Add-Content "$out\windows.txt" "$(Get-Date -f HH:mm:ss.ff) $w"; $last=$w }
 if($e -gt $Sec -or (Test-Path "$out\stop")){ "stopped by me after $([int]$e) s"; break } }
"finished after $([int]((Get-Date)-$t).TotalSeconds) s"   # leaving this script closes the job object, and with it every program started here
