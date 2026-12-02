param([string]$TmlPath='D:/Steam/steamapps/common/tModLoader')
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$kl=(Resolve-Path (Join-Path $root '../KL')).Path
$work=Join-Path $root '.vissandbox/fire-ribbon-study'
$stage=Join-Path $work 'compiler'
$content=Join-Path $stage 'Content'
New-Item -Force -ItemType Directory $content | Out-Null
Copy-Item "$kl/Effects/XNBCompiler.exe" $stage -Force
Get-ChildItem "$kl/Effects" -Filter '*.dll' | Copy-Item -Destination $stage -Force
Copy-Item "$PSScriptRoot/FireRibbon.fx" $content -Force
$xnb=Join-Path $content 'FireRibbon.xnb'
if(Test-Path -LiteralPath $xnb){Remove-Item -LiteralPath $xnb}
$log=Join-Path $work 'compile.log'
$info=New-Object System.Diagnostics.ProcessStartInfo
$info.FileName=Join-Path $stage 'XNBCompiler.exe'; $info.WorkingDirectory=$stage
$info.UseShellExecute=$false; $info.CreateNoWindow=$true
$info.RedirectStandardInput=$true; $info.RedirectStandardOutput=$true; $info.RedirectStandardError=$true
$p=[Diagnostics.Process]::Start($info); $stdout=$p.StandardOutput.ReadToEndAsync(); $stderr=$p.StandardError.ReadToEndAsync()
if(!$p.WaitForExit(30000)){$p.Kill();throw 'Shader compiler timed out'}
$stdout.Result | Set-Content $log; $stderr.Result | Set-Content "$work/compile-errors.log"; $p.Dispose()
if(!(Test-Path -LiteralPath $xnb)){Get-Content "$stage/logfile.txt" -Tail 10; throw 'No fresh FireRibbon.xnb'}
Copy-Item "$PSScriptRoot/Preview.csproj.txt" "$work/Preview.csproj" -Force
Copy-Item "$PSScriptRoot/Preview.cs.txt" "$work/Preview.cs" -Force
Copy-Item "$PSScriptRoot/../BloomBackbufferPreview/Program.cs.txt" "$work/Pipeline.cs" -Force
dotnet run --project "$work/Preview.csproj" "-p:TmlPath=$TmlPath" -- $root $kl $work
if($LASTEXITCODE){throw 'FNA export failed'}
python "$PSScriptRoot/compose.py" $work
if($LASTEXITCODE){throw 'Preview assembly failed'}

