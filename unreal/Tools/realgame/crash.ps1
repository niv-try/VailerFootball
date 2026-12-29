# plays the part of a game that crashes: Unreal connects, the connection dies, nobody listens any more. Unreal must end by itself after about 20 s
$e='C:\Users\liamm\Documents\Unreal Projects\VailerTest\win\resources\app\game\unreal\VailerMatch.exe'
$l=New-Object Net.Sockets.TcpListener ([Net.IPAddress]::Loopback),0; $l.Start(); $port=$l.LocalEndpoint.Port
$p=Start-Process $e -ArgumentList "-windowed -ResX=1280 -ResY=720 -nosplash -nosound -NoLoadingScreen -unattended -VFOverlay -VFPort=$port -VFToken=abc" -PassThru; $null=$p.Handle; $t=Get-Date
while(-not $l.Pending() -and ((Get-Date)-$t).TotalSeconds -lt 40){Start-Sleep -Milliseconds 200}
if(-not $l.Pending()){'never connected'; taskkill /PID $p.Id /T /F; exit 1}
$c=$l.AcceptTcpClient(); "connected after $([math]::Round(((Get-Date)-$t).TotalSeconds,1)) s"; Start-Sleep 1; $c.Close(); $l.Stop(); $t=Get-Date
if($p.WaitForExit(35000)){"ended by itself after $([math]::Round(((Get-Date)-$t).TotalSeconds,1)) s"}else{'STILL RUNNING, stopping it'; taskkill /PID $p.Id /T /F}
Start-Sleep 1; "left: $(@(Get-Process VailerMatch -EA SilentlyContinue).Count)"
