# -*- coding: utf-8 -*-
"""Agenda semanal de DJs: se lee de la hoja de Google "Agenda ROSSO".

Columnas (fila 1): fecha, hora, dj, genero, instagram, preventa, destacado, pago, pagado, notas.
La hoja se comparte como lector con la cuenta de servicio del servicio de Cloud Run;
se lee con las credenciales por defecto (ADC), sin llaves en el código.
"""
import datetime as dt
import os
import re

import google.auth
from google.auth.transport.requests import AuthorizedSession

SHEET_ID = os.environ.get("AGENDA_SHEET_ID", "")
RANGO = "A1:L400"
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
DIAS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MESES_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

_sesion = None


def _session():
    global _sesion
    if _sesion is None:
        creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
        _sesion = AuthorizedSession(creds)
    return _sesion


def _fecha(txt, hoy=None):
    """Lee la fecha de la celda. Si la hoja esta en formato gringo y volteo dia y mes
    (03/09 -> 9 de marzo), lo detecta: una fecha ya pasada cuyo volteo cae en los
    proximos meses se toma como el volteo."""
    t = (txt or "").strip()
    fecha = None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%m/%d/%Y", "%d/%m/%y", "%d-%m-%y"):
        try:
            fecha = dt.datetime.strptime(t, fmt).date()
            break
        except ValueError:
            pass
    if not fecha:
        return None
    if os.environ.get("FECHAS_LITERAL") == "1":   # hoja ya en locale es_MX: sin adivinanzas
        return fecha
    hoy = hoy or dt.date.today()
    # La hoja estaba en formato gringo: lo que se escribe como 10/09 (10 de septiembre) se guarda
    # como 9 de octubre, y 15/09 se vuelve 15 de diciembre. Se generan las lecturas posibles y se
    # toma la más cercana a hoy.
    cand = [fecha]
    if fecha.day <= 12 and fecha.day != fecha.month:
        try:
            cand.append(fecha.replace(month=fecha.day, day=fecha.month))
        except ValueError:
            pass
    else:
        lejos = abs((fecha.year - hoy.year) * 12 + fecha.month - hoy.month) >= 2
        if lejos:
            for m in (hoy.month, hoy.month % 12 + 1):
                try:
                    c = fecha.replace(year=hoy.year + (1 if m < hoy.month else 0), month=m)
                except ValueError:
                    continue
                if hoy - dt.timedelta(days=3) <= c <= hoy + dt.timedelta(days=21):
                    cand.append(c)
    return min(cand, key=lambda c: abs((c - hoy).days))


def _ig(handle):
    h = (handle or "").strip()
    if not h:
        return None
    if h.startswith("http"):
        m = re.search(r"instagram\.com/([A-Za-z0-9_.]+)", h)
        h = m.group(1) if m else ""
    return h.lstrip("@").strip("/") or None


def leer_filas():
    if not SHEET_ID:
        return []
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}/values/{RANGO}"
    r = _session().get(url, timeout=20)
    r.raise_for_status()
    filas = r.json().get("values", [])
    if not filas:
        return []
    cab = [c.strip().lower() for c in filas[0]]
    out = []
    for f in filas[1:]:
        d = {cab[i]: (f[i].strip() if i < len(f) else "") for i in range(len(cab))}
        fecha = _fecha(d.get("fecha"))
        dj = d.get("dj", "")
        if not fecha or not dj or dj.lower().startswith("ejemplo"):
            continue
        pago = re.sub(r"[^0-9.]", "", d.get("pago", "") or "")
        out.append({
            "_pago": float(pago) if pago else 0.0,          # privado: nunca sale por /agenda
            "_pagado": d.get("pagado", "").strip().lower() in ("si", "sí", "x", "1", "true", "pagado"),
            "fecha": fecha.isoformat(),
            "dia": DIAS[fecha.weekday()],
            "fecha_larga": f"{DIAS[fecha.weekday()].capitalize()} {fecha.day} de {MESES[fecha.month - 1]}",
            "fecha_larga_en": f"{DIAS_EN[fecha.weekday()]}, {MESES_EN[fecha.month - 1]} {fecha.day}",
            "hora": re.sub(r"\s*(AM|PM)$", lambda m: " " + m.group(1).lower(), d.get("hora", "").strip()),
            "dj": dj,
            "slug": slug(dj),
            "genero": d.get("genero", ""),
            "instagram": _ig(d.get("instagram")),
            "preventa": d.get("preventa", "") if d.get("preventa", "").startswith("http") else "",
            "destacado": d.get("destacado", "").strip().lower() in ("si", "sí", "x", "1", "true"),
            "_notas": d.get("notas", ""),
        })
    out.sort(key=lambda x: (x["fecha"], x["hora"]))
    return out


