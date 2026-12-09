param([string]$Tml)
$ErrorActionPreference = 'Stop'
$character = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$repo = (Resolve-Path -LiteralPath (Join-Path $character '../../../..')).Path
if (-not $Tml) {
    [xml]$targets = Get-Content -Raw -LiteralPath (Join-Path $repo '../tModLoader.targets')
    $Tml = Split-Path -Parent $targets.Project.Import.Project
}
$output = [IO.Directory]::CreateDirectory((Join-Path $repo '.vissandbox/syaro-seat')).FullName
$projectPath = Join-Path $output 'PosePreview.csproj'
$project = [xml]'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><EnableDefaultCompileItems>false</EnableDefaultCompileItems></PropertyGroup><ItemGroup><Compile/><Reference/><None Link="%(Filename)%(Extension)" CopyToOutputDirectory="PreserveNewest"/></ItemGroup></Project>'
$project.SelectSingleNode('//Compile').SetAttribute('Include', (Join-Path $PSScriptRoot 'Preview.cs.txt'))
$project.SelectSingleNode('//Reference').SetAttribute('Include', (Join-Path $Tml 'Libraries/FNA/1.0.0/FNA.dll'))
$project.SelectSingleNode('//None').SetAttribute('Include', (Join-Path $Tml 'Libraries/Native/Windows/*.dll'))
$project.Save($projectPath)
dotnet run --project $projectPath -c Release --verbosity quiet -- $character $output
if ($LASTEXITCODE -ne 0) { throw "纱路动作预览退出码为 $LASTEXITCODE。" }
