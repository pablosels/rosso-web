# -*- coding: utf-8 -*-
"""Pruebas de POST /produccion (locación) sin red: Telegram, bucket, PDF y correo simulados.

Reglas de Pablo del 20-dic-2026: nada con menos de 7 días contados en la CDMX (no en el UTC
del servidor), productora y «¿Qué van a grabar?» obligatorios, línea 🟡 hasta arriba del aviso
cuando no sabemos qué van a grabar, y las condiciones nuevas del PDF.
21-dic-2026: la cotización de locación vence 7 días antes del llamado (eventos sigue en 2),
el depósito se reembolsa «al llamado», la cancelación va también en la página, y si la
cotización vence el mismo día (pidieron justo a 7 días) el aviso abre con ⏰.
Uso: python -I herramientas/prueba_locacion.py api"""
import datetime as dt
import os
import sys

API_DIR = os.path.abspath(sys.argv[1])
RAIZ = os.path.dirname(API_DIR)
for k in ("BUCKET", "TELEGRAM_TOKEN_ROSSO", "TELEGRAM_CHAT_ID_ROSSO", "GMAIL_USER", "GMAIL_APP_PASSWORD", "K_SERVICE"):
    os.environ.pop(k, None)
sys.path.insert(0, API_DIR)
os.chdir(API_DIR)

import app as appmod          # noqa: E402
import correo as correo_mod   # noqa: E402

# ---------------- efectos simulados: nada sale a la red
TG, GUARDADO, PDFS = [], [], []
appmod.telegram = lambda texto, archivo=None, nombre_archivo=None: (TG.append(texto), True)[1]
appmod.guardar = lambda nombre, datos, content_type="application/json": GUARDADO.append(nombre)
appmod.pdf_cotizacion.generar = lambda cfg, salida: PDFS.append(cfg)
appmod.correo_mod.crear_borrador = lambda *a, **k: False
assert not appmod.BUCKET and not appmod.correo_mod.configurado(), "la prueba no debe tocar bucket ni Gmail"

# ---------------- reloj controlable (UTC, como en Cloud Run)
UTC = dt.timezone.utc
MEDIODIA = dt.datetime(2026, 12, 20, 18, 0, tzinfo=UTC)   # domingo 20-dic-2026, 12:00 pm en la CDMX
RELOJ = {"t": MEDIODIA}
appmod._ahora_utc = lambda: RELOJ["t"]


class LectorNulo:
    """Lo mismo que app._LectorNulo: lo que queda si lector.py no carga."""
    leer = staticmethod(lambda *a, **k: [])
    freno = staticmethod(lambda *a, **k: False)
    muta_crew = staticmethod(lambda *a, **k: False)
    bloque_telegram = staticmethod(lambda *a, **k: "")
    bloque_pdf = staticmethod(lambda *a, **k: None)


C = appmod.app.test_client()
LINEA_VAGO = "\U0001F7E1 <b>NO SABEMOS QUÉ VAN A GRABAR: pregúntalo antes de aceptar</b>"
LINEA_HOY = "\u23F0 <b>LA COTIZACIÓN VENCE HOY: decide hoy o declínala</b>"
CLARO = ("Videoclip del sencillo «Neón» de la banda Los Daniels para su disco nuevo; se estrena "
         "en YouTube y en el Instagram de la banda en enero.")


def pedir(**kw):
    d = {"nombre": "Ana López", "whatsapp": "55 1234 5678", "proyecto": "Daniels Films", "tipo": "video",
         "fecha": "2027-01-03", "hora": "9:00 am", "horas": 4, "crew": 8, "mensaje": CLARO, "canal": "prueba"}
    d.update(kw)
    TG.clear()
    GUARDADO.clear()
    PDFS.clear()
    return C.post("/produccion", json=d)


OK, FALLAS = [], []


def prueba(nombre, cond, detalle=""):
    (OK if cond else FALLAS).append(nombre)
    print(("  ok  " if cond else "  XX  ") + nombre + ("" if cond else f"  -> {detalle}"))


def lineas():
    return TG[0].split("\n") if TG else []


# ======================================================================
print("\n[hoy en la CDMX]")
prueba("mediodía: hoy es el 20", appmod.hoy_cdmx() == dt.date(2026, 12, 20), appmod.hoy_cdmx())
RELOJ["t"] = dt.datetime(2026, 12, 21, 2, 30, tzinfo=UTC)
prueba("8:30 pm en la CDMX: el servidor (UTC) ya va en el 21 y la CDMX sigue en el 20",
       RELOJ["t"].date() == dt.date(2026, 12, 21) and appmod.hoy_cdmx() == dt.date(2026, 12, 20), appmod.hoy_cdmx())
