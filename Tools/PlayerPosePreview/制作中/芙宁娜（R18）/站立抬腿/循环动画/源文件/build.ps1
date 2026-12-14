param([string]$OutputDir = (Split-Path -Parent $PSScriptRoot))
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($OutputDir)
& node (Join-Path $PSScriptRoot 'export.mjs') $root
if ($LASTEXITCODE -ne 0) { throw '帧绘制或动作检查失败' }
$memory=[IO.MemoryStream]::new()
$zip=[IO.Compression.ZipArchive]::new($memory,[IO.Compression.ZipArchiveMode]::Create,$true,[Text.Encoding]::UTF8)
function Add-StandEntry([string]$name,[byte[]]$data) {
    $entry=$zip.CreateEntry($name,[IO.Compression.CompressionLevel]::NoCompression)
    $entry.LastWriteTime=[DateTimeOffset]::new(2026,12,14,0,0,0,[TimeSpan]::Zero)
    $stream=$entry.Open()
    $stream.Write($data,0,$data.Length)
    $stream.Dispose()
}
Add-StandEntry 'mimetype' ([Text.Encoding]::ASCII.GetBytes('image/openraster'))
$stackFile=Join-Path $root '源文件/stack.xml'
Add-StandEntry 'stack.xml' ([IO.File]::ReadAllBytes($stackFile))
[xml]$stack=[IO.File]::ReadAllText($stackFile)
foreach($layer in $stack.image.stack.layer){
    $disk=Join-Path $root ('分层/'+[IO.Path]::GetFileName($layer.src))
    Add-StandEntry $layer.src ([IO.File]::ReadAllBytes($disk))
}
$atlas=[IO.File]::ReadAllBytes((Join-Path $root '动作帧表.png'))
Add-StandEntry 'mergedimage.png' $atlas
Add-StandEntry 'Thumbnails/thumbnail.png' $atlas
$zip.Dispose()
[IO.File]::WriteAllBytes((Join-Path $root '动作帧表.ora'),$memory.ToArray())
$memory.Dispose()
& (Join-Path $PSScriptRoot 'review.ps1') $root
& python -X utf8 (Join-Path $PSScriptRoot 'verify.py') $root
if ($LASTEXITCODE -ne 0) { throw '文件回读校验失败' }
