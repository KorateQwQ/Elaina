param(
    [string]$OutputDir = (Split-Path -Parent $PSScriptRoot),
    [switch]$CompareOriginal
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$runtime = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
if (Test-Path -LiteralPath (Join-Path $runtime 'sharp')) {
    $env:NODE_PATH = (@($env:NODE_PATH,$runtime) | Where-Object { $_ }) -join [IO.Path]::PathSeparator
}
$dest = [IO.Path]::GetFullPath($OutputDir, $PWD.Path)
$work = Join-Path $env:TEMP ('FurinaSquat-' + [guid]::NewGuid().ToString('N'))
$frames = Join-Path $work '逐帧'
$preview = Join-Path $work '试播'
$encoder = Join-Path $PSScriptRoot '../../../背面动作/源文件/encode.mjs'
$verify = Join-Path $PSScriptRoot 'verify.py'
$compare = @()
if ($CompareOriginal) { $compare = @((Join-Path $PSScriptRoot '../../循环_透明.webp')) }
node (Join-Path $PSScriptRoot 'render.mjs') $work
node $encoder $frames $preview
python -B -X utf8 $verify $work @compare
# 只发布验证过的成品。逐帧目录排除 GIF 调色板和编码器的索引缓存。
foreach ($name in @('关键帧','逐帧','试播')) {
    $target = Join-Path $dest $name
    [void][IO.Directory]::CreateDirectory($target)
    foreach ($file in (Get-ChildItem -LiteralPath (Join-Path $work $name) -File)) {
        if ($file.Name -eq 'gif.json' -or $file.Name -like 'idx-*') { continue }
        $to = Join-Path $target $file.Name
        Copy-Item -LiteralPath $file.FullName -Destination $to -Force
        if ((Get-FileHash -LiteralPath $to).Hash -ne (Get-FileHash -LiteralPath $file.FullName).Hash) {
            throw "复制后内容不符 $to"
        }
    }
}
Write-Output "已导出 $dest"
Write-Output "临时编码目录 $work"
