# Final package: Saved\Packed\Windows -> VailerTransfer\package\unreal.zip (contents at the root), checked by unpacking and comparing every file, split into parts of at most 380 MB.
$ErrorActionPreference='Stop'; $r=(Resolve-Path "$PSScriptRoot\..\..").Path; $src="$r\VailerMatch\Saved\Packed\Windows"; $out="$r\VailerTransfer\package"; $chk="$r\VailerMatch\Saved\package-check"; $zip="$out\unreal.zip"
Add-Type -A System.IO.Compression,System.IO.Compression.FileSystem; New-Item -ItemType Directory -Force $out | Out-Null
if(Test-Path $zip){ throw "exists already: $zip" }; if(Test-Path $chk){ throw "exists already: $chk" }
& "$PSScriptRoot\runtime.ps1" $src
$all=Get-ChildItem $src -Recurse -File; $files=@($all | ? { $p=$_.FullName.Substring($src.Length+1); $p -notmatch '(^|\\)Saved\\' -and $p -notmatch '\.(pdb|log|dmp|csv)$' -and $_.Name -notmatch '^Manifest' })
"left out: $(($all.Count)-$files.Count) files, " + ((($all | ? { $files -notcontains $_ }) | Group-Object { $p=$_.FullName.Substring($src.Length+1); if($p -match 'Saved\\'){'Saved folders'}else{$_.Name} } | % { "$($_.Name) $($_.Count)" }) -join ', ')
$badn=@($files | ? { ($_.FullName.Substring($src.Length+1) -replace '\\','') -match '[^A-Za-z0-9_.\-]' }); if($badn){ throw "names: $($badn.Name -join ', ')" }
$top=@($files | % { ($_.FullName.Substring($src.Length+1) -split '\\')[0] } | Select-Object -Unique); "at the root: $($top -join ', ')"
# names inside the containers
foreach($f in $files | ? Extension -in '.utoc','.pak'){ $b=[Text.Encoding]::GetEncoding(28591).GetString([IO.File]::ReadAllBytes($f.FullName)); foreach($w in 'MHTest','Mocap','MetaHuman'){ "$($f.Name): $w $(([regex]::Matches($b,$w)).Count)" }; $b=$null }
$z=[IO.Compression.ZipFile]::Open($zip,'Create')
foreach($f in $files){ $lv=if($f.Extension -in '.ucas','.pak'){'NoCompression'}else{'Optimal'}; [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z,$f.FullName,$f.FullName.Substring($src.Length+1).Replace('\','/'),[IO.Compression.CompressionLevel]$lv) }; $z.Dispose()
[IO.Compression.ZipFile]::ExtractToDirectory($zip,$chk); $got=@(Get-ChildItem $chk -Recurse -File); $diff=@($files | ? { $q=$_.FullName.Replace($src,$chk); -not (Test-Path $q) -or (Get-FileHash $q).Hash -ne (Get-FileHash $_.FullName).Hash })
"unpacked: $($got.Count) of $($files.Count) files, different: $($diff.Count)"; if($diff -or $got.Count -ne $files.Count){ throw 'check failed' }
$part=380MB; $buf=New-Object byte[] 4MB; $in=[IO.File]::OpenRead($zip); $n=0
while($in.Position -lt $in.Length){ $n++; $o=[IO.File]::Create(("{0}.{1:000}" -f $zip,$n)); $left=$part; while($left -gt 0 -and ($k=$in.Read($buf,0,[Math]::Min($buf.Length,$left))) -gt 0){ $o.Write($buf,0,$k); $left-=$k }; $o.Close() }; $in.Close()
$sha=[Security.Cryptography.SHA256]::Create(); $parts=@(Get-ChildItem $out -Filter 'unreal.zip.0*' | Sort-Object Name); foreach($p in $parts){ $b=[IO.File]::ReadAllBytes($p.FullName); [void]$sha.TransformBlock($b,0,$b.Length,$null,0) }; [void]$sha.TransformFinalBlock(@(),0,0)
$j=([BitConverter]::ToString($sha.Hash) -replace '-','').ToLower(); $h=(Get-FileHash $zip).Hash.ToLower(); "parts joined give the same sha256: $($j -eq $h)"; if($j -ne $h){ throw 'parts wrong' }
$l=@("unreal.zip $((Get-Item $zip).Length) bytes sha256 $h","unpacked $(($files|Measure-Object Length -Sum).Sum) bytes, $($files.Count) files",'') + @($parts | % { "$($_.Name) $($_.Length) bytes sha256 $((Get-FileHash $_.FullName).Hash.ToLower())" })
[IO.File]::WriteAllLines("$out\package.txt",$l); $l