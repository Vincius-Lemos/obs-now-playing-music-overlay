# Faz a ponte da musica subir sozinha junto com o Windows, sem janela.
# Rodar uma vez. Para desfazer: remover-autostart-musica.ps1

$ErrorActionPreference = "Stop"

$pasta   = Split-Path -Parent $MyInvocation.MyCommand.Path
$script  = Join-Path $pasta "music_bridge.py"
$python  = (Get-Command python.exe -EA 0).Source
$pythonw = if ($python) { Join-Path (Split-Path $python) "pythonw.exe" } else { $null }
$tarefa  = "Musica OBS Bridge"

if (-not $pythonw -or -not (Test-Path $pythonw)) {
  $pythonw = (Get-Command pythonw.exe -EA 0).Source
  if (-not $pythonw) { throw "pythonw.exe nao encontrado" }
}
if (-not (Test-Path $script)) { throw "music_bridge.py nao encontrado em $pasta" }

$acao = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`"" -WorkingDirectory $pasta
$gatilho = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$config = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Seconds 0) `
    -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
    -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $tarefa -Action $acao -Trigger $gatilho `
    -Settings $config -Description "Tocando agora -> OBS" -Force | Out-Null

Write-Host "Tarefa '$tarefa' criada. Sobe sozinha a cada logon."

# encerra qualquer ponte da musica ja rodando, senao a nova nao pega a porta 7789
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
  Where-Object { $_.CommandLine -like "*music_bridge*" } |
  ForEach-Object { Write-Host "Encerrando ponte anterior (PID $($_.ProcessId))"
                   Stop-Process -Id $_.ProcessId -Force -EA 0 }
Start-Sleep -Seconds 2

Write-Host "Iniciando agora..."
Start-ScheduledTask -TaskName $tarefa
Start-Sleep -Seconds 6

if (Get-NetTCPConnection -LocalPort 7789 -State Listen -EA 0) {
  Write-Host "OK: respondendo em http://127.0.0.1:7789/"
} else {
  Write-Host "ATENCAO: a porta 7789 nao respondeu. Veja o Agendador de Tarefas."
}
