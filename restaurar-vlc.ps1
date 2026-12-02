# Desfaz o ativar-vlc.ps1 (volta o vlcrc de antes).
$rc = Join-Path $env:APPDATA "vlc\vlcrc"
if (Test-Path "$rc.bak") {
  if (Get-Process vlc -EA 0) { Write-Host "Feche o VLC primeiro."; return }
  Copy-Item "$rc.bak" $rc -Force
  Write-Host "vlcrc restaurado."
} else { Write-Host "Nao ha copia de seguranca." }
