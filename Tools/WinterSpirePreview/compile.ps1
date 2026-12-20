$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../..").Path
$stage = "$root/.vissandbox/winter-spire/compile-$([Guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Force "$stage/Content" | Out-Null
Copy-Item -LiteralPath "$root/../KL/Effects/XNBCompiler.exe" -Destination $stage
Get-ChildItem -LiteralPath "$root/../KL/Effects" -Filter '*.dll' | Copy-Item -Destination $stage
Copy-Item -LiteralPath "$root/Effects/Content/WinterSpire.fx" -Destination "$stage/Content"
$info = [Diagnostics.ProcessStartInfo]::new()
$info.FileName = "$stage/XNBCompiler.exe"
$info.WorkingDirectory = $stage
$info.UseShellExecute = $false
$info.CreateNoWindow = $true
$info.RedirectStandardInput = $true
$info.RedirectStandardOutput = $true
$info.RedirectStandardError = $true
$proc = [Diagnostics.Process]::Start($info)
$stdout = $proc.StandardOutput.ReadToEndAsync()
$stderr = $proc.StandardError.ReadToEndAsync()
if (!$proc.WaitForExit(30000)) { $proc.Kill(); throw 'XNB compiler timeout' }
$stdout.Result | Set-Content "$stage/stdout.log"
$stderr.Result | Set-Content "$stage/stderr.log"
$proc.Dispose()
# 工具最后的 Console.ReadKey 不支持重定向；每次隔离工作目录，禁止复用旧产物。
$xnb = "$stage/Content/WinterSpire.xnb"
if (!(Test-Path -LiteralPath $xnb)) { Get-Content "$stage/logfile.txt" -Tail 12; throw 'No fresh WinterSpire.xnb' }
Copy-Item -LiteralPath $xnb -Destination "$root/Effects/Content" -Force
