$ErrorActionPreference = 'Stop'
$root = Split-Path -Path $PSScriptRoot -Parent
& node (Join-Path $PSScriptRoot 'export.mjs')
if ($LASTEXITCODE -ne 0) { throw '帧导出失败' }
Add-Type -AssemblyName System.IO.Compression
$memory = [System.IO.MemoryStream]::new()
$ora = [System.IO.Compression.ZipArchive]::new($memory, [System.IO.Compression.ZipArchiveMode]::Create, $true, [System.Text.Encoding]::UTF8)
function Add-PoseArchiveEntry([string]$path, [byte[]]$content) {
    $entry = $ora.CreateEntry($path, [System.IO.Compression.CompressionLevel]::NoCompression)
    $entry.LastWriteTime = [DateTimeOffset]::new(2026, 12, 14, 0, 0, 0, [TimeSpan]::Zero)
    $stream = $entry.Open()
    $stream.Write($content, 0, $content.Length)
    $stream.Dispose()
}
Add-PoseArchiveEntry 'mimetype' ([System.Text.Encoding]::ASCII.GetBytes('image/openraster'))
Add-PoseArchiveEntry 'stack.xml' ([System.IO.File]::ReadAllBytes((Join-Path $PSScriptRoot 'stack.xml')))
Add-PoseArchiveEntry 'mergedimage.png' ([System.IO.File]::ReadAllBytes((Join-Path $root '动作帧表.png')))
[xml]$stack = [System.IO.File]::ReadAllText((Join-Path $PSScriptRoot 'stack.xml'))
foreach ($layer in $stack.image.stack.layer) {
    $fileName = [System.IO.Path]::GetFileName($layer.src)
    Add-PoseArchiveEntry $layer.src ([System.IO.File]::ReadAllBytes((Join-Path $root ('分层/' + $fileName))))
}
$ora.Dispose()
[System.IO.File]::WriteAllBytes((Join-Path $root '动作帧表.ora'), $memory.ToArray())
$memory.Dispose()
& (Join-Path $PSScriptRoot 'review.ps1')
& python -X utf8 (Join-Path $PSScriptRoot 'verify.py')
if ($LASTEXITCODE -ne 0) { throw '导出文件校验失败' }