def ilegibles():
    """Renglones de la hoja que traen DJ pero cuya fecha no se pudo leer (se descartan del sitio).
    Devuelve [(numero_de_fila, texto_de_la_fecha, dj)] para avisarlo en el recordatorio."""
    if not SHEET_ID:
        return []
    r = _session().get(f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}/values/{RANGO}", timeout=20)
    r.raise_for_status()
    filas = r.json().get("values", [])
    if not filas:
        return []
    cab = [c.strip().lower() for c in filas[0]]
    out = []
    for n, f in enumerate(filas[1:], start=2):
        d = {cab[i]: (f[i].strip() if i < len(f) else "") for i in range(len(cab))}
        dj = d.get("dj", "")
        if dj and not dj.lower().startswith("ejemplo") and not _fecha(d.get("fecha")):
            out.append((n, d.get("fecha", ""), dj))
    return out


DJS_SHEET_ID = os.environ.get("DJS_SHEET_ID", "")
_fichas = {"t": 0, "datos": {}}


def fichas():
    """Hoja opcional "DJs ROSSO": dj, bio, trago, musica (liga a SoundCloud/Mixcloud/Spotify), foto (liga a imagen)."""
    import time as _t
    if not DJS_SHEET_ID:
        return {}
    if _t.time() - _fichas["t"] < 600 and _fichas["datos"]:
        return _fichas["datos"]
    try:
        r = _session().get(f"https://sheets.googleapis.com/v4/spreadsheets/{DJS_SHEET_ID}/values/A1:F300", timeout=20)
        r.raise_for_status()
        filas = r.json().get("values", [])
        cab = [c.strip().lower() for c in filas[0]] if filas else []
        out = {}
        for f in filas[1:]:
            d = {cab[i]: (f[i].strip() if i < len(f) else "") for i in range(len(cab))}
            if d.get("dj"):
                out[slug(d["dj"])] = {"bio": d.get("bio", "")[:600], "trago": d.get("trago", "")[:60],
                                      "musica": d.get("musica", "") if d.get("musica", "").startswith("http") else "",
                                      "foto": d.get("foto", "") if d.get("foto", "").startswith("http") else ""}
        _fichas.update(t=_t.time(), datos=out)
    except Exception as e:
        print("fichas de DJ no leídas:", e)
    return _fichas["datos"]


def slug(nombre):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(nombre or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def djs(hoy=None):
    """Todos los selectores con cuántas veces han tocado y cuándo vuelven."""
    hoy = hoy or dt.date.today()
    por = {}
    for x in leer_filas():
        k = slug(x["dj"])
        if not k:
            continue
        d = por.setdefault(k, {"slug": k, "dj": x["dj"], "genero": x["genero"], "instagram": x["instagram"], "fechas": 0, "proxima": None, "ultima": None})
        d["fechas"] += 1
        if x["genero"]:
            d["genero"] = x["genero"]
        if x["instagram"]:
            d["instagram"] = x["instagram"]
        if x["fecha"] >= hoy.isoformat():
            if not d["proxima"] or x["fecha"] < d["proxima"]:
                d["proxima"] = x["fecha"]
        else:
            if not d["ultima"] or x["fecha"] > d["ultima"]:
                d["ultima"] = x["fecha"]
    return sorted(por.values(), key=lambda d: (d["proxima"] or "9999", -d["fechas"]))


def dj(k, hoy=None):
    hoy = hoy or dt.date.today()
    filas = [_publica(x) for x in leer_filas() if slug(x["dj"]) == k]
    if not filas:
        return None
    base = next((d for d in djs(hoy) if d["slug"] == k), None)
    if base:
        base = dict(base, **fichas().get(k, {}))
    semana = [x for x in proximas(dias=7, hoy=hoy) if slug(x["dj"]) != k][:5]
    return {"perfil": base, "semana": semana, "proximas": [x for x in filas if x["fecha"] >= hoy.isoformat()],
            "pasadas": [x for x in filas if x["fecha"] < hoy.isoformat()][::-1][:24]}


def _publica(x):
    return {k: v for k, v in x.items() if not k.startswith("_")}


def proximas(dias=21, hoy=None):
    hoy = hoy or dt.date.today()
    lim = hoy + dt.timedelta(days=dias)
    return [_publica(x) for x in leer_filas() if hoy.isoformat() <= x["fecha"] <= lim.isoformat()]


def pagos_pendientes(dias=45, hoy=None):
    """DJs ya tocaron (fecha pasada), con monto y sin marcar pagado."""
    hoy = hoy or dt.date.today()
    desde = hoy - dt.timedelta(days=dias)
    return [x for x in leer_filas()
            if desde.isoformat() <= x["fecha"] < hoy.isoformat() and x["_pago"] > 0 and not x["_pagado"]]


def semana_faltante(hoy=None):
    """Noches de esta semana (mar–dom desde hoy) sin fila en la hoja. Para el recordatorio del lunes."""
    hoy = hoy or dt.date.today()
    lunes = hoy - dt.timedelta(days=hoy.weekday())
    con_fila = {x["fecha"] for x in leer_filas()}
    faltan = []
    for i in range(1, 7):  # martes..domingo
        d = lunes + dt.timedelta(days=i)
        if d >= hoy and d.isoformat() not in con_fila:
            faltan.append(f"{DIAS[d.weekday()]} {d.day}")
    return faltan
