param(
    [string]$OutputDir = (Split-Path -Parent $PSScriptRoot),
    [string]$FramesDir = (Join-Path $env:TEMP ('FurinaFrames-' + [guid]::NewGuid().ToString('N')))
)
$ErrorActionPreference = 'Stop'
$runtime = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules'
if (Test-Path -LiteralPath (Join-Path $runtime 'sharp')) {
    $env:NODE_PATH = (@($env:NODE_PATH, $runtime) | Where-Object { $_ }) -join [IO.Path]::PathSeparator
}
$dest = [IO.Path]::GetFullPath($OutputDir, $PWD.Path)
$frames = [IO.Path]::GetFullPath($FramesDir, $PWD.Path)
Write-Output "逐帧输出 $frames"
& node (Join-Path $PSScriptRoot 'render.mjs') $frames
if ($LASTEXITCODE -ne 0) { throw '逐帧渲染失败' }
& node (Join-Path $PSScriptRoot 'encode.mjs') $frames $dest
if ($LASTEXITCODE -ne 0) { throw '动画编码失败' }
& python -X utf8 (Join-Path $PSScriptRoot 'verify.py') $frames $dest
if ($LASTEXITCODE -ne 0) { throw '动画校验失败' }
