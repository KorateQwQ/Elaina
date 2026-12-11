param(
    [string]$Tml,
    [string]$FrameStrip,
    [int]$Frames = 13,
    [string]$OutputName = 'syaro-run',
    [string]$ReviewName = '双向步态',
    [int]$FrameWidth = 40,
    [int]$FrameHeight = 56
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
if (-not $Tml) {
    [xml]$targets = Get-Content -LiteralPath (Join-Path $repo '../tModLoader.targets') -Raw
    $Tml = Split-Path -Parent $targets.Project.Import.Project
}

if (-not $FrameStrip) {
    $FrameStrip = Join-Path $repo 'Tools/PlayerPosePreview/最终成品/桐间纱路/跑步/桐间纱路_07-19.png'
}
$stripPath = (Resolve-Path -LiteralPath $FrameStrip).Path
$output = Join-Path $repo ".vissandbox/$OutputName"
[void](New-Item -ItemType Directory -Force -Path $output)
$project = [xml]'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings><EnableDefaultCompileItems>false</EnableDefaultCompileItems></PropertyGroup><ItemGroup /></Project>'
$items = $project.SelectSingleNode('/Project/ItemGroup')
foreach ($entry in @(
    @('Compile', (Join-Path $PSScriptRoot 'Preview.cs.txt')),
    @('Reference', (Join-Path $Tml 'Libraries/FNA/1.0.0/FNA.dll')),
    @('None', (Join-Path $Tml 'Libraries/Native/Windows/*.dll'))
)) {
    $item = $project.CreateElement($entry[0])
    $item.SetAttribute('Include', $entry[1])
    if ($entry[0] -eq 'None') {
        $item.SetAttribute('Link', '%(Filename)%(Extension)')
        $item.SetAttribute('CopyToOutputDirectory', 'PreserveNewest')
    }
    [void]$items.AppendChild($item)
}
$projectPath = Join-Path $output 'Preview.csproj'
$project.Save($projectPath)
dotnet run --project $projectPath -c Release --verbosity quiet -- $stripPath $output $Frames $ReviewName $FrameWidth $FrameHeight
if ($LASTEXITCODE -ne 0) { throw "纱路动作帧条 FNA 检查失败，进程退出码为 $LASTEXITCODE。" }
