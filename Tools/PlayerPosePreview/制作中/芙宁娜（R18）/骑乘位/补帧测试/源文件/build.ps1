param([string]$OutputDir = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath($OutputDir, $PWD.Path)
& node (Join-Path $PSScriptRoot 'export.mjs') $root
if ($LASTEXITCODE -ne 0) { throw '导出失败' }
$archive = [IO.MemoryStream]::new()
$ora = [IO.Compression.ZipArchive]::new($archive, [IO.Compression.ZipArchiveMode]::Create, $true, [Text.Encoding]::UTF8)
function Add-BackPoseEntry([string]$entryName, [byte[]]$content) {
    $entry = $ora.CreateEntry($entryName, [IO.Compression.CompressionLevel]::NoCompression)
    $entry.LastWriteTime = [DateTimeOffset]::new(2026,12,14,0,0,0,[TimeSpan]::Zero)
    $stream = $entry.Open()
    $stream.Write($content, 0, $content.Length)
    $stream.Dispose()
}
Add-BackPoseEntry 'mimetype' ([Text.Encoding]::ASCII.GetBytes('image/openraster'))
$stackFile = Join-Path $root '源文件/stack.xml'
Add-BackPoseEntry 'stack.xml' ([IO.File]::ReadAllBytes($stackFile))
Add-BackPoseEntry 'mergedimage.png' ([IO.File]::ReadAllBytes((Join-Path $root '动作帧表.png')))
[xml]$stack = [IO.File]::ReadAllText($stackFile)
foreach ($layer in $stack.image.stack.layer) {
    $name = [IO.Path]::GetFileName($layer.src)
    Add-BackPoseEntry $layer.src ([IO.File]::ReadAllBytes((Join-Path $root ('分层/'+$name))))
}
$ora.Dispose()
[IO.File]::WriteAllBytes((Join-Path $root '动作帧表.ora'), $archive.ToArray())
$archive.Dispose()
& python -X utf8 (Join-Path $PSScriptRoot 'verify.py') $root
if ($LASTEXITCODE -ne 0) { throw '动作校验失败' }