RELOJ["t"] = dt.datetime(2026, 12, 21, 5, 59, tzinfo=UTC)
prueba("11:59 pm en la CDMX sigue siendo el 20", appmod.hoy_cdmx() == dt.date(2026, 12, 20), appmod.hoy_cdmx())
RELOJ["t"] = dt.datetime(2026, 12, 21, 6, 0, tzinfo=UTC)
prueba("medianoche en la CDMX ya es el 21", appmod.hoy_cdmx() == dt.date(2026, 12, 21), appmod.hoy_cdmx())
RELOJ["t"] = dt.datetime(2026, 12, 21, 3, 30, tzinfo=dt.timezone(dt.timedelta(hours=1)))
prueba("un reloj con hora de España también se lleva a la CDMX", appmod.hoy_cdmx() == dt.date(2026, 12, 20), appmod.hoy_cdmx())
RELOJ["t"] = MEDIODIA

print("\n[7 días de anticipación]")
r = pedir(fecha="2026-12-26")
j = r.get_json()
prueba("a 6 días: 400", r.status_code == 400, (r.status_code, j))
prueba("a 6 días: dice cuál es la fecha más próxima",
       j.get("error") == "Pedimos al menos 7 días de anticipación: la fecha más próxima que podemos tomar es el "
                         "domingo 27 de diciembre de 2026.", j)
prueba("a 6 días: también en inglés",
       j.get("error_en") == "We ask for at least 7 days' notice: the earliest date we can take is Sunday, "
                            "December 27, 2026.", j)
prueba("a 6 días: no avisa ni guarda nada", not TG and not GUARDADO and not PDFS, (TG, GUARDADO))
r = pedir(fecha="2026-12-20")
prueba("hoy mismo: 400 por anticipación, no por «ya pasó»",
       r.status_code == 400 and r.get_json().get("error", "").startswith("Pedimos al menos 7 días"), r.get_json())
r = pedir(fecha="2026-12-27")
j = r.get_json()
prueba("a 7 días exactos: 200 con folio", r.status_code == 200 and j.get("ok") is True
       and str(j.get("folio", "")).startswith("P261227-"), (r.status_code, j))
prueba("a 7 días: avisa a Pablo y guarda la solicitud",
       len(TG) == 1 and GUARDADO == [f"producciones/{j.get('folio')}.json"], (len(TG), GUARDADO))
prueba("a 7 días: arma el PDF", len(PDFS) == 1, len(PDFS))
r = pedir(fecha="2027-02-10")
prueba("una fecha lejana pasa", r.status_code == 200, r.get_json())

print("\n[la orilla de la noche: el servidor ya va en mañana, la CDMX sigue en hoy]")
RELOJ["t"] = dt.datetime(2026, 12, 21, 2, 30, tzinfo=UTC)
r = pedir(fecha="2026-12-27")
prueba("8:30 pm CDMX: el 27 sigue a 7 días y pasa (con la fecha UTC salía 400)", r.status_code == 200, r.get_json())
r = pedir(fecha="2026-12-26")
prueba("8:30 pm CDMX: el 26 no, y la más próxima sigue siendo el 27",
       r.status_code == 400 and "domingo 27 de diciembre de 2026" in r.get_json().get("error", ""), r.get_json())
r = pedir(fecha="2026-12-20")
prueba("8:30 pm CDMX: el 20 todavía no «ya pasó»",
       r.status_code == 400 and "ya pasó" not in r.get_json().get("error", ""), r.get_json())
RELOJ["t"] = dt.datetime(2026, 12, 21, 6, 0, tzinfo=UTC)
r = pedir(fecha="2026-12-27")
prueba("ya es el 21 en la CDMX: el 27 queda a 6 días y la más próxima es el lunes 28",
       r.status_code == 400 and "lunes 28 de diciembre de 2026" in r.get_json().get("error", "")
       and "Monday, December 28, 2026" in r.get_json().get("error_en", ""), r.get_json())
RELOJ["t"] = MEDIODIA

