# Makes a pack fit for a computer without Unreal, build tools or administrator rights. Called by players\cook.ps1 and package.ps1, so every pack has it.
# 1. The Microsoft runtime next to the real program, the whole folder of Unreal's own app-local set. The starter (VailerMatch.exe at the root) skips its
#    "install the Microsoft runtime" question only when msvcp140_2.dll and vcruntime140_1.dll lie there and are at least 14.50.35719 (read from its code);
#    the build tools' own 14.44 set is too old for it.
# 2. Leaves out what only serves debugging: the Vulkan layers (the game uses Direct3D 12) and the Direct3D debug layer.
param([string]$Pack=(Join-Path $PSScriptRoot '..\Saved\Packed\Windows'))
$ErrorActionPreference='Stop'; $Pack=(Resolve-Path $Pack).Path; $E='C:\Program Files\Epic Games\UE_5.8\Engine'; $from="$E\Binaries\ThirdParty\AppLocalDependencies\Win64\x64\Microsoft.VC.CRT"; $to="$Pack\VailerMatch\Binaries\Win64"
if(-not (Test-Path "$to\VailerMatch.exe")){ throw "no pack in $Pack" }
$ver={ param($f) $i=(Get-Item $f).VersionInfo; New-Object Version $i.FileMajorPart,$i.FileMinorPart,$i.FileBuildPart,$i.FilePrivatePart }
$cl=Get-ChildItem 'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\*\bin\Hostx64\x64\cl.exe' | % { & $ver $_.FullName } | Sort-Object | Select-Object -Last 1
$need=New-Object Version 14,50,35719,0; $clr=New-Object Version ($cl.Major-5),$cl.Minor,$cl.Build,0; if($clr -gt $need){ $need=$clr }   # compiler 19.44 belongs to runtime 14.44
$dll=@(Get-ChildItem $from -Filter *.dll); foreach($n in 'msvcp140','msvcp140_1','msvcp140_2','vcruntime140','vcruntime140_1'){ if($dll.Name -notcontains "$n.dll"){ throw "missing in ${from}: $n.dll" } }
foreach($d in $dll){ $w=& $ver $d.FullName; if($w -lt $need){ throw "$($d.Name) $w is older than $need" }; if((Get-AuthenticodeSignature $d.FullName).Status -ne 'Valid'){ throw "$($d.Name): signature" }; Copy-Item $d.FullName $to -Force }
"runtime $w, $($dll.Count) files, next to the program (compiler $cl, needed $need)"
foreach($x in 'Engine\Binaries\ThirdParty\Vulkan','VailerMatch\Binaries\Win64\D3D12\x64\d3d12SDKLayers.dll'){ if(Test-Path "$Pack\$x"){ Remove-Item "$Pack\$x" -Recurse -Force; "left out: $x" } }
