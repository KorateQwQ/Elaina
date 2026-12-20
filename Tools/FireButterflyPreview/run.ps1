param([string]$TmlPath = 'D:/Steam/steamapps/common/tModLoader', [switch]$Compare, [switch]$Palette)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../..").Path
$kl = (Resolve-Path "$root/../KL").Path
$work = Join-Path $root '.vissandbox/fire-butterflies'
if ($Compare) { $work = Join-Path $root '.vissandbox/butterfly-glass' }
$options = @()
if ($Palette) {
    $Compare = $true
    $work = Join-Path $root '.vissandbox/butterfly-palette'
    $options += '--palette'
}
New-Item -ItemType Directory -Path "$work/frames", "$work/closeup" -Force | Out-Null
# Reuse the same FNA/Roslyn project and live KL compiler as the backbuffer probe.
$project = [xml]([IO.File]::ReadAllText("$root/Tools/BloomBackbufferPreview/Preview.csproj.txt"))
$project.Project.PropertyGroup.TargetFramework = 'net9.0'
foreach ($file in 'FireButterflyDrawing', 'FireButterflyTuning', 'ButterflySettings', 'FireTornadoButterfly', 'FireTornadoSparks') {
    $source = $project.CreateElement('Compile')
    $source.SetAttribute('Include', "$root/ElainaModSkills/Skills/Fire/$file.cs")
    [void]$project.Project.ItemGroup.AppendChild($source)
}
if ($Compare) {
    New-Item -ItemType Directory -Path "$work/swarm" -Force | Out-Null
    Copy-Item "$PSScriptRoot/Compare.cs.txt" "$work/Butterflies.cs"
} else {
    Copy-Item "$PSScriptRoot/Butterflies.cs.txt" "$work/Butterflies.cs"
}
$project.Save("$work/Preview.csproj")
Copy-Item "$root/Tools/BloomBackbufferPreview/Program.cs.txt" "$work/BloomPipeline.cs"
Copy-Item "$root/Tools/PurificationDewPreview/BloomReplay.cs.txt" "$work/BloomReplay.cs"
dotnet run --project "$work/Preview.csproj" -c Release '-p:StartupObject=ButterflyPreview' '-p:ImplicitUsings=enable' "-p:TmlPath=$TmlPath" -- $kl $work $root @options
if ($LASTEXITCODE) { throw 'FNA preview failed' }
if ($Palette) { python "$PSScriptRoot/palette.py" $work }
elseif ($Compare) { python "$PSScriptRoot/compare.py" $work }
else { python "$PSScriptRoot/animate.py" $work }
if ($LASTEXITCODE) { throw 'Animation export failed' }
