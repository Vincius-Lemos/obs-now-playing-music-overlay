# Overlay “Tocando agora” para OBS

[English](README.md)

Fonte de navegador local para mostrar a música atual no OBS Studio no Windows. Lê a sessão de mídia usada por Spotify, navegadores, Tidal, Deezer e outros players, exibindo título, artista, capa, progresso e um disco de vinil animado. O VLC 3 funciona pela interface HTTP local.

Não precisa de login no Spotify, chave de API nem serviço na nuvem.

## Requisitos

- Windows 10/11
- Python 3.10+
- OBS Studio

## Instalar e executar

```powershell
git clone https://github.com/Vincius-Lemos/obs-now-playing-music-overlay.git
cd obs-now-playing-music-overlay
python -m pip install -r requirements.txt
python music_bridge.py
```

Também é possível dar dois cliques em `iniciar-musica.bat`.

No OBS, adicione uma **Fonte de navegador** com:

```text
http://127.0.0.1:7789/
```

Tamanho sugerido: `620 × 140`.

## Modo de demonstração

```powershell
python music_bridge.py --demo
```

## Opções de aparência

Acrescente os parâmetros à URL da fonte:

| Parâmetro | O que faz | Padrão |
|---|---|---|
| `w` | Largura do cartão | `560` |
| `artsize` | Diâmetro do vinil em px | `96` |
| `rpm` | Rotações por minuto | `16.2` |
| `size` | Tamanho do título em px | `22` |
| `accent` | Cor de destaque (`%23` no lugar de `#`) | `%230e7a0d` |
| `bg` | `0` remove a caixa escura | `1` |
| `layout` | `full`, `compact`, `text`, `vinyl` | `full` |
| `art` / `vinyl` | `0` esconde o vinil | `1` |
| `eq` | `0` esconde o equalizador | `1` |
| `scroll` | `0` desliga o movimento de título longo | `1` |
| `hideidle` | `0` mantém o cartão quando parado | `1` |
| `x`, `y`, `scale` | Posição e escala | `0`, `0`, `1` |

Somente o vinil:

```text
http://127.0.0.1:7789/?layout=vinyl&bg=0&artsize=220
```

Vinil grande com texto e sem caixa:

```text
http://127.0.0.1:7789/?layout=compact&bg=0&artsize=180&size=26
```

## Escolher o player

Edite `musica.config.json`:

```json
{
  "prefer": ["Spotify", "VLC"],
  "follow_playing": true,
  "ignore": ["Chrome"]
}
```

O primeiro player preferido que estiver tocando vence. `ignore` evita que uma live ou aba do YouTube apareça como música.

## Suporte ao VLC 3

Feche o VLC e rode uma vez:

```powershell
powershell -ExecutionPolicy Bypass -File .\ativar-vlc.ps1
```

O script cria uma cópia do `vlcrc`, ativa a interface HTTP apenas em `127.0.0.1:9080` e configura a mesma senha usada no `musica.config.json`. Para desfazer, rode `restaurar-vlc.ps1`.

## Iniciar sozinho com o Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\instalar-autostart-musica.ps1
```

Para remover:

```powershell
powershell -ExecutionPolicy Bypass -File .\remover-autostart-musica.ps1
```

## Privacidade

A ponte abre somente em `127.0.0.1`. Metadados e capas ficam no seu computador.

## Licença

MIT. Consulte [LICENSE](LICENSE).
