# -*- coding: utf-8 -*-
"""Mostra no OBS a musica que esta tocando no Spotify (ou qualquer player).

Le a sessao de midia do Windows (a mesma coisa que aparece no painel de
volume), entao nao precisa de login, API key nem token. Serve o overlay em
http://127.0.0.1:7789/

    python music_bridge.py
    python music_bridge.py --demo    (sem player, pra ajustar no OBS)
"""

import asyncio
import json
import os
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(HERE, "musica.config.json")

DEF_CFG = {
    "http_port": 7789,
    # ordem de preferencia quando mais de um esta tocando. Vale um pedaco do
    # nome: o primeiro da lista que estiver tocando e o que aparece. O navegador
    # fica por ultimo de proposito: live aberta numa aba nao e a sua musica.
    "prefer": ["Spotify", "VLC"],
    # se o player preferido estiver pausado e outro tocando, segue o que toca
    "follow_playing": True,
    # players a ignorar de proposito: ["Chrome"] evita que uma live do Kick ou
    # um video do YouTube apareca como se fosse a musica
    "ignore": [],
    "poll_seconds": 1.0,
    # o VLC 3 nao aparece na sessao de midia do Windows, entao ele e lido pela
    # interface HTTP do proprio VLC (ativar-vlc.ps1 liga isso de uma vez).
    "vlc": {"enabled": True, "port": 9080, "password": "obs"},
}

STATUS = {
    "ok": False,
    "playing": False,
    "title": "",
    "artist": "",
    "album": "",
    "app": "",
    "position": 0.0,
    "duration": 0.0,
    "pos_at": 0.0,      # epoch em que 'position' valia
    "has_art": False,
    "art_tag": "",      # muda a cada capa nova, pra furar o cache do navegador
    "error": "",
    "updated": 0.0,
}
ART = {"bytes": b"", "tag": ""}
LOCK = threading.Lock()

# cada fonte escreve na sua gaveta; o merge decide qual vai pro overlay
SMTC = {"state": dict(STATUS), "art": b"", "tag": ""}
VLCS = {"state": dict(STATUS), "art": b"", "tag": ""}


def load_cfg():
    cfg = dict(DEF_CFG)
    if os.path.exists(CFG_PATH):
        try:
            with open(CFG_PATH, "r", encoding="utf-8") as fh:
                user = json.load(fh)
            for k, v in user.items():
                if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                    cfg[k].update(v)
                else:
                    cfg[k] = v
        except Exception as exc:
            print("musica.config.json invalido (%s), usando os padroes" % exc)
    else:
        try:
            with open(CFG_PATH, "w", encoding="utf-8") as fh:
                json.dump(DEF_CFG, fh, indent=2, ensure_ascii=False)
        except Exception:
            pass
    return cfg


CFG = load_cfg()


# ---------------------------------------------------------------- sessao do Windows

def pick_session(sessions):
    """Escolhe a sessao: o player preferido, senao a que estiver tocando."""
    want = CFG["prefer"] or []
    if isinstance(want, str):
        want = [want]
    want = [w.lower() for w in want if w]
    playing, preferred, first = None, None, None
    for s in sessions:
        app = (s.source_app_user_model_id or "")
        is_playing = s.get_playback_info().playback_status == 4
        if first is None:
            first = s
        if any(w in app.lower() for w in want):
            # entre varias do player preferido, fica com a que toca
            if preferred is None or is_playing:
                preferred = s
        if is_playing and playing is None:
            playing = s
    if preferred is not None:
        if CFG["follow_playing"] and preferred.get_playback_info().playback_status != 4 \
                and playing is not None:
            return playing
        return preferred
    return playing or first


async def read_art(ref):
    from winsdk.windows.storage.streams import DataReader
    stream = await ref.open_read_async()
    size = stream.size
    if not size:
        return b""
    reader = DataReader(stream)
    await reader.load_async(size)
    try:
        return bytes(reader.read_buffer(size))
    except Exception:
        buf = bytearray(size)
        reader.read_bytes(buf)
        return bytes(buf)


