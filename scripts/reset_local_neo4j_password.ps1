$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$neoHome = Join-Path $env:LOCALAPPDATA 'AION\neo4j\neo4j-community-5.26.35'
$configPath = Join-Path $neoHome 'conf\neo4j.conf'
$envFile = Join-Path $root '.env'
$settings = ConvertFrom-StringData ([System.IO.File]::ReadAllText($envFile))
$password = $settings['NEO4J_PASSWORD']
if (-not $password) { throw 'NEO4J_PASSWORD is missing from local .env.' }
if (-not (Test-Path (Join-Path $neoHome 'bin\neo4j.bat'))) { throw 'Local Neo4j installation was not found.' }

$confBackup = Join-Path $env:TEMP "aion-neo4j.conf.$PID.backup"
$helperFile = Join-Path $env:TEMP "aion-neo4j-password-reset.$PID.py"
$recoveryStdout = Join-Path $env:TEMP "aion-neo4j-reset.$PID.stdout.log"
$recoveryStderr = Join-Path $env:TEMP "aion-neo4j-reset.$PID.stderr.log"
$helperStdout = Join-Path $env:TEMP "aion-neo4j-password-reset.$PID.stdout.log"
$helperStderr = Join-Path $env:TEMP "aion-neo4j-password-reset.$PID.stderr.log"
$wasRunning = [bool](Get-NetTCPConnection -State Listen -LocalPort 7687 -ErrorAction SilentlyContinue)
$restartNeeded = $false
$resetSucceeded = $false

try {
    if ($wasRunning) { & (Join-Path $PSScriptRoot 'stop.ps1') }
    Copy-Item -LiteralPath $configPath -Destination $confBackup

    $lines = Get-Content -LiteralPath $configPath | Where-Object {
        $_ -notmatch '^\s*(dbms\.security\.auth_enabled|server\.default_listen_address|server\.bolt\.listen_address|server\.http\.listen_address)\s*[:=]'
    }
    $temporaryConfig = ($lines -join "`n") + "`n" + (@(
        'dbms.security.auth_enabled=false'
        'server.default_listen_address=127.0.0.1'
        'server.bolt.listen_address=127.0.0.1:7687'
        'server.http.listen_address=127.0.0.1:7474'
    ) -join "`n")
    [System.IO.File]::WriteAllText($configPath, $temporaryConfig + "`n", [System.Text.UTF8Encoding]::new($false))
    $restartNeeded = $true

    $python = @'
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase

root = Path(sys.argv[1])
load_dotenv(root / ".env", override=True)
password = os.environ["NEO4J_PASSWORD"]
uri = os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687")
with GraphDatabase.driver(uri) as driver:
    driver.verify_connectivity()
    with driver.session(database="system") as session:
        session.run(
            "ALTER USER neo4j SET PASSWORD $newPassword CHANGE NOT REQUIRED",
            newPassword=password,
        ).consume()
print("Neo4j user password updated.")
'@
    [System.IO.File]::WriteAllText($helperFile, $python, [System.Text.UTF8Encoding]::new($false))
    $neoBat = Join-Path $neoHome 'bin\neo4j.bat'
    $neoCommand = '"{0}" console' -f $neoBat
    $env:NEO4J_HOME = $neoHome
    $server = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', $neoCommand) `
        -WorkingDirectory $neoHome -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput $recoveryStdout -RedirectStandardError $recoveryStderr

    $ready = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        Start-Sleep -Seconds 2
        $listeners = Get-NetTCPConnection -State Listen -LocalPort 7687 -ErrorAction SilentlyContinue
        $nonLoopback = @($listeners | Where-Object { $_.LocalAddress -notin @('127.0.0.1', '::1') })
        if ($nonLoopback.Count -gt 0) { throw 'Temporary Bolt listener escaped the loopback-only bind.' }
        if ($listeners) { $ready = $true; break }
        if ($server.HasExited) {
            $startupLog = @((Get-Content $recoveryStdout -Tail 12 -ErrorAction SilentlyContinue) +
                (Get-Content $recoveryStderr -Tail 12 -ErrorAction SilentlyContinue)) -join "`n"
            throw "Neo4j recovery startup process exited early. $startupLog"
        }
    }
    if (-not $ready) {
        $startupLog = @((Get-Content $recoveryStdout -Tail 12 -ErrorAction SilentlyContinue) +
            (Get-Content $recoveryStderr -Tail 12 -ErrorAction SilentlyContinue)) -join "`n"
        throw "Neo4j did not start on the temporary loopback-only listener. $startupLog"
    }

    $pyLauncher = (Get-Command py -ErrorAction Stop).Source
    $helperProcess = Start-Process -FilePath $pyLauncher `
        -ArgumentList @('"' + $helperFile + '"', '"' + $root + '"') `
        -WorkingDirectory $root -WindowStyle Hidden -PassThru -Wait `
        -RedirectStandardOutput $helperStdout -RedirectStandardError $helperStderr
    if ($helperProcess.ExitCode -ne 0) {
        $helperLog = @((Get-Content $helperStdout -Tail 10 -ErrorAction SilentlyContinue) +
            (Get-Content $helperStderr -Tail 10 -ErrorAction SilentlyContinue)) -join "`n"
        throw "Neo4j password update failed (Python exit $($helperProcess.ExitCode)). $helperLog"
    }
    Get-Content $helperStdout
    $resetSucceeded = $true
}
finally {
    if ($restartNeeded) {
        if (Get-NetTCPConnection -State Listen -LocalPort 7687 -ErrorAction SilentlyContinue) {
            & (Join-Path $PSScriptRoot 'stop.ps1')
        }
        if (Test-Path $confBackup) {
            Copy-Item -LiteralPath $confBackup -Destination $configPath -Force
            Remove-Item -LiteralPath $confBackup -Force
        }
        & (Join-Path $PSScriptRoot 'start.ps1')
    }
    Remove-Item -LiteralPath $helperFile -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $recoveryStdout,$recoveryStderr,$helperStdout,$helperStderr -Force -ErrorAction SilentlyContinue
}

if ($resetSucceeded) { Write-Host 'Neo4j password reset, authentication restored, and database restarted.' }