print("\n[fecha pasada y campos obligatorios]")
r = pedir(fecha="2026-12-19")
j = r.get_json()
prueba("fecha pasada: 400", r.status_code == 400 and j.get("error") == "la fecha ya pasó" and j.get("error_en"), j)
r = pedir(proyecto="")
j = r.get_json()
prueba("sin productora o proyecto: 400", r.status_code == 400 and "productora" in j.get("error", "")
       and "production company" in j.get("error_en", ""), j)
r = pedir(proyecto="   ")
prueba("productora en blanco: 400", r.status_code == 400 and "productora" in r.get_json().get("error", ""), r.get_json())
r = pedir(mensaje="")
j = r.get_json()
prueba("sin qué van a grabar: 400", r.status_code == 400
       and j.get("error") == "Cuéntanos qué van a grabar: de qué trata, para qué marca o cliente y dónde se va a publicar."
       and j.get("error_en", "").startswith("Tell us what you will shoot"), j)
r = pedir(mensaje=None)
prueba("mensaje nulo: 400", r.status_code == 400 and "qué van a grabar" in r.get_json().get("error", ""), r.get_json())
r = pedir(mensaje="  \n ")
prueba("mensaje en blanco: 400", r.status_code == 400, r.get_json())
r = pedir(fecha="mañana")
prueba("fecha ilegible: 400 con inglés", r.status_code == 400 and r.get_json().get("error_en"), r.get_json())
r = pedir(nombre="")
prueba("sin nombre: 400 con inglés", r.status_code == 400 and r.get_json().get("error_en"), r.get_json())
prueba("ningún rechazo avisó ni guardó", not TG and not GUARDADO, (TG, GUARDADO))

print("\n[aviso de Telegram: ¿sabemos qué van a grabar?]")
r = pedir(mensaje="Video para redes", proyecto="Nike")
prueba("vago: igual se cotiza (cotizamos a cualquiera)", r.status_code == 200 and len(TG) == 1, r.get_json())
prueba("vago: la 🟡 es la primera línea, en negritas", lineas()[:1] == [LINEA_VAGO], lineas()[:2])
prueba("vago: le sigue una línea en blanco", lineas()[1:2] == [""], lineas()[:3])
r = pedir(mensaje="Queremos grabar un video comercial, sesión de fotos y contenido para redes sociales: "
                  "producción audiovisual de la marca, campaña de publicidad.", proyecto="Productora")
prueba("sólo palabras genéricas (aunque sean muchas): 🟡", lineas()[:1] == [LINEA_VAGO], lineas()[:2])
r = pedir(mensaje="Video para redes", proyecto="Grupo Fílmico Mexicano del Norte SA de CV")
prueba("una productora de nombre largo no tapa un mensaje vago: 🟡", r.status_code == 200
       and lineas()[:1] == [LINEA_VAGO], lineas()[:2])
# jueves 31: fecha premium, abrimos (el llamado de 3 pm no cabe) y el mensaje pide no pagar renta (rojo del lector)
r = pedir(mensaje="Video para redes, sin renta", fecha="2026-12-31", hora="3:00 pm")
ls = [x for x in lineas() if x]
prueba("vago con los otros avisos: la 🟡 va antes que todos", ls[:1] == [LINEA_VAGO]
       and ls[1].startswith("\U0001F534 <b>NO MANDAR") and ls[2].startswith("\U0001F534 <b>FECHA PREMIUM")
       and ls[3].startswith("🚫 <b>NO MANDAR SIN REVISAR EL HORARIO"), ls[:5])
r = pedir()
prueba("mensaje claro: sin 🟡", r.status_code == 200 and "NO SABEMOS QUÉ VAN A GRABAR" not in TG[0]
       and lineas()[0].startswith("🎬"), lineas()[:2])
prueba("mensaje claro: el mensaje sigue llegando a Pablo", "Los Daniels" in TG[0], TG[0][-400:])
lector_real = appmod.lector
appmod.lector = LectorNulo()
try:
    r = pedir(mensaje="video")
    prueba("sin lector.py (_LectorNulo) la 🟡 sale igual", r.status_code == 200 and lineas()[:1] == [LINEA_VAGO], lineas()[:2])
    r = pedir()
    prueba("sin lector.py, un mensaje claro tampoco la lleva", r.status_code == 200 and "NO SABEMOS" not in TG[0], lineas()[:2])
finally:
    appmod.lector = lector_real

