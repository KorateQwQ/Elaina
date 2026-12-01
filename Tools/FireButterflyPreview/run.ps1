param([string]$TmlPath = 'D:/Steam/steamapps/common/tModLoader')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../..").Path
$kl = (Resolve-Path "$root/../KL").Path
$work = Join-Path $root '.vissandbox/fire-butterflies'
New-Item -ItemType Directory -Path "$work/frames", "$work/closeup" -Force | Out-Null
# Reuse the same FNA/Roslyn project and live KL compiler as the backbuffer probe.
$project = [xml]([IO.File]::ReadAllText("$root/Tools/BloomBackbufferPreview/Preview.csproj.txt"))
$project.Project.PropertyGroup.TargetFramework = 'net9.0'
$project.Save("$work/Preview.csproj")
Copy-Item "$root/Tools/BloomBackbufferPreview/Program.cs.txt" "$work/BloomPipeline.cs"
Copy-Item "$root/Tools/PurificationDewPreview/BloomReplay.cs.txt" "$work/BloomReplay.cs"
Copy-Item "$PSScriptRoot/Butterflies.cs.txt" "$work/Butterflies.cs"
dotnet run --project "$work/Preview.csproj" -c Release '-p:StartupObject=ButterflyPreview' '-p:ImplicitUsings=enable' "-p:TmlPath=$TmlPath" -- $kl $work
if ($LASTEXITCODE) { throw 'FNA preview failed' }
python "$PSScriptRoot/animate.py" $work
if ($LASTEXITCODE) { throw 'Animation export failed' }
