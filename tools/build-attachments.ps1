param([string]$CudaRoot = '', [string]$AvbdSource = '', [string]$Output = 'build/attachment-cuda')
. "$PSScriptRoot/common.ps1"
Import-NativeEnvironment
if (-not $CudaRoot) { $CudaRoot = Join-Path $ProjectRoot '.tools/cuda-12.8.1/toolkit' }
if (-not $AvbdSource) { throw 'AvbdSource must name the extracted qualified AVBD source archive.' }
$env:CUDACXX = Join-Path (Resolve-Path -LiteralPath $CudaRoot).Path 'bin/nvcc.exe'
$compilerRoot = 'C:/Program Files (x86)/Microsoft Visual Studio/2019/BuildTools/VC/Tools/MSVC'
$compilerVersion = Get-ChildItem -LiteralPath $compilerRoot -Directory | Sort-Object Name -Descending | Select-Object -First 1
$hostCompiler = Join-Path $compilerVersion.FullName 'bin/Hostx64/x64/cl.exe'
Invoke-Checked cmake @('-S', "$ProjectRoot/native/attachment_math", '-B', $Output, '-G', 'Ninja',
    '-DCMAKE_CXX_COMPILER=clang-cl', '-DCMAKE_BUILD_TYPE=Release', '-DAF_ATTACHMENT_CUDA=ON',
    "-DCMAKE_CUDA_HOST_COMPILER=$hostCompiler", "-DAF_AVBD_SOURCE=$AvbdSource")
Invoke-Checked cmake @('--build', $Output)
