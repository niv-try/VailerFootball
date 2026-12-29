# Source, Config and Tools (no recordings, no binaries) as VailerTransfer\package\source.zip; an earlier one is replaced. Adds its size and sha256 to package.txt.
$r = 'C:\Users\liamm\Documents\Unreal Projects'; $v = "$r\VailerMatch"; $z = "$r\VailerTransfer\package\source.zip"; $t = "$z.new"
$f = @(Get-ChildItem "$v\Source", "$v\Config", "$v\Tools" -Recurse -File | Where-Object { $_.Extension -notin '.rec', '.gz', '.exe', '.dll', '.pdb', '.zip' -and $_.FullName -notmatch '__pycache__' })
$f += @(Get-Item "$v\VailerMatch.uproject", "$v\VailerLite.uproject", "$v\README.md")
Add-Type -A System.IO.Compression, System.IO.Compression.FileSystem
$a = [IO.Compression.ZipFile]::Open($t, 'Create')
foreach ($q in $f) { [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($a, $q.FullName, $q.FullName.Substring($v.Length + 1).Replace('\', '/')) }
$a.Dispose(); $a = [IO.Compression.ZipFile]::OpenRead($t); $n = $a.Entries.Count; $a.Dispose()
if ($n -ne $f.Count) { throw "only $n of $($f.Count) files" }
Move-Item $t $z -Force
$l = "source.zip $((Get-Item $z).Length) bytes sha256 $((Get-FileHash $z).Hash.ToLower())"
$p = "$r\VailerTransfer\package\package.txt"; [IO.File]::WriteAllLines($p, @(Get-Content $p | Where-Object { $_ -notmatch '^source\.zip' }) + $l); $l; "$n files"
