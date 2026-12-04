. "$PSScriptRoot\common.ps1"
Push-Location $ProjectRoot
try {
    if ($env:AF_PACKAGE_OUTPUT) {
        & "$PSScriptRoot/stage-portable.ps1"
        return
    }
    $common = & git rev-parse --path-format=absolute --git-common-dir
    if ($LASTEXITCODE) { throw 'Cannot locate the main project.' }
    $shared = Join-Path (Split-Path -Parent $common) '.venv'
    if (-not $env:UV_PROJECT_ENVIRONMENT -and -not (Test-Path '.venv') -and (Test-Path $shared)) {
        $env:UV_PROJECT_ENVIRONMENT = $shared
    }
    Invoke-Checked uv @('run', '--no-sync', 'python', 'tools/portable_update.py')
} finally { Pop-Location }
