param([string]$OutputDir = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
& node (Join-Path $PSScriptRoot 'export.cjs') $OutputDir
if ($LASTEXITCODE -ne 0) { throw '导出失败' }
& python -X utf8 (Join-Path $PSScriptRoot 'verify.py') $OutputDir
if ($LASTEXITCODE -ne 0) { throw '文件回读校验失败' }
