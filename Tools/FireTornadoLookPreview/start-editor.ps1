param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot/../..").Path
$work = Join-Path $repo '.vissandbox/fire-tornado-look/live'
$addressFile = Join-Path $work 'out/live-url.txt'
$address = $null
if (Test-Path -LiteralPath $addressFile) {
    $previous = [uri](Get-Content -Raw -LiteralPath $addressFile)
    $listener = Get-NetTCPConnection -State Listen -LocalAddress 127.0.0.1 -LocalPort $previous.Port -ErrorAction SilentlyContinue
    if ($listener -and (Get-Process -Id $listener.OwningProcess).Path -eq "$work\bin\Debug\net9.0\Preview.exe".Replace('/','\')) { $address = $previous.AbsoluteUri }
}
if (!$address) {
    New-Item -ItemType Directory -Force -Path $work | Out-Null
    $start = [DateTime]::UtcNow
    $shell = (Get-Process -Id $PID).Path
    $runner = Start-Process -FilePath $shell -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"' + $PSScriptRoot + '\run.ps1"'),'-Live') -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$work/live.log" -RedirectStandardError "$work/live-errors.log"
    do {
        Start-Sleep -Milliseconds 200
        if ($runner.HasExited) { throw ((Get-Content -LiteralPath "$work/live.log","$work/live-errors.log" -Tail 14) -join "`n") }
        if ((Test-Path -LiteralPath $addressFile) -and (Get-Item -LiteralPath $addressFile).LastWriteTimeUtc -ge $start) { $address = (Get-Content -Raw -LiteralPath $addressFile) }
    } while (!$address)
}
if (!$NoBrowser) { Start-Process $address }
$address