print("\n[aviso: la cotización vence hoy (Pablo, 21-dic)]")
RELOJ["t"] = MEDIODIA   # domingo 20-dic en la CDMX
r = pedir(fecha="2026-12-27")
prueba("a 7 días: la ⏰ es la primera línea, en negritas, y le sigue una en blanco",
       r.status_code == 200 and lineas()[:2] == [LINEA_HOY, ""], lineas()[:3])
prueba("a 7 días: el resto del aviso sigue igual (🎬 después)", lineas()[2:3] and lineas()[2].startswith("🎬"),
       lineas()[:4])
r = pedir(fecha="2026-12-28")
prueba("a 8 días: sin ⏰ (vence mañana)", r.status_code == 200 and "VENCE HOY" not in TG[0]
       and lineas()[0].startswith("🎬"), lineas()[:2])
r = pedir(fecha="2027-02-10")
prueba("fecha lejana: sin ⏰", r.status_code == 200 and "VENCE HOY" not in TG[0], lineas()[:2])
r = pedir(fecha="2026-12-27", mensaje="Video para redes")
prueba("a 7 días y vago: ⏰ y luego 🟡, las dos arriba", [x for x in lineas() if x][:2] == [LINEA_HOY, LINEA_VAGO],
       lineas()[:4])
r = pedir(fecha="2026-12-27", email="ana@example.com")
prueba("al cliente no le cambia nada: el PDF no dice «vence hoy»",
       PDFS and "VENCE HOY" not in str(PDFS[0]) and "vence hoy" not in str(PDFS[0]).lower(), PDFS[:1])
RELOJ["t"] = dt.datetime(2026, 12, 21, 2, 30, tzinfo=UTC)   # 8:30 pm del 20 en la CDMX; el servidor ya va en el 21
r = pedir(fecha="2026-12-27")
prueba("8:30 pm CDMX: el 27 sigue a 7 días y lleva ⏰ (se cuenta con el hoy de la CDMX)",
       r.status_code == 200 and lineas()[:1] == [LINEA_HOY], lineas()[:2])
r = pedir(fecha="2026-12-28")
prueba("8:30 pm CDMX: el 28 sigue a 8 días, sin ⏰ (con la fecha UTC habría salido)",
       r.status_code == 200 and "VENCE HOY" not in TG[0], lineas()[:2])
RELOJ["t"] = dt.datetime(2026, 12, 21, 6, 0, tzinfo=UTC)    # medianoche: ya es el 21 en la CDMX
r = pedir(fecha="2026-12-28")
prueba("ya es el 21 en la CDMX: el 28 queda a 7 días y ahora sí lleva ⏰",
       r.status_code == 200 and lineas()[:1] == [LINEA_HOY], lineas()[:2])
RELOJ["t"] = MEDIODIA

print("\n[proyecto_vago]")
vago = appmod.proyecto_vago
prueba("claro: no es vago, con o sin la productora", vago(CLARO, "Daniels Films") is False and vago(CLARO) is False)
prueba("claro en inglés: no es vago", vago("Music video for the band Little Jesus, new single Fiesta, premiering on "
                                            "YouTube and Spotify in January", "Jesus Films") is False)
prueba("«Sesión de fotos para contenido de redes sociales»: vago",
       vago("Sesión de fotos para contenido de redes sociales", "") is True)
prueba("corto aunque concreto («Comercial de Tecate para Instagram»): vago",
       vago("Comercial de Tecate para Instagram") is True)
# la productora es obligatoria: su nombre no dice qué se graba y no debe tapar un mensaje vago
prueba("sólo logística (sábado, mañana, 5 personas, cuánto cuesta): vago",
       vago("Hola, buenas tardes, queremos rentar el espacio para una sesión de fotos el próximo sábado en la "
            "mañana, somos un equipo de 5 personas, ¿cuánto cuesta?", "Ana") is True)
prueba("«Comercial para redes sociales» con una productora de muchas palabras: vago",
       vago("Comercial para redes sociales", "Estudio Creativo Luna Roja Producciones Audiovisuales") is True)
prueba("«Video para redes» con una productora de muchas palabras: vago",
       vago("Video para redes", "Grupo Fílmico Mexicano del Norte SA de CV") is True)
prueba("un mensaje que sólo repite el nombre de la productora: vago",
       vago("Somos Estudio Creativo Luna Roja Producciones Audiovisuales y queremos grabar un comercial para redes",
            "Estudio Creativo Luna Roja Producciones Audiovisuales") is True)