async def watch():
    from winsdk.windows.media.control import \
        GlobalSystemMediaTransportControlsSessionManager as Manager

    mgr = await Manager.request_async()
    print("lendo a sessao de midia do Windows (preferindo %r)" % CFG["prefer"])
    last_key = None

    while True:
        try:
            sess = pick_session(list(mgr.get_sessions()))
            if sess is None:
                with LOCK:
                    SMTC["state"].update(ok=True, playing=False, title="", artist="", album="",
                                  app="", duration=0.0, position=0.0, has_art=False,
                                  error="", updated=time.time())
                await asyncio.sleep(CFG["poll_seconds"])
                continue

            props = await sess.try_get_media_properties_async()
            info = sess.get_playback_info()
            tl = sess.get_timeline_properties()

            title = props.title or ""
            artist = props.artist or ""
            key = (sess.source_app_user_model_id, title, artist)

            pos = tl.position.total_seconds() if tl.position else 0.0
            dur = tl.end_time.total_seconds() if tl.end_time else 0.0
            # o Windows diz de quando e a posicao; isso e melhor que a hora do poll
            try:
                pos_at = tl.last_updated_time.timestamp()
            except Exception:
                pos_at = time.time()
            if pos_at <= 0 or abs(time.time() - pos_at) > 3600:
                pos_at = time.time()

            with LOCK:
                SMTC["state"].update(
                    ok=True,
                    playing=info.playback_status == 4,
                    title=title,
                    artist=artist,
                    album=props.album_title or "",
                    app=(sess.source_app_user_model_id or "").replace(".exe", ""),
                    position=max(0.0, pos),
                    duration=max(0.0, dur),
                    pos_at=pos_at,
                    error="",
                    updated=time.time(),
                )

            if key != last_key:
                last_key = key
                data = b""
                if props.thumbnail:
                    try:
                        data = await read_art(props.thumbnail)
                    except Exception as exc:
                        print("nao consegui ler a capa: %s" % exc)
                tag = "%d" % (time.time() * 1000)
                with LOCK:
                    SMTC["art"], SMTC["tag"] = data, tag
                    SMTC["state"]["has_art"] = bool(data)
                    SMTC["state"]["art_tag"] = tag
                if title:
                    print("%s - %s (%s)" % (artist or "?", title, SMTC["state"]["app"]))

        except Exception as exc:
            with LOCK:
                SMTC["state"].update(ok=False, error="Nao consegui ler a sessao de midia: %s" % exc,
                              updated=time.time())
            await asyncio.sleep(2)

        await asyncio.sleep(CFG["poll_seconds"])


def start_watch():
    def run():
        asyncio.run(watch())
    t = threading.Thread(target=run, daemon=True)
    t.start()


# ---------------------------------------------------------------- VLC

def vlc_url(path):
    return "http://127.0.0.1:%d%s" % (int(CFG["vlc"]["port"]), path)


def vlc_open(path):
    """GET na interface HTTP do VLC (usuario vazio, senha do vlcrc)."""
    import base64
    import urllib.request
    req = urllib.request.Request(vlc_url(path))
    token = base64.b64encode((":" + CFG["vlc"]["password"]).encode("utf-8")).decode("ascii")
    req.add_header("Authorization", "Basic " + token)
    return urllib.request.urlopen(req, timeout=2)


def vlc_meta(js):
    meta = {}
    try:
        for cat in js.get("information", {}).get("category", {}).values():
            if isinstance(cat, dict) and ("title" in cat or "filename" in cat):
                meta = cat
                break
    except Exception:
        pass
    title = (meta.get("title") or "").strip()
    name = (meta.get("filename") or "").strip()
    if not title and name:
        title = os.path.splitext(name)[0].replace("_", " ")
    return title, (meta.get("artist") or "").strip(), (meta.get("album") or "").strip()


def watch_vlc():
    """O VLC 3 nao entra na sessao de midia do Windows; aqui ele e lido pela
    interface HTTP (localhost). Sem o VLC aberto isso so da erro de conexao,
    que e ignorado de proposito."""
    last_key = None
    while True:
        try:
            with vlc_open("/requests/status.json") as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            state = js.get("state", "stopped")
            title, artist, album = vlc_meta(js)
            length = float(js.get("length") or 0)
            pos = float(js.get("position") or 0) * length if length > 0 else 0.0
            with LOCK:
                VLCS["state"].update(
                    ok=True, playing=(state == "playing"),
                    title=title, artist=artist, album=album, app="VLC",
                    position=max(0.0, pos), duration=max(0.0, length),
                    pos_at=time.time(), error="", updated=time.time())

            key = (title, artist)
            if key != last_key:
                last_key = key
                data = b""
                try:
                    with vlc_open("/art") as r:
                        data = r.read()
                except Exception:
                    pass
                if not (data[:2] == bytes([0xFF, 0xD8]) or data[:4] == bytes([0x89]) + b"PNG"):
                    data = b""
                tag = "v%d" % (time.time() * 1000)
                with LOCK:
                    VLCS["art"], VLCS["tag"] = data, tag
                    VLCS["state"]["has_art"] = bool(data)
                    VLCS["state"]["art_tag"] = tag
                if title:
                    print("%s - %s (VLC)" % (artist or "?", title))

        except Exception:
            # VLC fechado, ou interface HTTP desligada: so apaga a fonte
            with LOCK:
                if VLCS["state"]["title"] or VLCS["state"]["ok"]:
                    VLCS["state"].update(ok=False, playing=False, title="", artist="",
                                         album="", duration=0.0, position=0.0,
                                         has_art=False, updated=time.time())
        time.sleep(float(CFG["poll_seconds"]))


