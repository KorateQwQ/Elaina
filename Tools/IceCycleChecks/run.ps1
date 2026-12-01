param([string]$Tml = 'D:/Steam/steamapps/common/tModLoader', [switch]$RayOnly, [switch]$IceActionOnly, [switch]$StatusOnly, [switch]$ShardbindOnly, [switch]$BuildupOnly, [switch]$ShardbindPose)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$modName = Split-Path $repo -Leaf
$output = Join-Path $repo '.vissandbox/ice-cycle-checks'
New-Item -ItemType Directory -Force -Path $output | Out-Null
foreach ($source in @("$repo/../KL/KL.csproj", "$repo/$modName.csproj")) {
    dotnet build $source -c Debug '-t:Compile;CopyFilesToOutputDirectory' '-p:BuildProjectReferences=false' -v:q *> "$output/build.log"
    if ($LASTEXITCODE -ne 0) { Get-Content "$output/build.log" -Tail 25; throw 'Compilation failed.' }
}
$project = [xml]'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><LangVersion>latest</LangVersion><ImplicitUsings>enable</ImplicitUsings><EnableDefaultCompileItems>false</EnableDefaultCompileItems></PropertyGroup><ItemGroup /></Project>'
$items = $project.SelectSingleNode('/Project/ItemGroup')
function Add-CheckItem([string]$kind, [string]$path) {
    $node = $project.CreateElement($kind)
    $node.SetAttribute('Include', $path)
    $null = $items.AppendChild($node)
    return $node
}
foreach ($path in @("$Tml/tModLoader.dll", "$repo/../KL/bin/Debug/net8.0/KL.dll", "$repo/bin/Debug/net8.0/$modName.dll", "$repo/../SilkyUIFramework/bin/Debug/net8.0/SilkyUIFramework.dll")) {
    $null = Add-CheckItem 'Reference' $path
}
$reference = Add-CheckItem 'Reference' "$Tml/Libraries/**/*.dll"
$reference.SetAttribute('Exclude', "$Tml/Libraries/Native/**;$Tml/Libraries/**/runtime*/**;$Tml/Libraries/**/*.resources.dll;$Tml/Libraries/tModCodeAssist/**")
$check = Add-CheckItem 'Compile' "$PSScriptRoot/Checks.cs.txt"
$check.SetAttribute('Link', 'Checks.cs')
$check = Add-CheckItem 'Compile' "$PSScriptRoot/WaterChecks.cs.txt"
$check.SetAttribute('Link', 'WaterChecks.cs')
$check = Add-CheckItem 'Compile' "$PSScriptRoot/IceConeActionChecks.cs.txt"
$check.SetAttribute('Link', 'IceConeActionChecks.cs')
$check = Add-CheckItem 'Compile' "$PSScriptRoot/QuickCastChecks.cs.txt"
$check.SetAttribute('Link', 'QuickCastChecks.cs')
$check = Add-CheckItem 'Compile' "$PSScriptRoot/ShardbindPoseChecks.cs.txt"
$check.SetAttribute('Link', 'ShardbindPoseChecks.cs')
$check = Add-CheckItem 'Compile' "$PSScriptRoot/StatusChecks.cs.txt"
$check.SetAttribute('Link', 'StatusChecks.cs')
$check = Add-CheckItem 'Compile' "$PSScriptRoot/ReticleChecks.cs.txt"
$check.SetAttribute('Link', 'ReticleChecks.cs')
$check = Add-CheckItem 'Compile' "$PSScriptRoot/ProjectionChecks.cs.txt"
$check.SetAttribute('Link', 'ProjectionChecks.cs')
$projectPath = Join-Path $output 'Checks.csproj'
$project.Save($projectPath)
$mode = if ($ShardbindPose) { '--shardbind-pose' } elseif ($BuildupOnly) { '--buildup' } elseif ($ShardbindOnly) { '--shardbind' } elseif ($StatusOnly) { '--status' } elseif ($IceActionOnly) { '--ice-action' } elseif ($RayOnly) { '--rays' } else { '--all' }
if ($ShardbindPose) { $env:PATH = "$Tml/Libraries/Native/Windows;$env:PATH" }
dotnet run --project $projectPath --configuration Release --verbosity quiet -- $repo $mode *> "$output/checks.log"
if ($LASTEXITCODE -ne 0) { Get-Content "$output/checks.log" -Tail 20; throw 'Ice cycle checks failed.' }
Get-Content "$output/checks.log" -Tail 1
