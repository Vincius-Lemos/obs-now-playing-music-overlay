# Desfaz o instalar-autostart-musica.ps1.

$tarefa = "Musica OBS Bridge"

Stop-ScheduledTask -TaskName $tarefa -EA 0
Unregister-ScheduledTask -TaskName $tarefa -Confirm:$false -EA 0

Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
  Where-Object { $_.CommandLine -like "*music_bridge*" } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -EA 0 }

Write-Host "Tarefa removida e ponte da musica encerrada."
