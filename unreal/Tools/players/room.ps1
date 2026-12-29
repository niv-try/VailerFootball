# someone may be playing on this computer: how much memory Windows can still hand out, in GB. Dot-source it.
$RoomLim=New-Object Diagnostics.PerformanceCounter 'Memory','Commit Limit'; $RoomUse=New-Object Diagnostics.PerformanceCounter 'Memory','Committed Bytes'
function Get-Room { [math]::Round(($RoomLim.NextValue()-$RoomUse.NextValue())/1GB,2) }
# waits up to $Wait seconds for $Need GB; false when it stays short
# only one heavy job of mine at a time: builds and Unreal starts wait for each other. Freed when this PowerShell ends
function Lock-Room { $script:RoomMx=New-Object Threading.Mutex($false,'Local\VFUnreal'); try{ [void]$script:RoomMx.WaitOne(900000) }catch [Threading.AbandonedMutexException]{} }
function Wait-Room([double]$Need,[int]$Wait=60){ Lock-Room; $t=Get-Date; while((Get-Room) -lt $Need){ if(((Get-Date)-$t).TotalSeconds -gt $Wait){ "only $(Get-Room) GB of memory free, $Need needed: not started" | Out-Host; return $false }; Start-Sleep 5 }; return $true }