prueba("fechas, horas y precio en inglés tampoco cuentan: vago",
       vago("Hi, we would like to rent the space next Saturday January 9 from 9am to 5pm for a photo shoot, "
            "how much does it cost? Is it available?", "Ana Studio") is True)
prueba("vacío: vago", vago("") is True and vago("", "") is True)
prueba("None: vago", vago(None, None) is True)
prueba("número: vago, sin tronar", vago(12345, 678) is True)
prueba("lista o dict: no truena", vago(["video", "comercial"], {"a": 1}) is True)


class Raro:
    def __format__(self, spec):
        raise RuntimeError("no me formatees")


prueba("un objeto que truena al leerlo cuenta como vago", vago(Raro()) is True and vago(CLARO, Raro()) is True)
prueba("emojis y otros alfabetos: no truena", vago("🎬🎬 撮影 съёмка", "🎥") is True)
prueba("repetir una palabra no la vuelve concreta", vago("video " * 30) is True)

print("\n[PDF: condiciones]")
r = pedir()
cfg = PDFS[0] if PDFS else {}
cond = next((b["items"] for b in cfg.get("bloques", []) if b.get("titulo") == "Condiciones"), [])
todo = "\n".join(cond)
NUEVAS = ["Apartado del 50% para bloquear la fecha; el saldo y el depósito, a más tardar 48 horas antes del llamado.",
          "La fecha se confirma cuando aprobamos el proyecto: qué se graba, para quién y dónde se publica.",
          "Cancelación: con 7 días o más de aviso, el apartado se usa para otra fecha dentro de los 3 meses "
          "siguientes; con menos, no se devuelve."]
for n in NUEVAS:
    prueba("trae: " + n[:60] + "…", n in cond, cond)
prueba("ya no dice «el resto el día del llamado»", cond and "el resto el día del llamado" not in todo, todo)
dep = next((x for x in cond if x.startswith("Depósito en garantía")), "")
prueba("el depósito se paga con el saldo, se reembolsa en 48 h y no sustituye al apartado",
       "$10,000" in dep and "junto con el saldo" in dep and "48 horas siguientes" in dep
       and "no sustituye al apartado" in dep, dep)
prueba("el depósito se reembolsa en las 48 horas siguientes AL LLAMADO (Pablo, 21-dic)",
       "se reembolsa dentro de las 48 horas siguientes al llamado si el espacio se entrega sin daños" in dep
       and "a la producción" not in dep, dep)


def pos(prefijo):
    return next((i for i, x in enumerate(cond) if x.startswith(prefijo)), -1)


orden = [pos("Apartado del 50%"), pos("Depósito en garantía"), pos("La fecha se confirma"),
         pos("Cancelación"), pos("Carta responsiva")]
prueba("orden: pagos, aprobación, cancelación y luego lo demás", -1 not in orden and orden == sorted(orden), orden)
prueba("el correo al cliente pide la aprobación y el pago 48 h antes",
       "aprobemos el proyecto" in correo_mod.texto_locacion(
           {"nombre": "Ana López", "proyecto": "Daniels Films", "fecha_larga": "Domingo 27 de diciembre de 2026"}, "P1")
       and "a más tardar 48 horas antes del llamado" in correo_mod.texto_locacion(
           {"nombre": "Ana", "fecha_larga": "x"}, "P1"))

print("\n[vigencia: la locación vence 7 días antes del llamado (Pablo, 21-dic)]")


def vigencia_pdf(**kw):
    r = pedir(**kw)
    c = next((b["items"] for b in (PDFS[0] if PDFS else {}).get("bloques", []) if b.get("titulo") == "Condiciones"), [])
    return r, next((x for x in c if x.startswith("Precios en pesos")), "")


RELOJ["t"] = MEDIODIA   # hoy en la CDMX: domingo 20-dic-2026
r, v = vigencia_pdf(fecha="2026-12-27")
prueba("a 7 días exactos: vence hoy mismo, 7 días antes del llamado",
       v == "Precios en pesos mexicanos, antes de IVA. Cotización emitida el domingo 20 de diciembre de 2026, "
            "vigente hasta el domingo 20 de diciembre de 2026. Ninguna fecha se aparta a menos de 7 días "
            "del llamado.", v)
r, v = vigencia_pdf(fecha="2027-01-03")
prueba("a 14 días: vence el 27-dic (7 antes del llamado), no el 1-ene (2 antes, como eventos)",
       "vigente hasta el domingo 27 de diciembre de 2026." in v, v)
