param([string]$Tml = 'D:/Steam/steamapps/common/tModLoader', [switch]$CompileShader)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot/../..").Path
$output = Join-Path $repo '.vissandbox/thunder'
New-Item -ItemType Directory -Force -Path $output | Out-Null
if ($CompileShader) { & "$PSScriptRoot/compile.ps1" }
dotnet build "$repo/../KL/KL.csproj" -c Debug '-t:Compile;CopyFilesToOutputDirectory' -v:q *> "$output/build-kl.log"
if ($LASTEXITCODE) { Get-Content "$output/build-kl.log" -Tail 15; throw 'KL 编译失败。' }
dotnet build "$repo/伊蕾娜.csproj" -c Debug '-t:Compile;CopyFilesToOutputDirectory' '-p:BuildProjectReferences=false' -v:q *> "$output/build.log"
if ($LASTEXITCODE) { Get-Content "$output/build.log" -Tail 15; throw '模组编译失败。' }
$project = [xml]'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><LangVersion>latest</LangVersion><ImplicitUsings>enable</ImplicitUsings><EnableDefaultCompileItems>false</EnableDefaultCompileItems></PropertyGroup><ItemGroup /></Project>'
function Add-ThunderItem([string]$kind, [string]$path) {
    $node = $project.CreateElement($kind)
    $node.SetAttribute('Include', $path)
    $null = $project.SelectSingleNode('/Project/ItemGroup').AppendChild($node)
    return $node
}
foreach ($path in @("$Tml/tModLoader.dll", "$repo/bin/Debug/net8.0/伊蕾娜.dll", "$repo/bin/Debug/net8.0/KL.dll", "$repo/bin/Debug/net8.0/SilkyUIFramework.dll")) {
    $null = Add-ThunderItem Reference $path
}
$reference = Add-ThunderItem Reference "$Tml/Libraries/**/*.dll"
$reference.SetAttribute('Exclude', "$Tml/Libraries/Native/**;$Tml/Libraries/**/runtime*/**;$Tml/Libraries/**/*.resources.dll;$Tml/Libraries/tModCodeAssist/**")
$native = Add-ThunderItem None "$Tml/Libraries/Native/Windows/*.dll"
$native.SetAttribute('Link', '%(Filename)%(Extension)')
$native.SetAttribute('CopyToOutputDirectory', 'PreserveNewest')
foreach ($name in @('Rules','Bolt','Terrain','Renderer','Channel','Opening','Impact','Batch')) {
    $null = Add-ThunderItem Compile "$repo/ElainaModSkills/Skills/Lightning/Thunder$name.cs"
}
$null = Add-ThunderItem Compile "$repo/Tools/PlayerPosePreview/RunningAttackChecks.cs.txt"
$null = Add-ThunderItem Compile "$PSScriptRoot/Checks.cs.txt"
$null = Add-ThunderItem Compile "$PSScriptRoot/Targeting.cs.txt"
$null = Add-ThunderItem Compile "$PSScriptRoot/Frames.cs.txt"
$null = Add-ThunderItem Compile "$PSScriptRoot/Bloom.cs.txt"
$path = Join-Path $output 'Thunder.csproj'
$project.Save($path)
# FNA 不解码 WebP，这里只将现有预览的底图转为可读取的无损格式。
python -c "import sys; from PIL import Image; Image.open(sys.argv[1]).save(sys.argv[2])" "$PSScriptRoot/forest-day.webp" "$output/forest.png"
if ($LASTEXITCODE) { throw '森林底图格式转换失败。' }
dotnet run --project $path -c Release --verbosity quiet -- $repo $output $Tml
if ($LASTEXITCODE) { throw '天雷回归失败。' }
