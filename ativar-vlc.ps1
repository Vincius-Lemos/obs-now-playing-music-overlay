# Liga a interface HTTP do VLC, que e por onde a ponte le a musica dele.
# O VLC 3 nao publica nada na sessao de midia do Windows, entao e isso ou nada.
# Guarda uma copia do vlcrc antes de mexer. Para desfazer: restaurar-vlc.ps1

$ErrorActionPreference = "Stop"
$rc = Join-Path $env:APPDATA "vlc\vlcrc"
if (-not (Test-Path $rc)) { throw "vlcrc nao encontrado. Abra e feche o VLC uma vez." }

if (Get-Process vlc -EA 0) {
  Write-Host "Feche o VLC primeiro: ele reescreve o vlcrc ao sair e desfaz isto."
  return
}

Copy-Item $rc "$rc.bak" -Force
Write-Host "Copia de seguranca: $rc.bak"

$porta = 9080
$senha = "obs"
$txt = Get-Content $rc -Encoding UTF8

$txt = $txt -replace '^#?extraintf=.*$',       "extraintf=http"
$txt = $txt -replace '^#?http-port=.*$',       "http-port=$porta"
$txt = $txt -replace '^#?http-password=.*$',   "http-password=$senha"
Set-Content $rc $txt -Encoding UTF8

Write-Host "Pronto. Abra o VLC e toque algo."
Write-Host "A interface fica so em 127.0.0.1:$porta (nao sai da maquina)."
