$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$neoHome = Join-Path $env:LOCALAPPDATA 'AION\neo4j\neo4j-community-5.26.35'
$neoBat = Join-Path $neoHome 'bin\neo4j.bat'
if (-not (Test-Path $neoBat)) {
    throw 'Neo4j is not installed. Run .\scripts\setup.ps1 first.'
}
$env:NEO4J_HOME = $neoHome
$listener = Get-NetTCPConnection -State Listen -LocalPort 7687 -ErrorAction SilentlyContinue
$neoProcess = Get-CimInstance Win32_Process | Where-Object {
    $_.Name -eq 'java.exe' -and $_.CommandLine -like "*$neoHome*"
} | Select-Object -First 1
if ($listener -and $neoProcess) {
    Write-Host 'Neo4j is already listening locally.'
    exit 0
}
if ($listener) { throw 'Port 7687 is already in use by a process outside this Neo4j installation.' }
$stdout = Join-Path $neoHome 'logs\console-stdout.log'
$stderr = Join-Path $neoHome 'logs\console-stderr.log'
$neoCommand = '"{0}" console' -f $neoBat
$serverProcess = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', $neoCommand) `
    -WorkingDirectory $neoHome -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput $stdout -RedirectStandardError $stderr
for ($attempt = 0; $attempt -lt 60; $attempt++) {
    Start-Sleep -Seconds 2
    $listener = Get-NetTCPConnection -State Listen -LocalPort 7687 -ErrorAction SilentlyContinue
    if ($listener) {
        Write-Host "Neo4j started (console process $($serverProcess.Id)); Bolt is listening locally. Logs: $neoHome\logs"
        exit 0
    }
    if ($serverProcess.HasExited) { break }
}
Get-Content $stderr -Tail 25 -ErrorAction SilentlyContinue
Get-Content $stdout -Tail 25 -ErrorAction SilentlyContinue
throw "Neo4j did not become ready. Review logs under $neoHome\logs."
