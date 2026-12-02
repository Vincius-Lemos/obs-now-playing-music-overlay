# OBS Now Playing Music Overlay

[Português (Brasil)](README.pt-BR.md)

A local “Now Playing” Browser Source for OBS Studio on Windows. It reads the Windows media session used by Spotify, browsers, Tidal, Deezer and other players, then displays title, artist, album art, progress and an animated vinyl record. VLC 3 is supported through its local HTTP interface.

No Spotify login, API key or cloud service is required.

## Requirements

- Windows 10/11
- Python 3.10+
- OBS Studio

## Install and run

```powershell
git clone https://github.com/Vincius-Lemos/obs-now-playing-music-overlay.git
cd obs-now-playing-music-overlay
python -m pip install -r requirements.txt
python music_bridge.py
```

You can also double-click `iniciar-musica.bat`.

Add an OBS **Browser Source**:

```text
http://127.0.0.1:7789/
```

Suggested source size: `620 × 140`.

## Test mode

```powershell
python music_bridge.py --demo
```

## Appearance options

Append parameters to the Browser Source URL:

| Parameter | Description | Default |
|---|---|---|
| `w` | Card width | `560` |
| `artsize` | Vinyl diameter in px | `96` |
| `rpm` | Vinyl rotations per minute | `16.2` |
| `size` | Title size in px | `22` |
| `accent` | Accent color (`%23` instead of `#`) | `%230e7a0d` |
| `bg` | `0` removes the dark card | `1` |
| `layout` | `full`, `compact`, `text`, `vinyl` | `full` |
| `art` / `vinyl` | `0` hides the vinyl | `1` |
| `eq` | `0` hides the equalizer | `1` |
| `scroll` | `0` disables long-title scrolling | `1` |
| `hideidle` | `0` keeps the card visible while idle | `1` |
| `x`, `y`, `scale` | Position and scale | `0`, `0`, `1` |

Vinyl only:

```text
http://127.0.0.1:7789/?layout=vinyl&bg=0&artsize=220
```

Large vinyl with text and no card:

```text
http://127.0.0.1:7789/?layout=compact&bg=0&artsize=180&size=26
```

## Player selection

Edit `musica.config.json`:

```json
{
  "prefer": ["Spotify", "VLC"],
  "follow_playing": true,
  "ignore": ["Chrome"]
}
```

The first preferred player that is playing wins. `ignore` is useful when a livestream or YouTube tab should never appear as music.

## VLC 3 support

Close VLC and run once:

```powershell
powershell -ExecutionPolicy Bypass -File .\ativar-vlc.ps1
```

The script backs up `vlcrc`, enables the local HTTP interface on `127.0.0.1:9080`, and sets the matching password used by `musica.config.json`. Restore the previous VLC configuration with `restaurar-vlc.ps1`.

## Start automatically with Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\instalar-autostart-musica.ps1
```

Remove it with:

```powershell
powershell -ExecutionPolicy Bypass -File .\remover-autostart-musica.ps1
```

## Privacy

The bridge binds only to `127.0.0.1`. Media metadata and album art stay on your computer.

## License

MIT. See [LICENSE](LICENSE).
