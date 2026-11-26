# JARVIS necesita acceso a un servidor configurado.
[CmdletBinding()]
param([Parameter(Mandatory)][uri]$Url)
$ErrorActionPreference = 'Stop'
if ($Url.Scheme -ne 'https' -and -not ($Url.Scheme -eq 'http' -and $Url.IsLoopback)) {
    throw 'Usa HTTPS para el servidor remoto.'
}
if ($Url.UserInfo -or $Url.Query -or $Url.Fragment -or $Url.AbsolutePath -ne '/') {
    throw 'Introduce solo el origen del servidor JARVIS.'
}
do {
    Write-Host ''
    Write-Host 'JARVIS para Windows'
    Write-Host '1. Abrir asistente en el navegador predeterminado'
    Write-Host '2. Abrir Bloc de notas'
    Write-Host '3. Abrir Calculadora'
    Write-Host '4. Abrir Documentos'
    Write-Host '0. Salir'
    $choice = Read-Host 'Selecciona una acción local'
    if ([string]::IsNullOrWhiteSpace($choice)) { return }
    switch ($choice) {
        '1' { Start-Process $Url.AbsoluteUri }
        '2' { Start-Process (Join-Path ([Environment]::SystemDirectory) 'notepad.exe') }
        '3' { Start-Process (Join-Path ([Environment]::SystemDirectory) 'calc.exe') }
        '4' { Start-Process (Join-Path ([Environment]::WindowsDirectory) 'explorer.exe') -ArgumentList 'shell:Personal' }
    }
} while ($choice -ne '0')
