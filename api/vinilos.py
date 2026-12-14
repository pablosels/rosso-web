# -*- coding: utf-8 -*-
"""Vinilo del domingo: hoja "Vinilos ROSSO" (fecha, artista, disco, anio, spotify, nota, selector).

La portada y el título salen solos de Spotify (oEmbed público, sin llave) a partir de la liga
del álbum. Caché de 10 minutos. Filas cuyo artista empiece con "Ejemplo" se ignoran.
"""
import datetime as dt
import json
import os
import re
import time
from pathlib import Path

import google.auth
import requests
from google.auth.transport.requests import AuthorizedSession

SHEET_ID = os.environ.get("VINILOS_SHEET_ID", "")
_sesion = None
_cache = {"t": 0, "filas": []}
_oembed = {}


def _dias_de_show():
    """Fechas con show de boletos (boletos.json): ese domingo no hay vinilo y la cola no cae ahí."""
    try:
        datos = json.loads((Path(__file__).parent / "boletos.json").read_text(encoding="utf-8"))
        return {s["fecha"] for s in datos.get("shows", []) if s.get("visible", "no") != "no"}
    except Exception:   # noqa: BLE001 — sin catálogo, los domingos siguen como siempre
        return set()


DIAS_DE_SHOW = _dias_de_show()


def _session():
    global _sesion
    if _sesion is None:
        creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
        _sesion = AuthorizedSession(creds)
    return _sesion


def _fecha(txt, hoy):
    t = (txt or "").strip()
    f = None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%m/%d/%Y", "%d/%m/%y", "%d-%m-%y"):
        try:
            f = dt.datetime.strptime(t, fmt).date()
            break
        except ValueError:
            pass
    if not f:
        return None
    if os.environ.get("FECHAS_LITERAL") == "1":   # hoja ya en locale es_MX: sin adivinanzas
        return f
        # La hoja estaba en formato gringo: lo que se escribe como 10/09 (10 de septiembre) se guarda
    # como 9 de octubre, y 15/09 se vuelve 15 de diciembre. Se generan las lecturas posibles y se
    # toma la más cercana a hoy.
    cand = [f]
    if f.day <= 12 and f.day != f.month:
        try:
            cand.append(f.replace(month=f.day, day=f.month))
        except ValueError:
            pass
    else:
        lejos = abs((f.year - hoy.year) * 12 + f.month - hoy.month) >= 2
        if lejos:
            for m in (hoy.month, hoy.month % 12 + 1):
                try:
                    c = f.replace(year=hoy.year + (1 if m < hoy.month else 0), month=m)
                except ValueError:
                    continue
                if hoy - dt.timedelta(days=3) <= c <= hoy + dt.timedelta(days=21):
                    cand.append(c)
    return min(cand, key=lambda c: abs((c - hoy).days))


def spotify_info(url):
    """Portada, título y id del álbum vía oEmbed. Devuelve {} si no es una liga válida."""
    m = re.search(r"open\.spotify\.com/(?:intl-[a-z]+/)?(album|playlist|track)/([A-Za-z0-9]+)", url or "")
    if not m:
        return {}
    tipo, sid = m.group(1), m.group(2)
    if sid in _oembed:
        return _oembed[sid]
    info = {"tipo": tipo, "id": sid, "embed": f"https://open.spotify.com/embed/{tipo}/{sid}", "url": f"https://open.spotify.com/{tipo}/{sid}"}
    try:
        r = requests.get("https://open.spotify.com/oembed", params={"url": info["url"]}, timeout=10)
        if r.ok:
            j = r.json()
            info["portada"] = j.get("thumbnail_url", "")
            info["titulo_spotify"] = j.get("title", "")
    except Exception as e:
        print("oembed fallo:", e)
    _oembed[sid] = info
    return info


_itunes = {}


