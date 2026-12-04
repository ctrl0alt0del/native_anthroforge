param([string]$SourceRoot = '')
. "$PSScriptRoot/common.ps1"
if ($SourceRoot) { $ProjectRoot = $SourceRoot }
Push-Location $ProjectRoot
try {
    Import-NativeEnvironment
    if (-not $env:NUITKA_CACHE_DIR) { $env:NUITKA_CACHE_DIR = Join-Path $env:USERPROFILE '.anthroforge-build-cache' }
    Invoke-Checked uv @('run', '--no-sync', 'python', 'tools/package_release.py')
    $spec = Join-Path $ProjectRoot 'build/package-input/pysidedeploy.spec'
    if ($env:AF_BUILD_VERSION) {
        Invoke-Checked uv @('run', '--no-sync', 'python', "$PSScriptRoot/stamp_portable.py", (Split-Path $spec), $env:AF_BUILD_VERSION)
    }
    Push-Location (Split-Path $spec)
    try {
        Invoke-Checked uv @('run', '--no-sync', 'pyside6-deploy', '-c', $spec, '--force', '--no-install', '--keep-deployment-files')
    } finally { Pop-Location }
    Invoke-Checked uv @('run', '--no-sync', 'python', 'tools/package_release.py', '--finish')
} finally { Pop-Location }
