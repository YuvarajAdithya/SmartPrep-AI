param(
    [ValidateSet('start','stop','status','logs','check')][string]$Action = 'status',
    [switch]$AI,
    [string]$Distribution = 'SmartPrep'
)
$ErrorActionPreference = 'Stop'
$projectPath = Split-Path $PSScriptRoot -Parent
if (-not (Test-Path -LiteralPath (Join-Path $projectPath '.env'))) {
    throw 'Create .env from .env.example and replace both passwords first. See README.'
}
$composeArgs = @('compose')
if ($AI) { $composeArgs += @('--profile','ai') }
switch ($Action) {
    'start'  { $composeArgs += @('up','-d','--build','--wait','--wait-timeout','180') }
    'stop'   { $composeArgs += @('stop') }
    'status' { $composeArgs += @('ps','--all') }
    'logs'   { $composeArgs += @('logs','--tail','100') }
    'check'  { $composeArgs += @('config','--quiet') }
}
if (Get-Command docker -ErrorAction SilentlyContinue) {
    Push-Location $projectPath
    try { & docker @composeArgs; $stackExit = $LASTEXITCODE } finally { Pop-Location }
} else {
    & wsl -d $Distribution -u root --exec systemctl start docker
    if ($LASTEXITCODE -ne 0) { throw 'Docker Engine could not start inside WSL.' }
    $linuxPath = (& wsl -d $Distribution -u root --exec wslpath -a $projectPath).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'The SmartPrep WSL environment is unavailable.' }
    & wsl -d $Distribution -u root --cd $linuxPath --exec env COMPOSE_PARALLEL_LIMIT=1 docker @composeArgs
    $stackExit = $LASTEXITCODE
    if ($stackExit -eq 0 -and $Action -eq 'start') {
        # A WSL-launched foreground process prevents idle shutdown of systemd-only services.
        # A Linux file lock prevents duplicate helpers; it exits when this stack stops.
        $runtimePath = Join-Path $projectPath '.runtime'
        New-Item -ItemType Directory -Force -Path $runtimePath | Out-Null
        $helperLog = Join-Path $runtimePath ('keepalive-' + [guid]::NewGuid().ToString('N'))
        # Let PowerShell pass native arguments, preserving spaces without embedding
        # literal quote characters in WSL's distribution name.
        $helperCommand = "& wsl.exe -d '" + $Distribution.Replace("'", "''") +
            "' -u root --cd '" + $linuxPath.Replace("'", "''") +
            "' --exec python3 scripts/keepalive.py; exit `$LASTEXITCODE"
        $encodedCommand = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($helperCommand))
        Start-Process -FilePath powershell.exe -WindowStyle Hidden -RedirectStandardOutput "$helperLog.out" -RedirectStandardError "$helperLog.err" -ArgumentList @(
            '-NoProfile', '-NonInteractive', '-EncodedCommand', $encodedCommand
        )
    }
}
if ($stackExit -ne 0) { throw "SmartPrep $Action failed with exit code $stackExit" }
if ($Action -eq 'start') { Write-Output 'SmartPrep: http://127.0.0.1:8085' }
