# Internal build recipe. release_candidate.py runs this in a fresh detached clone.
. "$PSScriptRoot/common.ps1"
$rc = Split-Path -Parent $ProjectRoot
if (-not $env:AF_RC_DIR -or (Join-Path $env:AF_RC_DIR 'src') -ne $ProjectRoot) {
    throw 'Run release_candidate.py qualify to create an isolated candidate.'
}
$payload = Join-Path $rc 'payload'
$env:AF_PACKAGE_OUTPUT = $payload
$env:AF_NATIVE_BUILD = Join-Path $ProjectRoot 'build/dev'
$env:AF_ATTACHMENT_BUILD = Join-Path $ProjectRoot 'build/attachment-cuda'
$env:CTEST_NO_TESTS_ACTION = 'error'
Start-Transcript -LiteralPath (Join-Path $rc 'build.log') -ErrorAction Stop
try {
    Invoke-Checked uv @('sync', '--locked', '--all-extras', '--group', 'qt-sdk', '--group', 'packaging')
    $scripts = Join-Path $ProjectRoot '.venv/Scripts'
    $env:PATH = "$scripts;$env:PATH"
    $python = Join-Path $scripts 'python.exe'
    Invoke-Checked $python @('tools/setup_quadwild.py')
    & "$PSScriptRoot/build-native.ps1" -BuildDirectory $env:AF_NATIVE_BUILD -CTestReport (Join-Path $rc 'native.xml')
    if (Test-Path -LiteralPath "$ProjectRoot/native/attachment_math") {
        $env:AF_CUDA_LICENSE = Join-Path $env:AF_CUDA_ROOT 'LICENSE'
        $headers = $env:AF_AVBD_SOURCE
        if ($env:AF_AVBD_BUNDLE) {
            $archives = Join-Path $rc 'solver-source'
            Invoke-Checked $python @('-m', 'zipfile', '-e', (Join-Path $env:AF_AVBD_BUNDLE 'avbd-sources.zip'), $archives)
            $headers = Join-Path $archives 'avbd'
        }
        & "$PSScriptRoot/build-attachments.ps1" -CudaRoot $env:AF_CUDA_ROOT -AvbdSource $headers -Output $env:AF_ATTACHMENT_BUILD
    }
    & "$PSScriptRoot/package.ps1"
    $app = Join-Path $payload 'AnthroForge.dist'
    $runtime = Join-Path $app 'anthroforge/_runtime'
    $version = & $python -c 'from anthroforge import __version__; print(__version__)'
    if ($LASTEXITCODE -ne 0) { throw 'Could not determine the application version.' }
    $archive = Join-Path $payload "AnthroForge-$version-source.zip"
    Invoke-Checked $python @('tools/source_archive.py', '--tracked-only', '--output', $archive, '--avbd-runtime', (Join-Path $runtime 'avbd'))
    $relocated = Join-Path $rc 'Relocated App'
    Copy-Item -LiteralPath $app -Destination $relocated -Recurse -ErrorAction Stop
    Invoke-Checked $python @('tools/release_evidence.py', $rc, $version)
    $env:ANTHROFORGE_ATTACHMENT_LIBRARY_DIR = Join-Path $relocated 'anthroforge/_runtime/bin'
    $env:ANTHROFORGE_NATIVE_LIBRARY = Join-Path $env:ANTHROFORGE_ATTACHMENT_LIBRARY_DIR 'af_native.dll'
    if ($env:AF_AVBD_SOURCE) { $env:ANTHROFORGE_AVBD_RUNTIME = $env:AF_AVBD_SOURCE }
    Invoke-Checked $python @('-m', 'pytest', 'tests', '--junitxml', (Join-Path $rc 'pytest.xml'))
    Invoke-Checked $python @('tools/check_portable.py', (Join-Path $relocated 'AnthroForge.exe'), (Join-Path $rc 'portable'))
} finally { Stop-Transcript }