r, v = vigencia_pdf(fecha="2027-01-06")
prueba("a 17 días: los 7 antes y los 10 de vigencia caen el mismo día (30-dic)",
       "vigente hasta el miércoles 30 de diciembre de 2026." in v, v)
r, v = vigencia_pdf(fecha="2027-02-10")
prueba("fecha lejana: como toda cotización, no vale más de 10 días",
       "vigente hasta el miércoles 30 de diciembre de 2026." in v, v)
prueba("la línea dice que ninguna fecha se aparta a menos de 7 días del llamado",
       v.endswith(" Ninguna fecha se aparta a menos de 7 días del llamado."), v)
RELOJ["t"] = dt.datetime(2026, 12, 21, 2, 30, tzinfo=UTC)   # 8:30 pm del 20 en la CDMX; el servidor ya va en el 21
r, v = vigencia_pdf(fecha="2026-12-27")
prueba("8:30 pm CDMX: emitida y vigente el 20, no el 21 del servidor",
       r.status_code == 200 and "emitida el domingo 20 de diciembre de 2026, vigente hasta el domingo 20 de "
                                "diciembre de 2026." in v, v)
RELOJ["t"] = MEDIODIA

vl = appmod.vence_locacion
malas = []
for d0 in range(0, 400, 7):
    hoy0 = dt.date(2026, 1, 1) + dt.timedelta(days=d0)
    for k in range(7, 90):
        f0 = hoy0 + dt.timedelta(days=k)
        x = vl(f0, hoy0)
        if not (hoy0 <= x <= f0 - dt.timedelta(days=7) and x <= hoy0 + dt.timedelta(days=10)
                and x == min(hoy0 + dt.timedelta(days=10), f0 - dt.timedelta(days=7))):
            malas.append((hoy0, f0, x))
prueba("vence_locacion: nunca después de 7 días antes del llamado, nunca antes de hoy, máximo 10 días "
       "(57 «hoy» × 83 fechas)", not malas, malas[:5])
prueba("vence_locacion: una fecha que no debió llegar (a 3 días) no imprime una vigencia pasada",
       vl(dt.date(2026, 12, 23), dt.date(2026, 12, 20)) == dt.date(2026, 12, 20))


def vigencia_vieja(fecha, idioma, hoy):
    """texto_vigencia tal como estaba en 71b989f (eventos), con el hoy fijo."""
    es = idioma == "es"
    vence = min(hoy + dt.timedelta(days=10), fecha - dt.timedelta(days=2))
    if vence <= hoy:
        vence = max(hoy, fecha - dt.timedelta(days=1))
    _hoy = appmod.tf.fecha_larga(hoy, idioma)
    _ven = appmod.tf.fecha_larga(vence, idioma)
    if es:
        _hoy, _ven = _hoy[0].lower() + _hoy[1:], _ven[0].lower() + _ven[1:]
    return (f"Cotización emitida el {_hoy}, vigente hasta el {_ven}." if es
            else f"Proposal issued {_hoy}, valid until {_ven}.")


tv = appmod.texto_vigencia
distintas = []
for d0 in range(0, 400, 5):
    hoy0 = dt.date(2026, 1, 1) + dt.timedelta(days=d0)
    for k in range(0, 60):
        f0 = hoy0 + dt.timedelta(days=k)
        for idi in ("es", "en"):
            if tv(f0, idi, hoy=hoy0) != vigencia_vieja(f0, idi, hoy0):
                distintas.append((hoy0, f0, idi))
prueba("eventos no cambia: 10 días o 2 antes del evento, idéntico a antes (80 «hoy» × 60 fechas × es/en)",
       not distintas, distintas[:5])
for _intento in range(2):   # usa el reloj real: si cruza la medianoche, se repite una vez
    hoy_srv = dt.date.today()
    _srv_ok = all(tv(hoy_srv + dt.timedelta(days=k), "es") == vigencia_vieja(hoy_srv + dt.timedelta(days=k), "es", hoy_srv)
                  for k in range(0, 30))
    if dt.date.today() == hoy_srv:
        break
prueba("eventos sigue usando la fecha del servidor cuando no le pasan hoy", _srv_ok)
prueba("eventos: ni rastro de los 7 días de locación",
       all("7 días" not in tv(hoy_srv + dt.timedelta(days=k), "es") for k in range(0, 30)))