def start_vlc():
    threading.Thread(target=watch_vlc, daemon=True).start()


# ---------------------------------------------------------------- merge

def merge():
    """Quem toca ganha. Empatou, vale o player preferido do config."""
    want = CFG["prefer"] or []
    if isinstance(want, str):
        want = [want]
    want = [w.lower() for w in want if w]
    skip = [x.lower() for x in (CFG.get("ignore") or [])]

    def usable(st):
        app = (st.get("app") or "").lower()
        return bool(st.get("title")) and not any(x in app for x in skip)

    def pick(cand):
        pool = [c for c in cand if c[1].get("playing")] or cand
        for w in want:
            for c in pool:
                if w in (c[1].get("app") or "").lower():
                    return c
        return pool[0]

    while True:
        with LOCK:
            cand = [c for c in (("smtc", SMTC["state"], SMTC),
                                ("vlc", VLCS["state"], VLCS)) if usable(c[1])]
            if cand:
                chosen = pick(cand)
                STATUS.update(chosen[1])
                ART["bytes"], ART["tag"] = chosen[2]["art"], chosen[2]["tag"]
                STATUS["art_tag"] = chosen[2]["tag"]
                STATUS["has_art"] = bool(chosen[2]["art"])
            else:
                # nenhum player serve agora: overlay vazio, nao o ultimo que tocou
                STATUS.update(ok=True, playing=False, title="", artist="", album="",
                              app="", duration=0.0, position=0.0, has_art=False,
                              art_tag="", error="", updated=time.time())
                ART["bytes"], ART["tag"] = b"", ""
        time.sleep(0.3)


def start_merge():
    threading.Thread(target=merge, daemon=True).start()


# ---------------------------------------------------------------- demo

def start_demo():
    faixas = [("Paul Engemann", "Push It To The Limit", 253),
              ("Kavinsky", "Nightcall", 258),
              ("Daft Punk", "Veridis Quo", 345)]

    def run():
        i = 0
        while True:
            a, t, d = faixas[i % len(faixas)]
            for p in range(0, d, 2):
                with LOCK:
                    STATUS.update(ok=True, playing=True, title=t, artist=a,
                                  album="Demo", app="Demo", position=float(p),
                                  duration=float(d), pos_at=time.time(),
                                  has_art=False, error="", updated=time.time())
                time.sleep(1)
            i += 1
    threading.Thread(target=run, daemon=True).start()


# ---------------------------------------------------------------- HTTP

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=HERE, **kw)

    def log_message(self, *a):
        pass

    def end_headers(self):
        # evita o OBS servir uma versao antiga do overlay
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/status":
            with LOCK:
                body = json.dumps(STATUS).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/art":
            with LOCK:
                data = ART["bytes"]
            if not data:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if path in ("/", "/index.html"):
            self.path = "/musica.html"
        return super().do_GET()


def main():
    if "--demo" in sys.argv:
        start_demo()
    else:
        try:
            import winsdk  # noqa: F401
        except ImportError:
            print("Falta o winsdk. Rode:  pip install winsdk")
            return
        start_watch()
        if CFG["vlc"].get("enabled", True):
            start_vlc()
        start_merge()

    port = int(CFG["http_port"])
    # sem isto o Windows deixa DUAS pontes escutarem a mesma porta
    ThreadingHTTPServer.allow_reuse_address = False
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        print("A porta %d ja esta em uso: outra ponte da musica ja esta rodando." % port)
        return

    print("Overlay:  http://127.0.0.1:%d/" % port)
    print("JSON:     http://127.0.0.1:%d/status" % port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
