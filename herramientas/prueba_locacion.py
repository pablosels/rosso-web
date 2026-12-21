# -*- coding: utf-8 -*-
"""Pruebas de POST /produccion (locación) sin red: Telegram, bucket, PDF y correo simulados.

Reglas de Pablo del 20-dic-2026: nada con menos de 7 días contados en la CDMX (no en el UTC
del servidor), productora y «¿Qué van a grabar?» obligatorios, línea 🟡 hasta arriba del aviso
cuando no sabemos qué van a grabar, y las condiciones nuevas del PDF.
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
CLARO = ("Videoclip del sencillo «Neón» de la banda Los Daniels para su disco nuevo; se estrena "
         "en YouTube y en el Instagram de la banda en enero.")


def pedir(**kw):
    d = {"nombre": "Ana López", "whatsapp": "55 1234 5678", "proyecto": "Daniels Films", "tipo": "video",
         "fecha": "2026-12-27", "hora": "9:00 am", "horas": 4, "crew": 8, "mensaje": CLARO, "canal": "prueba"}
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
          "48 horas antes del llamado. Pedimos al menos 7 días de anticipación. Respondemos en menos de 24 horas."],
         ["el resto el día del llamado", "Productora o proyecto <span>(opcional)", "Cuéntanos del proyecto"]),
        ("docs/en/producciones/index.html",
         ["What will you shoot? <span>(What it's about, for which brand or client, and where it will be published)</span>",
          "50% to hold the date; the balance and a $10,000 refundable security deposit no later than 48 hours before "
          "the call. We ask for at least 7 days' notice. We answer within 24 hours."],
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
