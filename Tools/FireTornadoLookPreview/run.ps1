param([string]$TmlPath = 'D:/Steam/steamapps/common/tModLoader', [switch]$Butterflies, [switch]$Live, [switch]$CheckDefaults, [switch]$BenchmarkButterflies, [switch]$Opening, [switch]$ShellBurst, [switch]$BakeShell, [switch]$NightFinale)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$kl = (Resolve-Path (Join-Path $root '../KL')).Path
$work = Join-Path $root '.vissandbox/fire-tornado-look'
if ($Live) { $work = Join-Path $work 'live' }
New-Item -ItemType Directory -Path $work -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'Preview.csproj.txt') -Destination (Join-Path $work 'Preview.csproj')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'Program.cs.txt') -Destination (Join-Path $work 'Program.cs')
$options = @()
$out = Join-Path $work 'out'
if ($BakeShell) { $options += '--bake-shell' }
if ($ShellBurst) { $options += '--shell-burst' }
if ($Opening) { $options += '--opening' }
if ($NightFinale) { $Butterflies = $true; $options += '--night-finale' }
if ($Butterflies -or $BenchmarkButterflies) { $options += '--butterflies' }
if ($BenchmarkButterflies) { $options += '--benchmark-butterflies' }
if ($Live) { $options += '--live' }
if ($CheckDefaults) { $options += '--check-defaults' }
dotnet run --project (Join-Path $work 'Preview.csproj') "-p:TmlPath=$TmlPath" "-p:KLPath=$kl" "-p:ElainaPath=$root" -- $kl $out $root @options
if ($LASTEXITCODE -ne 0) { throw "Preview failed: $LASTEXITCODE" }
if ($BakeShell) {
    python "$PSScriptRoot/bake-shell.py" "$work/out/shell" $root $kl
    if ($LASTEXITCODE -ne 0) { throw 'Shell baking failed' }
}
if ($ShellBurst -or $Opening) {
    python "$PSScriptRoot/shell-burst.py" "$out/shell"
    if ($LASTEXITCODE -ne 0) { throw 'Shell animation export failed' }
}
if ($Butterflies -and !$Live -and !$BenchmarkButterflies) {
    if ($NightFinale) { python "$PSScriptRoot/finale.py" "$out/finale/night" --night }
    else { python "$PSScriptRoot/finale.py" "$out/finale" }
    if ($LASTEXITCODE -ne 0) { throw 'Butterfly animation export failed' }
}
