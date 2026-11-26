# Ejecuta código en un entorno separado. Requiere un daemon Docker local.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Path,
    [ValidateRange(1,60)][int]$TimeoutSeconds = 10
)
$ErrorActionPreference = 'Stop'
$source = Get-Item -LiteralPath $Path
if ($source.PSIsContainer -or $source.Length -gt 65536) { throw 'Se requiere un archivo de hasta 64 KiB.' }
$container = 'jarvis-python-' + [Guid]::NewGuid().ToString('N')
$image = 'python:3.12-slim'
$docker = (Get-Command docker -CommandType Application | Select-Object -First 1).Source
$runner = [Diagnostics.ProcessStartInfo]::new()
$runner.FileName = $docker
$runner.Arguments = "run --pull=never --rm -i --name $container --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory 128m --cpus 0.5 --pids-limit 16 --user 65534:65534 $image python -I -B -"
$runner.UseShellExecute = $false
$runner.RedirectStandardInput = $true
$process = [Diagnostics.Process]::Start($runner)
try {
    $sourceStream = $source.OpenRead()
    try {
        $inputWrite = $sourceStream.CopyToAsync($process.StandardInput.BaseStream)
        if (-not $inputWrite.Wait(3000)) { throw 'Docker no recibió el código a tiempo.' }
    } finally {
        $sourceStream.Dispose()
        $process.StandardInput.Close()
    }
    if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
        throw 'El código superó su límite de tiempo.'
    }
    if ($process.ExitCode -ne 0) { throw "Docker o Python terminó con código $($process.ExitCode)." }
} finally {
    if (-not $process.HasExited) {
        $process.Kill()
        & $docker rm -f $container 2>$null | Out-Null
    }
    $process.Dispose()
}
