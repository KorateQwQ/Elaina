param([string]$TmlPath='D:/Steam/steamapps/common/tModLoader')
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$kl=(Resolve-Path (Join-Path $root '../KL')).Path
$work=Join-Path $root '.vissandbox/fire-ribbon-study'
& "$PSScriptRoot/../FireTornadoLookPreview/compile-mantle.ps1"
$content=Join-Path $work 'compiler/Content'
New-Item -Force -ItemType Directory $content | Out-Null
Copy-Item "$root/Effects/Content/FireTornadoMantle.xnb" "$content/FireRibbon.xnb" -Force
Copy-Item "$PSScriptRoot/Preview.csproj.txt" "$work/Preview.csproj" -Force
Copy-Item "$PSScriptRoot/Preview.cs.txt" "$work/Preview.cs" -Force
Copy-Item "$PSScriptRoot/../BloomBackbufferPreview/Program.cs.txt" "$work/Pipeline.cs" -Force
dotnet run --project "$work/Preview.csproj" "-p:TmlPath=$TmlPath" -- $root $kl $work
if($LASTEXITCODE){throw 'FNA export failed'}
python "$PSScriptRoot/compose.py" $work
if($LASTEXITCODE){throw 'Preview assembly failed'}

