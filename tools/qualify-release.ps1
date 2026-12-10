param([string]$SourceRoot = '', [switch]$Quick, [switch]$NativeOnly)
. "$PSScriptRoot/common.ps1"
if ($SourceRoot) { $ProjectRoot = $SourceRoot }
$rc = $env:AF_RC_DIR
if (-not $rc -or (-not ($Quick -or $NativeOnly) -and (Join-Path $rc 'src') -ne $ProjectRoot)) {
    throw 'Start the build from the branch manager or release candidate command.'
}
$payload = Join-Path $rc 'payload'
if ($Quick) { $payload = Join-Path $rc 'next' }
$env:AF_PACKAGE_OUTPUT = $payload
$env:AF_NATIVE_BUILD = Join-Path $ProjectRoot 'build/dev'
$env:AF_ATTACHMENT_BUILD = Join-Path $ProjectRoot 'build/attachment-cuda'
$env:CTEST_NO_TESTS_ACTION = 'error'
Start-Transcript -LiteralPath (Join-Path $rc 'build.log') -ErrorAction Stop
try {
    Write-Output 'AF_PROGRESS environment'
    Invoke-Checked uv @('sync', '--locked', '--all-extras', '--group', 'qt-sdk', '--group', 'packaging')
    $scripts = Join-Path $ProjectRoot '.venv/Scripts'
    $env:PATH = "$scripts;$env:PATH"
    $python = Join-Path $scripts 'python.exe'
    if ($NativeOnly) {
        Write-Output 'AF_PROGRESS native'
        & "$PSScriptRoot/build-native.ps1" -SourceRoot $ProjectRoot -BuildDirectory (Join-Path $rc 'dev') -CompileOnly
        return
    }
    $quad = @('tools/setup_quadwild.py')
    if ($env:AF_QUADWILD_INPUT) { $quad += $env:AF_QUADWILD_INPUT }
    Invoke-Checked $python $quad
    Write-Output 'AF_PROGRESS native'
    & "$PSScriptRoot/build-native.ps1" -SourceRoot $ProjectRoot -BuildDirectory $env:AF_NATIVE_BUILD -CTestReport (Join-Path $rc 'native.xml') -CompileOnly:$Quick
    Write-Output 'AF_PROGRESS attachments'
    if (Test-Path -LiteralPath "$ProjectRoot/native/attachment_math") {
        $headers = $env:AF_AVBD_SOURCE
        if ($Quick -and (Test-Path "$env:AF_ATTACHMENT_BUILD/CMakeCache.txt")) {
            Invoke-Checked cmake @('-S', 'native/attachment_math', '-B', $env:AF_ATTACHMENT_BUILD, '-DAF_ATTACHMENT_CUDA=ON')
            Invoke-Checked cmake @('--build', $env:AF_ATTACHMENT_BUILD)
        } else {
            if ($env:AF_AVBD_BUNDLE) {
                $archives = Join-Path $ProjectRoot 'build/solver-source'
                Invoke-Checked $python @('-m', 'zipfile', '-e', (Join-Path $env:AF_AVBD_BUNDLE 'avbd-sources.zip'), $archives)
                $headers = Join-Path $archives 'avbd'
            }
            & "$ProjectRoot/tools/build-attachments.ps1" -CudaRoot $env:AF_CUDA_ROOT -AvbdSource $headers -Output $env:AF_ATTACHMENT_BUILD
        }
        $env:AF_CUDA_LICENSE = Invoke-Checked $python @("$PSScriptRoot/attachment_bundle.py")
    }
    Write-Output 'AF_PROGRESS package'
    & "$PSScriptRoot/stage-portable.ps1" -SourceRoot $ProjectRoot
    Write-Output 'AF_PROGRESS archive'
    $app = Join-Path $payload 'AnthroForge.dist'
    $runtime = Join-Path $app 'anthroforge/_runtime'
    $version = $env:AF_BUILD_VERSION
    if (-not $version) { throw 'The published release tag version is missing.' }
    $archive = Join-Path $payload "AnthroForge-$version-source.zip"
    $archiveArgs = @('tools/source_archive.py', '--output', $archive, '--avbd-runtime', (Join-Path $runtime 'avbd'))
    if (Select-String -Quiet -SimpleMatch -Pattern '--tracked-only' -LiteralPath 'tools/source_archive.py') { $archiveArgs += '--tracked-only' }
    Invoke-Checked $python $archiveArgs
    if ($Quick) { return }
    Write-Output 'AF_PROGRESS tests'
    $relocated = Join-Path $rc 'Relocated App'
    Copy-Item -LiteralPath $app -Destination $relocated -Recurse -ErrorAction Stop
    Invoke-Checked $python @("$PSScriptRoot/release_evidence.py", $rc, $version)
    $env:ANTHROFORGE_ATTACHMENT_LIBRARY_DIR = Join-Path $relocated 'anthroforge/_runtime/bin'
    $env:ANTHROFORGE_NATIVE_LIBRARY = Join-Path $env:ANTHROFORGE_ATTACHMENT_LIBRARY_DIR 'af_native.dll'
    if ($env:AF_AVBD_SOURCE) { $env:ANTHROFORGE_AVBD_RUNTIME = $env:AF_AVBD_SOURCE }
    Invoke-Checked $python @('-m', 'pytest', 'tests', '--junitxml', (Join-Path $rc 'pytest.xml'))
    Write-Output 'AF_PROGRESS desktop'
    Invoke-Checked $python @('tools/check_portable.py', (Join-Path $relocated 'AnthroForge.exe'), (Join-Path $rc 'portable'))
} finally { Stop-Transcript }