def itunes_portada(artista, disco):
    """Portada 600x600 desde la búsqueda pública de iTunes cuando no hay liga de Spotify."""
    clave = (artista + "|" + disco).lower()
    if clave in _itunes:
        return _itunes[clave]
    portada = ""
    try:
        r = requests.get("https://itunes.apple.com/search", params={"term": f"{artista} {disco}", "entity": "album", "limit": 5}, timeout=10)
        if r.ok:
            for res in r.json().get("results", []):
                if disco.lower().split("(")[0].strip()[:12] in res.get("collectionName", "").lower():
                    portada = res.get("artworkUrl100", "").replace("100x100bb", "600x600bb")
                    break
            if not portada and r.json().get("results"):
                portada = r.json()["results"][0].get("artworkUrl100", "").replace("100x100bb", "600x600bb")
    except Exception as e:
        print("itunes fallo:", e)
    _itunes[clave] = portada
    return portada


def filas(hoy=None):
    hoy = hoy or dt.date.today()
    if not SHEET_ID:
        return []
    if time.time() - _cache["t"] < 600 and _cache["filas"]:
        return _cache["filas"]
    r = None
    for intento in range(3):                 # Sheets a veces contesta 503; se reintenta
        r = _session().get(f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}/values/A1:H400", timeout=20)
        if r.status_code < 500:
            break
        time.sleep(1.5)
    r.raise_for_status()
    vals = r.json().get("values", [])
    if not vals:
        return []
    cab = [c.strip().lower() for c in vals[0]]
    con_fecha, cola = [], []
    for f in vals[1:]:
        d = {cab[i]: (f[i].strip() if i < len(f) else "") for i in range(len(cab))}
        if not d.get("disco") or d.get("artista", "").lower().startswith("ejemplo"):
            continue
        fecha = _fecha(d.get("fecha"), hoy)
        (con_fecha if fecha else cola).append((fecha, d))
    ocupados = {f.isoformat() for f, _ in con_fecha} | DIAS_DE_SHOW
    dom = proximo_domingo(hoy)
    for _, d in cola:                       # sin fecha: siguiente domingo libre, en el orden de la hoja
        while dom.isoformat() in ocupados:
            dom += dt.timedelta(days=7)
        ocupados.add(dom.isoformat())
        con_fecha.append((dom, d))
    out = []
    for fecha, d in con_fecha:
        sp = spotify_info(d.get("spotify", ""))
        portada = sp.get("portada", "") or itunes_portada(d.get("artista", ""), d.get("disco", ""))
        out.append({
            "fecha": fecha.isoformat(), "artista": d.get("artista", ""), "disco": d.get("disco", ""),
            "anio": d.get("anio", "") or d.get("año", ""), "nota": d.get("nota", ""), "selector": d.get("selector", ""),
            "spotify": sp.get("url", ""), "embed": sp.get("embed", ""), "portada": portada, "auto": not d.get("fecha"),
        })
    out.sort(key=lambda x: x["fecha"])
    _cache.update(t=time.time(), filas=out)
    return out


def proximo_domingo(hoy=None):
    hoy = hoy or dt.date.today()
    return hoy + dt.timedelta(days=(6 - hoy.weekday()) % 7)


def actual(hoy=None):
    """El disco del próximo domingo (o de hoy si es domingo) y los últimos 8 anteriores."""
    hoy = hoy or dt.date.today()
    dom = proximo_domingo(hoy)
    todos = filas(hoy)
    ahora = next((x for x in todos if x["fecha"] == dom.isoformat()), None)
    if not ahora:   # si no está capturado el próximo, se muestra el más reciente
        pasados = [x for x in todos if x["fecha"] <= dom.isoformat()]
        ahora = pasados[-1] if pasados else None
    anteriores = [x for x in todos if x["fecha"] < (ahora["fecha"] if ahora else dom.isoformat())][-8:][::-1]
    return {"domingo": dom.isoformat(), "vinilo": ahora, "anteriores": anteriores}


def falta_domingo(hoy=None):
    hoy = hoy or dt.date.today()
    dom = proximo_domingo(hoy)
    if dom.isoformat() in DIAS_DE_SHOW:   # domingo de show: no hay disco que capturar
        return False
    return not any(x["fecha"] == dom.isoformat() for x in filas(hoy))