# los casos sueltos de rosso-eventos copian texto_vigencia por ast con solo dt y tf a la mano
import ast  # noqa: E402
_src = open(os.path.join(API_DIR, "app.py"), encoding="utf-8").read()
_G = {"dt": dt, "tf": appmod.tf}
for _n in ast.parse(_src).body:
    if isinstance(_n, ast.FunctionDef) and _n.name == "texto_vigencia":
        exec(ast.get_source_segment(_src, _n), _G)
try:
    for _intento in range(2):
        hoy_srv = dt.date.today()
        _copia = _G["texto_vigencia"](hoy_srv + dt.timedelta(days=20), "es")
        _esperada = vigencia_vieja(hoy_srv + dt.timedelta(days=20), "es", hoy_srv)
        if dt.date.today() == hoy_srv:
            break
    prueba("rosso-eventos: texto_vigencia copiada por ast (solo dt y tf) corre y da lo mismo",
           _copia == _esperada, _copia)
except Exception as e:
    prueba("rosso-eventos: texto_vigencia copiada por ast (solo dt y tf) corre y da lo mismo", False, repr(e))

# rosso-eventos/caso_16nov_gabriela.py copia armar_cotizacion_locacion así, con estos globals, y la
# llama con los 8 argumentos viejos (sin hoy ni vence)
import threading  # noqa: E402
import json as _json  # noqa: E402
import re as _re  # noqa: E402
import time as _time  # noqa: E402
_GG = {"dt": dt, "json": _json, "re": _re, "time": _time, "tf": appmod.tf,
       "_lock": threading.Lock(), "WHATSAPP": "5664357899"}
_NOMBRES = {"dinero", "rango_horario", "texto_vigencia", "horas_locacion",
            "hora_llamado", "ventana_locacion", "armar_cotizacion_locacion"}
for _n in ast.parse(_src).body:
    if isinstance(_n, ast.Assign) and any(
            getattr(_t, "id", "").startswith(("LOC_", "TIPOS_", "NECESIDADES")) for _t in _n.targets):
        exec(ast.get_source_segment(_src, _n), _GG)
    if isinstance(_n, ast.FunctionDef) and _n.name in _NOMBRES:
        exec(ast.get_source_segment(_src, _n), _GG)
_SOL = {"nombre": "Gabriela Romero", "proyecto": "Save the date", "tipo": "foto", "hora": "4:00 pm",
        "horas": 2, "crew": 4, "necesidades": ["barra", "vestidor"], "mensaje": "", "idioma": "es"}
try:
    for _intento in range(2):
        hoy_srv = dt.date.today()
        _f = hoy_srv + dt.timedelta(days=12)
        _cfg = _GG["armar_cotizacion_locacion"](dict(_SOL, fecha=_f), _f, 2, 4, ["barra", "vestidor"], 6600, False, True)
        _ven = appmod.tf.fecha_larga(appmod.vence_locacion(_f, hoy_srv), "es")
        if dt.date.today() == hoy_srv:
            break
    _lin = next((x for b in _cfg["bloques"] if b.get("titulo") == "Condiciones" for x in b["items"]
                 if x.startswith("Precios en pesos")), "")
    prueba("rosso-eventos: armar_cotizacion_locacion copiada por ast (caso_16nov_gabriela) corre sin hoy ni vence",
           ("vigente hasta el " + _ven[0].lower() + _ven[1:] + ".") in _lin
           and _lin.endswith("Ninguna fecha se aparta a menos de 7 días del llamado."), _lin)
except Exception as e:
    prueba("rosso-eventos: armar_cotizacion_locacion copiada por ast (caso_16nov_gabriela) corre sin hoy ni vence",
           False, repr(e))

print("\n[correo: la misma vigencia que el PDF]")
t = correo_mod.texto_locacion({"nombre": "Ana López", "proyecto": "Daniels Films",
                               "fecha_larga": "Domingo 3 de enero de 2027",
                               "vence_larga": "Domingo 27 de diciembre de 2026", "anticipacion": 7}, "P1")
prueba("con la vigencia: «vale hasta el domingo 27 de diciembre de 2026, y ninguna fecha se aparta…»",
       "La cotización vale hasta el domingo 27 de diciembre de 2026, y ninguna fecha se aparta a menos de "
       "7 días del llamado." in t, t)
prueba("la frase de la aprobación queda tal cual",
       "La fecha se aparta con el 50% que indica el documento, una vez que aprobemos el proyecto; el saldo y "
       "el depósito se cubren a más tardar 48 horas antes del llamado." in t, t)
