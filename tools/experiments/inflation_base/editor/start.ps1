param(
    [string]$Application,
    [string]$Data,
    [string]$Runtime,
    [string]$Lan,
    [int]$Port = 8746,
    [switch]$LocalOnly,
    [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
$lab = Split-Path -Parent $PSScriptRoot
$root = (Resolve-Path "$lab/../../..").Path
$url = "http://127.0.0.1:$Port/"
$logs = Join-Path $root 'build/inflation-base/editor'

function Get-VcpStudio {
    try {
        $menu = Invoke-RestMethod "$($url)catalogue" -TimeoutSec 2
        if ($menu.layers.Count -eq 6 -and $menu.library.Count -gt 0) { return $menu }
    } catch {
        return $null
    }
}

function Find-Application {
    $paths = git -C $root worktree list --porcelain
    $trees = $paths | Where-Object { $_.StartsWith('worktree ') }
    foreach ($tree in $trees) {
        $path = $tree.Substring(9)
        if (Test-Path "$path/src/anthroforge/application/mesh_fit/controls.py") {
            return $path
        }
    }
    throw 'Provide -Application with the checkout containing the mesh fitting modules.'
}

$running = Get-VcpStudio
while ($running -and !$running.maxRegions -and !$PSBoundParameters.ContainsKey('Port')) {
    Write-Output "Keeping older drafts available at $url"
    $Port += 1
    $url = "http://127.0.0.1:$Port/"
    $running = Get-VcpStudio
}
if ($running) {
    if (!$running.maxRegions) { Write-Warning 'This instance predates Definition and multiple regions.' }
    Write-Output "VCP Studio is already available at $url"
    if (!$NoBrowser) { Start-Process $url }
    exit 0
}
if (!$Application) { $Application = Find-Application }
if (!$Runtime) { $Runtime = "$root/dist/0.6.3/AnthroForge.dist/anthroforge/_runtime" }
if (!$Data) { $Data = Join-Path (Split-Path -Parent $root) 'bodyparts3d' }
$py = (Resolve-Path "$root/.venv/Scripts/python.exe").Path
$project = (Resolve-Path "$Data/skeleton-v3/BodyParts3D-T-pose-56-Muscle-Groups-0.6.2.anthroforgex").Path
$atlas = (Resolve-Path "$Data/surface-muscles").Path
$env:PYTHONPATH = "$Application/src;$lab"
$env:ANTHROFORGE_NATIVE_LIBRARY = (Resolve-Path "$Runtime/bin/af_native.dll").Path
$env:ANTHROFORGE_AVBD_RUNTIME = (Resolve-Path "$Runtime/avbd").Path
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '2'
$arguments = @('-B','-u','-m','editor.server','--project',('"'+$project+'"'),'--atlas',('"'+$atlas+'"'))
if (!$LocalOnly) {
    if (!$Lan) {
        $nic = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway } | Select-Object -First 1
        $ip = $nic.IPv4Address | Where-Object { $_.IPAddress -match '^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)' } | Select-Object -First 1
        if ($ip) { $Lan = "$($ip.IPAddress)/$($ip.PrefixLength)" }
    }
    if ($Lan) { $arguments += @('--lan',$Lan) }
}
$arguments += @('--port',$Port)
New-Item -ItemType Directory -Force -Path $logs | Out-Null
$run = @{
    FilePath = $py
    ArgumentList = $arguments
    WorkingDirectory = $lab
    WindowStyle = 'Hidden'
    RedirectStandardOutput = "$logs/service-$Port.log"
    RedirectStandardError = "$logs/error-$Port.log"
}
Write-Output "Loading the six checkpoints with $Application"
$process = Start-Process @run -PassThru
$deadline = (Get-Date).AddMinutes(2)
while (!(Get-VcpStudio)) {
    if ($process.HasExited -or (Get-Date) -gt $deadline) {
        throw "Studio startup failed. Check $logs/error-$Port.log"
    }
    Start-Sleep -Milliseconds 450
}
Get-Content -LiteralPath "$logs/service-$Port.log"
Write-Output "VCP Studio is running under process $($process.Id)"
if (!$NoBrowser) { Start-Process $url }
