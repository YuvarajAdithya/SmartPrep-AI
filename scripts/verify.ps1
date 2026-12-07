param(
    [ValidateSet('integration','accounts','ai','judge','isolation','firstboot')][string]$Check = 'integration',
    [string]$Distribution = 'SmartPrep'
)
$ErrorActionPreference = 'Stop'
$projectPath = Split-Path $PSScriptRoot -Parent
$linuxPath = (& wsl -d $Distribution -u root --exec wslpath -a $projectPath).Trim()
if ($LASTEXITCODE -ne 0) { throw 'The SmartPrep WSL environment is unavailable.' }
$prefix = @('-d',$Distribution,'-u','root','--cd',$linuxPath,'--exec')
switch ($Check) {
    'integration' {
        # The actual test creates and drops only randomized disposable schemas.
        & wsl @prefix env TEST_DATABASE_NAME=smartprep_check_build_only COMPOSE_PARALLEL_LIMIT=1 docker compose -f compose.yaml -f compose.checks.yaml --profile checks build checks
        if ($LASTEXITCODE -ne 0) { throw 'Could not build the integration check image.' }
        & wsl @prefix python3 scripts/runtime_acceptance.py
    }
    'accounts' { & wsl @prefix python3 scripts/account_acceptance.py }
    'ai' {
        Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'ai_acceptance.py') |
            & wsl @prefix docker compose exec -T api python -
    }
    'judge' { & wsl @prefix python3 scripts/judge_feasibility.py --pull }
    'isolation' { & wsl @prefix python3 scripts/sandbox_preflight.py }
    'firstboot' { & wsl @prefix python3 scripts/fresh_database.py }
}
if ($LASTEXITCODE -ne 0) { throw "SmartPrep $Check check failed with exit code $LASTEXITCODE" }
