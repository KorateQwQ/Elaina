$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot/../..").Path
$compiler = Join-Path $repo '.vissandbox/thunder/compiler'
$content = Join-Path $compiler 'Content'
New-Item -ItemType Directory -Force -Path $content | Out-Null
Get-ChildItem -Path "$repo/../KL/Effects/*" -Include 'XNBCompiler.exe','*.dll' -File |
    Copy-Item -Destination $compiler -Force
Copy-Item -LiteralPath "$repo/Effects/Content/HeavenlyThunder.fx" -Destination $content -Force
$runner = Join-Path $compiler 'CompileSheet.exe'
& "$env:WINDIR/Microsoft.NET/Framework/v4.0.30319/csc.exe" /nologo /platform:x86 "/out:$runner" (Join-Path $repo 'Tools/ShardbindPreview/CompileSheet.cs.txt')
if ($LASTEXITCODE) { throw '无法编译 XNA 构建入口。' }
Push-Location $compiler
try {
    & $runner (Join-Path $compiler 'XNBCompiler.exe') (Join-Path $content 'HeavenlyThunder.fx') $content
    if ($LASTEXITCODE) { throw '天雷 FX 编译失败。' }
    Copy-Item -LiteralPath "$content/HeavenlyThunder.xnb" -Destination "$repo/Effects/Content" -Force
} finally { Pop-Location }