t = correo_mod.texto_locacion({"nombre": "", "fecha_larga": "x"}, "P1")
prueba("sin la vigencia (llamada vieja): no truena y dice los 7 días",
       "Ninguna fecha se aparta a menos de 7 días del llamado." in t and "vale hasta" not in t, t)
BORR = []
_conf, _crear = appmod.correo_mod.configurado, appmod.correo_mod.crear_borrador
appmod.correo_mod.configurado = lambda: True
appmod.correo_mod.crear_borrador = lambda para, asunto, cuerpo, *a, **k: (BORR.append(cuerpo), True)[1]
try:
    r, v = vigencia_pdf(fecha="2027-01-04", email="ana@example.com")
    prueba("borrador de Gmail: sale con la vigencia del PDF (lunes 28 de diciembre de 2026)",
           len(BORR) == 1 and "vale hasta el lunes 28 de diciembre de 2026" in BORR[0]
           and "vigente hasta el lunes 28 de diciembre de 2026." in v, (BORR, v))
    prueba("borrador de Gmail: Pablo ve que quedó listo", "Borrador listo" in (TG[0] if TG else ""),
           TG[-1:] if TG else TG)
finally:
    appmod.correo_mod.configurado, appmod.correo_mod.crear_borrador = _conf, _crear

print("\n[honeypot]")
TG.clear()
GUARDADO.clear()
r = C.post("/produccion", json={"empresa_web": "https://spam.example", "fecha": "2026-12-21"})
prueba("honeypot: ok sin revisar nada más", r.status_code == 200 and r.get_json() == {"ok": True}, (r.status_code, r.get_json()))
prueba("honeypot: ni aviso ni guardado", not TG and not GUARDADO, (TG, GUARDADO))

print("\n[página publicada (docs/)]")
for ruta, textos, viejos in (
        ("docs/producciones/index.html",
         ['¿Qué van a grabar? <span>(De qué trata, para qué marca o cliente y dónde se va a publicar)</span>',
          'name="mensaje" rows="3" maxlength="1000" required', 'name="proyecto" required',
          "50% para bloquear la fecha; el saldo y un depósito en garantía de $10,000, reembolsable, a más tardar "
          "48 horas antes del llamado. Cancelación: con 7 días o más de aviso, el apartado se usa para otra fecha "
          "dentro de los 3 meses siguientes; con menos, no se devuelve. Pedimos al menos 7 días de anticipación. "
          "Respondemos en menos de 24 horas."],
         ["el resto el día del llamado", "Productora o proyecto <span>(opcional)", "Cuéntanos del proyecto"]),
        ("docs/en/producciones/index.html",
         ["What will you shoot? <span>(What it's about, for which brand or client, and where it will be published)</span>",
          "50% to hold the date; the balance and a $10,000 refundable security deposit no later than 48 hours before "
          "the call. Cancellation: if you cancel 7 or more days before the call, the 50% goes toward another date "
          "within the following 3 months; otherwise it is not refunded. We ask for at least 7 days' notice. We answer "
          "within 24 hours."],
         ["the rest on the day of the call", "Tell us about the project"])):
    with open(os.path.join(RAIZ, ruta), encoding="utf-8") as fh:
        h = fh.read()
    prueba(ruta + ": textos nuevos", all(x in h for x in textos), [x for x in textos if x not in h])
    prueba(ruta + ": sin los viejos", not any(x in h for x in viejos), [x for x in viejos if x in h])
with open(os.path.join(RAIZ, "docs", "assets", "site.js"), encoding="utf-8") as fh:
    js = fh.read()
prueba("site.js: mínimo de 7 días, proyecto y mensaje obligatorios, error_en en inglés",
       "DIAS_MIN = 7" in js and "!d.proyecto || !d.mensaje" in js and "res.j.error_en" in js)
prueba("site.js: el mínimo no truena si la fecha de la CDMX no llega como AAAA-MM-DD, y el listener se registra igual",
       r"/^(\d{4})-(\d{2})-(\d{2})$/.exec(" in js and "try { if (fecha) fecha.min = minimo(); } catch (e)" in js
       and "window.ROSSO_hoyCDMX().split" not in js)

print(f"\n{len(OK)} bien, {len(FALLAS)} mal")
if FALLAS:
    print("FALLARON:", FALLAS)
    sys.exit(1)
