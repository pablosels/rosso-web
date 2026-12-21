# -*- coding: utf-8 -*-
"""Generador estático de rossospeakeasy.com.

Lee content/ (site.json, noches.json), la carta (carta_snapshot.json, que sale de
api/carta.py) y assets/, y escribe el sitio completo en docs/ (GitHub Pages).

Uso:  python build.py
      BASE=/rosso-web python build.py   (para probar en pablosels.github.io/rosso-web)
"""
import datetime as dt
import html
import json
import os
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = Path(__file__).parent
CONT = RAIZ / "content"
DOCS = RAIZ / "docs"
ASSETS = RAIZ / "assets"

SITE = json.loads((CONT / "site.json").read_text(encoding="utf-8"))
if os.environ.get("BASE") is not None:
    SITE["base"] = os.environ["BASE"].rstrip("/")
NOCHES = json.loads((CONT / "noches.json").read_text(encoding="utf-8"))
QUIZ = json.loads((CONT / "quiz.json").read_text(encoding="utf-8"))
SEO = json.loads((CONT / "seo.json").read_text(encoding="utf-8"))
INV = json.loads((CONT / "invitacion.json").read_text(encoding="utf-8"))
CARTA = json.loads((RAIZ / "carta_snapshot.json").read_text(encoding="utf-8"))
BOLETOS = json.loads((RAIZ / "api" / "boletos.json").read_text(encoding="utf-8"))["shows"]   # el mismo catálogo que usa el API


def validar_boletos(shows):
    """Las reglas básicas del API (api/boletos.py): si el API rechaza el catálogo, el sitio tampoco se publica."""
    import re
    hora = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
    for s in shows:
        if not re.fullmatch(r"[a-z0-9-]{2,40}", s["slug"]) or s.get("visible", "no") not in ("no", "oculto", "si"):
            raise ValueError(f"boletos.json: slug o visible inválido en {s.get('slug')!r}")
        dt.date.fromisoformat(s["fecha"])
        if s.get("venta_abre") and dt.datetime.fromisoformat(s["venta_abre"]).tzinfo is not None:
            raise ValueError(f"boletos.json: venta_abre de {s['slug']} va sin zona horaria (hora CDMX)")
        for x in s["sesiones"]:
            if not hora.fullmatch(x["hora"]) or not hora.fullmatch(x.get("puertas", x["hora"])) or not 1 <= int(x["cupo"]) <= 50:
                raise ValueError(f"boletos.json: hora, puertas o cupo inválido en {s['slug']}/{x.get('id')}")


validar_boletos(BOLETOS)
A = SITE["base"]          # raíz de assets (no cambia con el idioma)
B = SITE["base"]          # prefijo de las ligas internas: "" en español, "/en" en inglés
L = "es"
URL = "https://" + SITE["dominio"]
MESES_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
DIAS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
TITULOS_CARTA_EN = {"Cócteles de la casa": "House cocktails", "Clásicos": "Classics", "Sin alcohol": "Non-alcoholic", "Domingos": "Sundays",
                    "Destilados": "Spirits", "Cerveza": "Beer", "Para picar": "Snacks", "Ginebra": "Gin", "Ron": "Rum",
                    "Licores y vermut": "Liqueurs & vermouth", "Otros": "Others", "Whisky": "Whisky"}


def t(es, en):
    return en if L == "en" else es


def titulo_carta(x):
    return TITULOS_CARTA_EN.get(x, x) if L == "en" else x

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

e = html.escape


def version_de(nombre):
    """Hash corto del archivo para romper caché (style.css?v=abc123)."""
    import hashlib
    p = ASSETS / nombre
    return hashlib.md5(p.read_bytes()).hexdigest()[:8] if p.exists() else "0"


V_CSS = version_de("style.css")
V_JS = version_de("site.js")


def fecha_larga(iso):
    d = dt.date.fromisoformat(iso)
    if L == "en":
        return f"{DIAS_EN[d.weekday()]}, {MESES_EN[d.month - 1]} {d.day}"
    return f"{DIAS[d.weekday()].capitalize()} {d.day} de {MESES[d.month - 1]}"


def wa(texto):
    from urllib.parse import quote
    return f"https://wa.me/{SITE['whatsapp']}?text={quote(texto)}"


# ---------------------------------------------------------------- plantilla
NAV = [("Carta", "Menu", "/carta/"), ("Noches", "Nights", "/noches/"), ("Eventos", "Events", "/eventos/"), ("Locación", "Location hire", "/producciones/"), ("Reservar", "Book", "/reservar/")]
if SITE.get("regalo_activo"):
    NAV.append(("Regalo", "Gift card", "/regalo/"))


def pagina(titulo, cuerpo, ruta, descripcion=None, clase="", extra_head="", script="", og_img=None, con_pixel=True, contactos=None):
    """con_pixel=False en páginas con códigos o PIN: el píxel de Meta manda la URL completa (con ?s=, ?c=) a Meta.
    contactos=[{"nombre", "telefono"}]: el pie sale sin horario y con esas personas en vez del WhatsApp de ROSSO (invitación)."""
    if contactos:
        def _tel(c):
            num = "".join(ch for ch in c["telefono"] if ch.isdigit())
            return f'{e(c["nombre"])} · <a href="https://wa.me/{num}" rel="noopener">{e(c["telefono"])}</a>'
        pie_medio = (f'<div class="pie-col">\n    <div class="etiqueta">{t("Contacto", "Contact")}</div>\n'
                     f'    <p>{"<br>".join(_tel(c) for c in contactos)}<br><a href="https://www.instagram.com/{SITE["instagram"]}/">@{SITE["instagram"]}</a></p>\n  </div>')
    else:
        horas = "<br>".join(f"{e(a_)} · {e(b_)}" for a_, b_ in (SITE["horario"] if L == "es" else SITE.get("horario_en", SITE["horario"])))
        pie_medio = (f'<div class="pie-col">\n    <div class="etiqueta">{t("Cuándo", "When")}</div>\n    <p>{horas}</p>\n  </div>\n'
                     f'  <div class="pie-col">\n    <div class="etiqueta">{t("Contacto", "Contact")}</div>\n'
                     f'    <p><a href="{wa("Hola, ROSSO.")}">WhatsApp {e(SITE["whatsapp_bonito"])}</a><br><a href="https://www.instagram.com/{SITE["instagram"]}/">@{SITE["instagram"]}</a></p>\n  </div>')
    descripcion = descripcion or t(SITE["descripcion"], SITE.get("descripcion_en", SITE["descripcion"]))
    canon = URL + B + ruta
    nav = "".join(
        f'<a href="{B}{href}"{" class=activo" if ruta == href else ""}>{e(t(es_, en_))}</a>' for es_, en_, href in NAV)
    otro = f'<a class="idioma" href="{A}{"" if L == "en" else "/en"}{ruta}" hreflang="{"es" if L == "en" else "en"}" lang="{"es" if L == "en" else "en"}">{"ES" if L == "en" else "EN"}</a>'
    alternos = (f'<link rel="alternate" hreflang="es" href="{URL}{ruta}">\n<link rel="alternate" hreflang="en" href="{URL}/en{ruta}">\n'
                f'<link rel="alternate" hreflang="x-default" href="{URL}{ruta}">')
    jsonld = json.dumps({
        "@context": "https://schema.org", "@type": "BarOrPub", "name": SITE["nombre_largo"],
        "url": URL, "telephone": "+" + SITE["whatsapp"], "servesCuisine": "Cocktails",
        "address": {"@type": "PostalAddress", "streetAddress": "Puebla 329", "addressLocality": "Ciudad de México",
                    "addressRegion": "CDMX", "postalCode": "06700", "addressCountry": "MX"},
        "acceptsReservations": SITE["opentable_url"], "menu": URL + "/carta/",
        "sameAs": [f"https://www.instagram.com/{SITE['instagram']}/", SITE["opentable_url"]],
        "openingHoursSpecification": [
            {"@type": "OpeningHoursSpecification", "dayOfWeek": "Tuesday", "opens": "18:00", "closes": "23:00"},
            {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Wednesday", "Thursday", "Friday", "Saturday"],
             "opens": "18:00", "closes": "02:00"},
            {"@type": "OpeningHoursSpecification", "dayOfWeek": "Sunday", "opens": "16:00", "closes": "23:00"}],
    }, ensure_ascii=False)
    pixel = ""
    if SITE.get("meta_pixel") and con_pixel:
        pid = "".join(ch for ch in str(SITE["meta_pixel"]) if ch.isdigit())
        pixel = ("<script>!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};"
                 "if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;"
                 "s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');"
                 f"fbq('init','{pid}');fbq('track','PageView');</script>"
                 f'<noscript><img height="1" width="1" style="display:none" alt="" src="https://www.facebook.com/tr?id={pid}&ev=PageView&noscript=1"></noscript>')
    return f"""<!doctype html>
<html lang="{L}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<link rel="canonical" href="{canon}">
{alternos}
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descripcion)}">
<meta property="og:image" content="{og_img or URL + "/assets/og.png"}">
<meta property="og:type" content="website">
<meta property="og:locale" content="{"en_US" if L == "en" else "es_MX"}">
<meta name="theme-color" content="#28000F">
<link rel="icon" href="{A}/assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{A}/assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{A}/assets/apple-touch-icon.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;700;900&family=Geist+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="{A}/assets/style.css?v={V_CSS}">
<script type="application/ld+json">{jsonld}</script>
{extra_head}
{pixel}
</head>
<body class="{clase}" data-api="{e(SITE['api'])}" data-base="{B}" data-max-widget="{SITE['max_widget']}"{attrs_cierre()}>
<a class="salto" href="#contenido">{t("Ir al contenido", "Skip to content")}</a>
{(cinta_cierre() + cinta_show(ruta)) if con_pixel else ""}
<header class="cabecera">
  <a class="marca" href="{B}/" aria-label="ROSSO, {t('inicio', 'home')}"><img src="{A}/assets/rosso-wordmark-letras.svg" alt="ROSSO" width="1280" height="252"></a>
  <button class="menu-btn" aria-expanded="false" aria-controls="nav">{t("Menú", "Menu")}</button>
  <nav id="nav" class="nav">{nav}{otro}</nav>
</header>
<main id="contenido">
{cuerpo}
</main>
<footer class="pie">
  <div class="pie-col">
    <div class="etiqueta">{t("Dónde", "Where")}</div>
    <p><a href="{SITE['maps']}">{e(SITE['direccion'])}<br>{e(SITE['ciudad'])}</a></p>
  </div>
  {pie_medio}
  <div class="pie-col pie-legal">
    <p>{t(f"Reservaciones hasta {SITE['max_widget']} personas por", f"Reservations for up to {SITE['max_widget']} on")} <a href="{B}/reservar/">OpenTable</a>. {t("Grupos y eventos por WhatsApp.", "Groups and events via WhatsApp.")}</p>
    <p class="mini">© {dt.date.today().year} Rosso Speakeasy · Puebla 329, Roma Norte, CDMX · <a href="{B}/speakeasy-roma-norte/">Speakeasy Roma Norte</a> · <a href="{B}/bar-con-dj-cdmx/">{t("Bar con DJ", "Bar with DJ")}</a> · <a href="{B}/bar-de-vinilos-cdmx/">{t("Vinilos", "Vinyl")}</a> · <a href="{B}/producciones/">{t("Locación", "Location hire")}</a> · <a href="{B}/club/">Club ROSSO</a> · <a href="{B}/privacidad/">{t("Privacidad", "Privacy")}</a></p>
  </div>
</footer>
<script src="{A}/assets/site.js?v={V_JS}" defer></script>
{script}
</body>
</html>"""


# ---------------------------------------------------------------- carta
def render_items(items):
    out = []
    for it in items:
        d_ = it.get("descripcion_en") if L == "en" and it.get("descripcion_en") else it.get("descripcion")
        desc = f'<span class="desc">{e(d_)}</span>' if d_ else ""
        out.append(f'<li><span class="nombre">{e(it["nombre"])}{desc}</span><span class="puntos" aria-hidden="true"></span>'
                   f'<span class="precio">{it["precio"]:,}</span></li>')
    return "\n".join(out)


def render_carta(carta):
    bloques = []
    for s in carta["secciones"]:
        inner = ""
        if s["items"]:
            inner += f'<ul class="items">{render_items(s["items"])}</ul>'
        for sub in s.get("subsecciones", []):
            inner += f'<h3 class="sub">{e(titulo_carta(sub["titulo"]))}</h3><ul class="items">{render_items(sub["items"])}</ul>'
        bloques.append(f'<section class="bloque" id="{e(slug(s["titulo"]))}"><h2>{e(titulo_carta(s["titulo"]))}</h2>{inner}</section>')
    return "\n".join(bloques)


def slug(t):
    import re
    import unicodedata
    s = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def fecha_carta(carta):
    try:
        d = dt.datetime.fromisoformat(carta["generada"])
        return f"{MESES_EN[d.month - 1]} {d.day}, {d.year}" if L == "en" else f"{d.day} de {MESES[d.month - 1]} de {d.year}"
    except Exception:
        return ""

def img(nombre, alt, sizes="(max-width: 760px) 100vw, 60vw", lazy=True):
    return (f'<img src="{A}/assets/fotos/{nombre}.jpg" '
            f'srcset="{A}/assets/fotos/{nombre}-m.jpg 900w, {A}/assets/fotos/{nombre}.jpg 1800w" '
            f'sizes="{sizes}" alt="{e(alt)}"{" loading=lazy decoding=async" if lazy else ""}>')


def pie(texto):
    return f'<figcaption class="pie-foto">{e(texto)}</figcaption>' if texto else ""


def cine(nombre, alt, caption="", pos="50% 50%"):
    """Foto a sangre completa, formato cine, con pie en mono."""
    return (f'<figure class="cine"><div class="cine-img" style="--pos:{pos}">{img(nombre, alt, "100vw")}</div>{pie(caption)}</figure>')


def mosaico(a, b_, c):
    """Composicion asimetrica: A grande vertical, B desplazada a la derecha, C chica abajo."""
    return ('<section class="mosaico" aria-label="ROSSO por dentro">'
            f'<figure class="m-a">{img(a[0], a[1], "(max-width: 760px) 100vw, 50vw")}{pie(a[2])}</figure>'
            f'<figure class="m-b">{img(b_[0], b_[1], "(max-width: 760px) 60vw, 30vw")}{pie(b_[2])}</figure>'
            f'<figure class="m-c">{img(c[0], c[1], "(max-width: 760px) 70vw, 28vw")}{pie(c[2])}</figure>'
            '</section>')


def dupla(grande, chica, pos="50% 50%"):
    """Una foto ancha con otra chica encimada en la esquina."""
    return ('<section class="dupla">'
            f'<figure class="d-grande" style="--pos:{pos}">{img(grande[0], grande[1], "(max-width: 760px) 100vw, 80vw")}{pie(grande[2])}</figure>'
            f'<figure class="d-chica">{img(chica[0], chica[1], "(max-width: 760px) 40vw, 22vw")}{pie(chica[2])}</figure>'
            '</section>')


def foto(nombre, alt, clase="", lazy=True):
    """<figure> con srcset (900/1800 px) desde assets/fotos/."""
    return (f'<figure class="foto {clase}"><img src="{A}/assets/fotos/{nombre}.jpg" '
            f'srcset="{A}/assets/fotos/{nombre}-m.jpg 900w, {A}/assets/fotos/{nombre}.jpg 1800w" '
            f'sizes="(max-width: 760px) 100vw, 60vw" alt="{e(alt)}"{" loading=lazy decoding=async" if lazy else ""}></figure>')


# ---------------------------------------------------------------- páginas
def pag_inicio():
    top = [it for s in CARTA["secciones"] if s["titulo"] == "Cócteles de la casa" for it in s["items"]][:6]
    series = "".join(
        f'<li><span class="dia">{e(t(n["dia"], n.get("dia_en", n["dia"])))}</span><span class="que"><strong>{e(t(n["titulo"], n.get("titulo_en", n["titulo"])))}</strong> · {e(t(n["hora"], n.get("hora_en", n["hora"])))}</span></li>'
        for n in NOCHES["series"])
    cuerpo = f"""
<section class="hero">
  <div class="hero-marca"><img src="{A}/assets/rosso-wordmark.svg" alt="ROSSO" width="586" height="121" fetchpriority="high"></div>
  <div class="hero-ficha">
    <div class="ficha-l">PUEBLA, 329<br>ROMA NTE.<br>( CDMX )</div>
    <div class="ficha-r">SPEAKEASY<br>{t("MAR – DOM", "TUE – SUN")}<br>{t("DESDE 6 PM", "FROM 6 PM")}</div>
  </div>
  {cartel_show()}
  <p class="hero-texto">{t("Un bar que explora el placer a través de los sentidos. Una experiencia íntima e inmersiva que se esconde detrás de la cocina de Pavorosso.", "A bar that explores pleasure through the senses. An intimate, immersive experience hidden behind the kitchen of Pavorosso.")}</p>
  <p class="hero-texto hero-texto-2">{t("Inspirado en el rojo como símbolo del deseo, ROSSO envuelve a sus invitados con atmósfera, música y ritmo.", "Inspired by red as the color of desire, ROSSO wraps its guests in atmosphere, music and rhythm.")}</p>
  <div class="hoy" data-hoy{show_de_hoy_attrs()} hidden></div>
  <div class="hero-cta">
    <a class="btn" href="{B}/reservar/">{t("Reservar mesa", "Book a table")}</a>
    <a class="btn btn-linea" href="{B}/carta/">{t("Ver la carta", "See the menu")}</a>
  </div>
</section>

{cine("espacio_vistaconsola", t("La consola de DJ de ROSSO bajo el techo de luces circulares", "ROSSO's DJ booth under the ceiling of circular lights"), t("La consola · Puebla 329, detrás de la cocina", "The booth · Puebla 329, behind the kitchen"), "50% 72%")}

<section class="franja">
  <div class="franja-col">
    <div class="etiqueta">{t("Esta semana", "This week")}</div>
    <ul class="series agenda-vacia">{series}</ul>
    <div data-agenda="6" hidden></div>
    <div data-vinilo-mini hidden></div>
    <a class="enlace" href="{B}/noches/">{t("Todas las noches", "All the nights")}</a>
  </div>
  <div class="franja-col">
    <div class="etiqueta">{t("De la casa", "From the house")}</div>
    <ul class="items items-claros">{render_items(top)}</ul>
    <a class="enlace" href="{B}/carta/">{t("Carta completa", "Full menu")}</a>
    <a class="enlace" href="{B}/quiz/">{t("¿Qué cóctel eres?", "Which cocktail are you?")}</a>
  </div>
</section>

{mosaico(("espacio_corner", t("Banca curva roja con mesas de cóctel", "Curved red bench with cocktail tables"), t("La banca", "The bench")),
          ("coctel_queridodiario", t("Querido Diario, cóctel de la casa, servido en la barra", "Querido Diario, a house cocktail, served at the bar"), "Querido Diario"),
          ("voyeur", t("Invitados brindando en la banca", "Guests toasting on the bench"), t("Sábado, 1 am", "Saturday, 1 am")))}

<section class="bloque-eventos">
  <div class="etiqueta">{t("Eventos privados", "Private events")}</div>
  <h2>{t("La casa entera, para ustedes.", "The whole house, for you.")}</h2>
  <p>{t(f"Cenas de cumpleaños, lanzamientos, afters. Hasta {SITE['aforo_total']} personas entre sentadas y de pie, barra completa y equipo dedicado. Cotizamos según la fecha.", f"Birthday dinners, launches, afterparties. Up to {SITE['aforo_total']} guests seated and standing, full bar and a dedicated team. Quotes depend on the date.")}</p>
  <a class="btn btn-linea" href="{B}/eventos/">{t("Cotizar un evento", "Get a quote")}</a>
  <a class="btn btn-linea" href="{B}/producciones/">{t("Locación para foto y video", "Location for photo and video")}</a>
</section>
"""
    return pagina(t("ROSSO · Speakeasy en Roma Norte", "ROSSO · Speakeasy in Roma Norte"), cuerpo, "/", clase="inicio")


def pag_carta():
    cuerpo = f"""
<section class="encabezado claro">
  <div class="etiqueta">{t("La carta", "The menu")}</div>
  <h1>{t("Cócteles de la casa, clásicos y algo para picar.", "House cocktails, classics and something to snack on.")}</h1>
  <p class="nota" id="carta-nota">{t("Precios en pesos, IVA incluido. Actualizada desde nuestro punto de venta el", "Prices in Mexican pesos, tax included. Updated from our point of sale on")} {e(fecha_carta(CARTA))}.</p>
</section>
<section class="carta-quiz">
  <div class="carta-quiz-caja">
    <div class="etiqueta">{t("Tres preguntas", "Three questions")}</div>
    <h2>{t("¿No sabes qué pedir?", "Not sure what to order?")}</h2>
    <p>{t("Dinos con qué se hace, qué fruta lleva y cómo se siente en la boca, y te decimos cuál cóctel de la casa eres.", "Tell us what it is made with, what fruit is in it and how it feels, and we tell you which house cocktail you are.")}</p>
    <a class="btn" href="{B}/quiz/">{t("Descubre qué cóctel eres", "Find out which cocktail you are")}</a>
  </div>
</section>
{dupla(("barra_picarilla", t("Picarilla, cóctel de la casa, sobre la barra bajo el techo de luces", "Picarilla, a house cocktail, on the bar under the ceiling of lights"), t("Picarilla · cóctel de la casa", "Picarilla · house cocktail")),
        ("coctel_loriginedumonde", t("L'Origine du Monde, martini de la casa", "L'Origine du Monde, the house martini"), "L'Origine du Monde"), "50% 62%")}
<div class="carta claro" id="carta">
{render_carta(CARTA)}
</div>
{cine("coctel_kamazotz", t("Camasotz, cóctel de la casa en copa coupe sobre la barra", "Camasotz, a house cocktail in a coupe on the bar"), t("Camasotz · cóctel de la casa", "Camasotz · house cocktail"), "50% 55%")}
"""
    return pagina(t("Carta · ROSSO", "Menu · ROSSO"), cuerpo, "/carta/",
                  t("La carta de ROSSO: cócteles de la casa, clásicos, destilados, sin alcohol y botanas. Precios actualizados desde el punto de venta.", "ROSSO's menu: house cocktails, classics, spirits, non-alcoholic drinks and snacks. Prices updated from the point of sale."),
                  clase="pag-carta")


def pag_noches():
    series = "".join(f"""
<article class="noche">
  <div class="noche-dia">{e(t(n['dia'], n.get('dia_en', n['dia'])))}</div>
  <h2>{e(t(n['titulo'], n.get('titulo_en', n['titulo'])))}</h2>
  <div class="noche-hora">{e(t(n['hora'], n.get('hora_en', n['hora'])))}</div>
  <p>{e(t(n['texto'], n.get('texto_en', n['texto'])))}</p>
</article>""" for n in NOCHES["series"])
    hoy = dt.date.today().isoformat()
    fechas = [f for f in NOCHES.get("fechas", []) if f["fecha"] >= hoy]
    lista = ""
    if fechas:
        lista = f'<div class="etiqueta">{t("Próximas fechas", "Upcoming dates")}</div><ul class="fechas">' + "".join(
            f'<li><span class="f">{e(fecha_larga(f["fecha"]))}</span><span class="t"><strong>{e(f["titulo"])}</strong>'
            + (f' · {e(f["texto"])}' if f.get("texto") else "")
            + (f' <a class="enlace" href="{e(f["link"])}">{e(f.get("link_texto", "Preventa"))}</a>' if f.get("link") else "")
            + '</span></li>' for f in sorted(fechas, key=lambda x: x["fecha"])) + "</ul>"
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">{t("Noches", "Nights")}</div>
  <h1>{t("Lo que pasa cada semana en ROSSO.", "What happens every week at ROSSO.")}</h1>
</section>
{cine("espacio_vistaconsola", t("La consola de DJ de ROSSO bajo el techo de luces", "ROSSO's DJ booth under the ceiling of lights"), t("Miércoles a sábado · sesiones de DJ · 9 pm – 1 am", "Wednesday to Saturday · DJ sessions · 9 pm – 1 am"), "50% 72%")}
<section class="noches">{series}</section>
{f'<section class="playlist-sec"><div class="etiqueta">Sonido ROSSO</div><p class="nota">{t("Lo que suena en la casa, en una playlist que crece cada semana.", "What plays at the house, in a playlist that grows every week.")}</p><a class="btn btn-linea" href="{e(SITE["spotify_playlist"])}" rel="noopener">{t("Seguir en Spotify", "Follow on Spotify")}</a></section>' if SITE.get("spotify_playlist") else ""}
<section class="vinilo-sec" id="vinilo">
  <div class="etiqueta">{t("Vinilo del domingo", "Sunday vinyl")}</div>
  <p class="nota vinilo-vacio">{t("Cada domingo suena un disco completo, de principio a fin. El de esta semana se anuncia aquí y en", "Every Sunday one record plays start to finish. This week's is announced here and on")} <a href="https://www.instagram.com/{SITE['instagram']}/">@{SITE['instagram']}</a>.</p>
  <div data-vinilo hidden></div>
</section>
<section class="fechas-sec">
  {bloque_shows()}
  <div class="etiqueta">{t("Quién toca", "Who's playing")}</div>
  <p class="agenda-vacia nota">{t("La programación de la semana se publica cada lunes. Síguenos en", "The week's lineup is posted every Monday. Follow us at")} <a href="https://www.instagram.com/{SITE['instagram']}/">@{SITE['instagram']}</a>.</p>
  <div data-agenda="21" hidden></div>
  {lista}
  <div class="etiqueta" style="margin-top:2.5rem">{t("Selectores", "Selectors")}</div>
  <div data-djs hidden></div>
  <p class="nota">{t(f"Para las noches con música la mesa se reserva igual: hasta {SITE['max_widget']} personas", f"On music nights tables are booked the same way: up to {SITE['max_widget']} guests")} <a href="{B}/reservar/">{t("por OpenTable", "on OpenTable")}</a>, {t("grupos por", "groups via")} <a href="{wa(t('Hola, ROSSO. Quiero reservar para un grupo.', 'Hi ROSSO, I would like to book for a group.'))}">WhatsApp</a>.</p>
</section>
"""
    return pagina(t("Noches · ROSSO", "Nights · ROSSO"), cuerpo, "/noches/", t("Sesiones de DJ de miércoles a sábado y vinilos los domingos en ROSSO, Roma Norte.", "DJ sessions Wednesday to Saturday and vinyl Sundays at ROSSO, Roma Norte."))


def pag_reservar():
    rid = SITE["opentable_rid"]
    hoy = dt.date.today().isoformat()
    slots = []
    for h, m in [(h, m) for h in range(18, 24) for m in (0, 30)] + [(0, 0), (0, 30), (1, 0)]:
        val = f"{h:02d}:{m:02d}"
        h12 = h % 12 or 12
        etiqueta = f"{h12}:{m:02d} {'pm' if h >= 12 else 'am'}"
        slots.append(f'<option value="{val}"{" selected" if val == "20:00" else ""}>{etiqueta}</option>')
    horas = "".join(slots)
    personas = "".join(f'<option value="{n}"{" selected" if n == 2 else ""}>{n} {t("persona" if n == 1 else "personas", "guest" if n == 1 else "guests")}</option>'
                       for n in range(1, SITE["max_widget"] + 1))
    widget = (f"//www.opentable.com.mx/widget/reservation/loader?rid={rid}&type=standard&theme=standard&iframe=true"
              f"&domain=commx&lang=es-MX&newtab=false&ot_source=Restaurant%20website")
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">{t("Reservar", "Book")}</div>
  <h1>{t(f"Mesas hasta {SITE['max_widget']} personas, aquí mismo.", f"Tables for up to {SITE['max_widget']}, right here.")}</h1>
  <p class="nota">{t("Elige fecha, hora y personas. La confirmación llega al instante por OpenTable, sin costo.", "Pick a date, time and party size. Confirmation is instant through OpenTable, free of charge.")}</p>
</section>
{cine("espacio_01", t("Interior de ROSSO: bancas rojas alrededor de la barra y techo de círculos", "Inside ROSSO: red benches around the bar and a ceiling of circles"), t(f"32 lugares · mesas hasta {SITE['max_widget']} personas", f"32 seats · tables for up to {SITE['max_widget']}"), "50% 60%")}
<section class="reserva">
  <div class="widget-caja">
    <div class="reserva-regreso" id="r-regreso" hidden>
      <strong>{t("¿OpenTable no cargó?", "OpenTable didn't load?")}</strong> {t("Pasa a veces en el navegador de Instagram. Abre por esta otra ruta, con tu misma selección:", "It happens sometimes inside Instagram's browser. Use this other route, with your same selection:")}
      <a class="btn" href="{SITE['opentable_url']}" rel="noopener">{t("Reservar por aquí", "Book here")}</a>
    </div>
    <form class="reserva-forma" id="forma-reserva" action="{SITE['opentable_restref_url']}" method="get" data-restref="{SITE['opentable_restref_url']}?rid={rid}&amp;restref={rid}" data-ficha="{SITE['opentable_url']}">
      <input type="hidden" name="rid" value="{rid}"><input type="hidden" name="restref" value="{rid}"><input type="hidden" name="lang" value="{t('es-MX', 'en-US')}"><input type="hidden" name="ot_source" value="Restaurant website">
      <div class="campo"><label for="r-fecha">{t("Fecha", "Date")}</label><input id="r-fecha" name="fecha" type="date" required min="{hoy}" value="{hoy}"></div>
      <div class="fila">
        <div class="campo"><label for="r-hora">{t("Hora", "Time")}</label><select id="r-hora" name="hora">{horas}</select></div>
        <div class="campo"><label for="r-personas">{t("Personas", "Guests")}</label><select id="r-personas" name="personas">{personas}</select></div>
      </div>
      <button class="btn" type="submit">{t("Buscar mesa en OpenTable", "Find a table on OpenTable")}</button>
      <p class="reserva-directo">{t("¿No se abrió?", "Didn't open?")} <a id="r-directo" href="{SITE['opentable_restref_url']}?rid={rid}&amp;restref={rid}&amp;lang={t('es-MX', 'en-US')}&amp;ot_source=Restaurant%20website&amp;ot_campaign=respaldo">{t("Abre OpenTable aquí", "Open OpenTable here")}</a></p>
      <p class="reserva-nota">{t(f"Se abre OpenTable con tu selección; ahí confirmas con tu tarjeta. Para más de {SITE['max_widget']} personas, escríbenos por WhatsApp.", f"OpenTable opens with your selection; you confirm there with a card. For more than {SITE['max_widget']} guests, message us on WhatsApp.")}</p>
    </form>
  </div>
  <aside class="reserva-lado">
    <div class="etiqueta">{t("5 personas o más", "5 guests or more")}</div>
    <p>{t("Los grupos los llevamos directo por WhatsApp para acomodarlos bien y, si hace falta, apartarles un área.", "We handle groups directly on WhatsApp so we can seat you properly and, if needed, hold an area for you.")}</p>
    <a class="btn" href="{wa(t('Hola, ROSSO. Quiero reservar para un grupo de ', 'Hi ROSSO, I would like to book for a group of '))}">{t("Escribir por WhatsApp", "Message us on WhatsApp")}</a>
    <div class="etiqueta" style="margin-top:2.5rem">{t("Horario", "Hours")}</div>
    <p>{"<br>".join(f"{e(a)} · {e(b)}" for a, b in (SITE['horario'] if L == "es" else SITE.get('horario_en', SITE['horario'])))}</p>
    <div class="etiqueta" style="margin-top:2.5rem">{t("Antes de venir", "Before you come")}</div>
    <p>{t("Toda reservación se garantiza con tarjeta. Puedes cancelar o modificar hasta las 2:30 pm del mismo día; después de esa hora, o si no llegan, se cobran $250 MXN por persona.", "Every reservation is guaranteed with a card. You can cancel or change it until 2:30 pm the same day; after that, or for no-shows, $250 MXN per guest is charged.")}</p>
    <p>{t(f"Te guardamos la mesa 15 minutos. No se permiten reservaciones múltiples ni juntar mesas. La cocina cierra a las {SITE['cocina_cierra']}.", f"We hold your table for 15 minutes. No multiple bookings or joining tables. The kitchen closes at {SITE.get('cocina_cierra_en', SITE['cocina_cierra'])}.")}</p>
  </aside>
</section>
"""
    return pagina(t("Reservar · ROSSO", "Book · ROSSO"), cuerpo, "/reservar/", t(f"Reserva tu mesa en ROSSO, Roma Norte: hasta {SITE['max_widget']} personas por OpenTable, grupos por WhatsApp.", f"Book your table at ROSSO, Roma Norte: up to {SITE['max_widget']} guests on OpenTable, groups via WhatsApp."), clase="pag-reservar")


def pag_eventos():
    hoy = dt.date.today()
    minimo = (hoy + dt.timedelta(days=1)).isoformat()
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">{t("Eventos privados", "Private events")}</div>
  <h1>{t("Cerramos la puerta y la casa es de ustedes.", "We close the door and the house is yours.")}</h1>
  <p class="nota">{t("Cumpleaños, cenas de equipo, lanzamientos, afters. Cuéntanos la fecha y cuántos son; te mandamos una propuesta por WhatsApp en menos de 24 horas.", "Birthdays, team dinners, launches, afterparties. Tell us the date and how many you are; we send a proposal on WhatsApp within 24 hours.")}</p>
</section>
{dupla(("cortinaentrada", t("La cortina roja de la entrada a ROSSO", "The red curtain at the entrance to ROSSO"), t("La entrada, por la cocina de Pavorosso", "The entrance, through Pavorosso's kitchen")),
        ("shake_barra", t("Bartender agitando un cóctel bajo el techo de luces", "Bartender shaking a cocktail under the ceiling of lights"), t("La barra, para ustedes", "The bar, for you")), "50% 50%")}
<section class="eventos">
  <div class="eventos-datos">
    <dl class="ficha">
      <dt>{t("Aforo", "Capacity")}</dt><dd>{SITE['aforo_sentados']} {t("sentados · hasta", "seated · up to")} {SITE['aforo_total']} {t("de pie", "standing")}</dd>
      <dt>{t("Barra", "Bar")}</dt><dd>{t("Carta completa, barra libre o cóctel de bienvenida", "Full menu, open bar or welcome cocktail")}</dd>
      <dt>{t("Cocina", "Kitchen")}</dt><dd>{t(f"Botanas para compartir hasta las {SITE['cocina_cierra']}", f"Sharing snacks until {SITE.get('cocina_cierra_en', SITE['cocina_cierra'])}")}</dd>
      <dt>{t("Formato", "Format")}</dt><dd>{t("Área reservada con ROSSO abierto, o exclusiva total", "Reserved area with ROSSO open, or full buyout")}</dd>
      <dt>{t("Música", "Music")}</dt><dd>{t("DJ de la casa o el suyo; audio incluido", "House DJ or your own; sound included")}</dd>
    </dl>
    <p class="nota">{t("Si son entre 5 y 8 y sólo quieren mesa, mejor", "If you are 5 to 8 and just want a table,")} <a href="{wa(t('Hola, ROSSO. Quiero reservar para un grupo.', 'Hi ROSSO, I would like to book for a group.'))}">{t("escríbenos por WhatsApp", "message us on WhatsApp")}</a>.</p>
    <p class="nota">{t("¿Es una producción de foto o video? Ve a", "Photo or video shoot? Go to")} <a href="{B}/producciones/">{t("locación", "location hire")}</a>.</p>
  </div>
  <form class="forma" id="forma-eventos" novalidate>
    <div class="campo"><label for="nombre">{t("Nombre", "Name")}</label><input id="nombre" name="nombre" required maxlength="80" autocomplete="name"></div>
    <div class="campo"><label for="whatsapp">WhatsApp</label><input id="whatsapp" name="whatsapp" required inputmode="tel" autocomplete="tel" placeholder="55 1234 5678"></div>
    <div class="campo"><label for="email">{t("Correo", "Email")} <span>({t("opcional", "optional")})</span></label><input id="email" name="email" type="email" autocomplete="email"></div>
    <div class="fila">
      <div class="campo"><label for="fecha">{t("Fecha", "Date")}</label><input id="fecha" name="fecha" type="date" required min="{minimo}"></div>
      <div class="campo"><label for="hora">{t("Hora de inicio", "Start time")}</label><input id="hora" name="hora" placeholder="8:00 pm" required></div>
    </div>
    <div class="fila">
      <div class="campo"><label for="personas">{t("Personas", "Guests")}</label><input id="personas" name="personas" type="number" min="5" max="80" required></div>
      <div class="campo"><label for="horas">{t("Duración", "Duration")}</label><select id="horas" name="horas">{"".join(f'<option value="{h}"{" selected" if h == 5 else ""}>{h} {t("horas", "hours")}</option>' for h in range(3, 8))}</select></div>
    </div>
    <div class="campo"><label for="tipo">{t("Formato", "Format")}</label><select id="tipo" name="tipo"><option value="no-se">{t("No sé todavía", "Not sure yet")}</option><option value="grupo">{t("Área reservada, ROSSO abierto", "Reserved area, ROSSO open")}</option><option value="exclusiva">{t("Exclusiva, ROSSO cerrado para nosotros", "Full buyout, ROSSO closed for us")}</option></select></div>
    <div class="campo"><label for="motivo">{t("Motivo", "Occasion")} <span>({t("opcional", "optional")})</span></label><input id="motivo" name="motivo" maxlength="60" placeholder="{t('Cumpleaños, cena de equipo, after…', 'Birthday, team dinner, afterparty…')}"></div>
    <div class="campo"><label for="mensaje">{t("Algo más", "Anything else")} <span>({t("opcional", "optional")})</span></label><textarea id="mensaje" name="mensaje" rows="3" maxlength="1000"></textarea></div>
    <div class="campo"><label for="idioma">{t("Idioma de la propuesta", "Proposal language")}</label><select id="idioma" name="idioma"><option value="es"{"" if L == "en" else " selected"}>Español</option><option value="en"{" selected" if L == "en" else ""}>English</option></select></div>
    <div class="campo miel" aria-hidden="true"><label for="empresa_web">Sitio web</label><input id="empresa_web" name="empresa_web" tabindex="-1" autocomplete="off"></div>
    <button class="btn" type="submit">{t("Pedir propuesta", "Request a proposal")}</button>
    <p class="forma-msg" id="forma-msg" role="status"></p>
  </form>
</section>
"""
    return pagina(t("Eventos privados · ROSSO", "Private events · ROSSO"), cuerpo, "/eventos/", t("Renta ROSSO para tu evento privado en Roma Norte: hasta 50 personas, barra completa, propuesta en 24 horas.", "Hire ROSSO for your private event in Roma Norte: up to 50 guests, full bar, proposal within 24 hours."), clase="pag-eventos")


# ---------------------------------------------------------------- tarjetas de regalo
def pag_regalo():
    montos = SITE.get("regalo_montos", [500, 1000, 2000, 3000])
    notas = ({500: "Dos cócteles y algo de picar", 1000: "Una noche para dos", 2000: "La cuenta de una mesa", 3000: "Una celebración"} if L == "es"
             else {500: "Two cocktails and a snack", 1000: "A night for two", 2000: "A table's bill", 3000: "A celebration"})
    opciones = "".join(
        f'<label class="monto"><input type="radio" name="monto" value="{m}"{" checked" if i == 1 else ""}>'
        f'<span class="monto-cifra">${m:,}</span><span class="monto-nota">{notas.get(m, "")}</span></label>'
        for i, m in enumerate(montos))
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">{t("Tarjeta de regalo", "Gift card")}</div>
  <h1>{t("Regala una noche en ROSSO.", "Give someone a night at ROSSO.")}</h1>
  <p class="nota">{t("Eliges el monto, escribes a quién va y pagas en línea. El código aparece al instante y se canjea en barra: cócteles, botanas o la cuenta completa. Vale 12 meses y el saldo que sobre se queda para la siguiente visita.", "Pick the amount, say who it is for and pay online. The code appears instantly and is redeemed at the bar: cocktails, snacks or the whole bill. Valid for 12 months; any remaining balance stays for the next visit.")}</p>
</section>
{cine("coctel_queridodiario", t("Cóctel Querido Diario sobre la barra de ROSSO", "Querido Diario cocktail on ROSSO's bar"), t("Querido Diario, uno de la casa", "Querido Diario, one of the house cocktails"), "50% 60%")}
<section class="regalo" id="regalo">
  <div class="regalo-pasos">
    <ol class="pasos">
      <li><strong>{t("Eliges y pagas.", "Choose and pay.")}</strong> {t("Tarjeta de crédito o débito, cobro seguro con Stripe.", "Credit or debit card, secure checkout with Stripe.")}</li>
      <li><strong>{t("Recibes el código.", "Get the code.")}</strong> {t("En pantalla al terminar, con una tarjeta para compartir o imprimir.", "On screen when you finish, with a card to share or print.")}</li>
      <li><strong>{t("Se canjea en barra.", "Redeem at the bar.")}</strong> {t("Quien lo reciba dicta el código y se descuenta de su cuenta.", "Whoever receives it reads out the code and it comes off their bill.")}</li>
    </ol>
    <p class="nota mini">{t(f"Vigencia de 12 meses desde la compra. No es canjeable por efectivo. Para más de {SITE['max_widget']} personas o eventos,", f"Valid for 12 months from purchase. Not redeemable for cash. For more than {SITE['max_widget']} guests or events,")} <a href="{B}/eventos/">{t("ver eventos privados", "see private events")}</a>.</p>
  </div>
  <form class="forma" id="forma-regalo" novalidate>
    <fieldset class="montos"><legend>{t("Monto", "Amount")}</legend>{opciones}</fieldset>
    <div class="fila">
      <div class="campo"><label for="g-de">{t("De parte de", "From")}</label><input id="g-de" name="de" maxlength="80" autocomplete="name" required></div>
      <div class="campo"><label for="g-para">{t("Para", "To")}</label><input id="g-para" name="para" maxlength="80" required></div>
    </div>
    <div class="campo"><label for="g-mensaje">{t("Mensaje", "Message")} <span>({t("opcional, va en la tarjeta", "optional, goes on the card")})</span></label><textarea id="g-mensaje" name="mensaje" rows="2" maxlength="200"></textarea></div>
    <div class="campo"><label for="g-email">{t("Tu correo", "Your email")} <span>({t("para el recibo", "for the receipt")})</span></label><input id="g-email" name="email" type="email" autocomplete="email" required></div>
    <button class="btn" type="submit" id="g-pagar">{t("Pagar", "Pay")} $1,000</button>
    <p class="forma-msg" id="forma-msg" role="status"></p>
  </form>
</section>
"""
    return pagina(t("Tarjeta de regalo · ROSSO", "Gift card · ROSSO"), cuerpo, "/regalo/", t("Regala una noche en ROSSO: tarjeta de regalo canjeable en barra, pago en línea, código al instante, vigencia de 12 meses.", "Give a night at ROSSO: gift card redeemable at the bar, online payment, instant code, valid 12 months."), clase="pag-regalo")


def pag_regalo_gracias():
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">{t("Tarjeta de regalo", "Gift card")}</div>
  <h1 id="g-titulo">{t("Confirmando tu pago…", "Confirming your payment…")}</h1>
  <p class="nota" id="g-nota">{t("Un momento, estamos generando tu código.", "One moment, we are generating your code.")}</p>
</section>
<section class="regalo-resultado" id="g-resultado" hidden>
  <div class="codigo-caja">
    <div class="etiqueta">{t("Código", "Code")}</div>
    <div class="codigo" id="g-codigo">ROSSO-····-····</div>
    <div class="codigo-datos" id="g-datos"></div>
    <div class="codigo-acciones">
      <button class="btn" type="button" id="g-copiar">{t("Copiar código", "Copy code")}</button>
      <a class="btn btn-linea" id="g-ver" href="#">{t("Ver la tarjeta", "See the card")}</a>
      <a class="btn btn-linea" id="g-wa" href="#" rel="noopener">{t("Enviar por WhatsApp", "Send on WhatsApp")}</a>
    </div>
  </div>
  <p class="nota mini">{t("Guarda este código: es lo único que se necesita en barra. También te llegó el recibo de Stripe al correo que pusiste.", "Keep this code: it is all you need at the bar. Stripe also emailed the receipt to the address you gave.")}</p>
</section>
"""
    return pagina(t("Gracias · ROSSO", "Thank you · ROSSO"), cuerpo, "/regalo/gracias/", t("Tu tarjeta de regalo de ROSSO.", "Your ROSSO gift card."), clase="pag-regalo", extra_head='<meta name="robots" content="noindex">', con_pixel=False)


def pag_regalo_tarjeta():
    cuerpo = f"""
<section class="tarjeta-envoltura">
  <article class="tarjeta" id="tarjeta">
    <img class="tarjeta-marca" src="{A}/assets/rosso-wordmark-letras.svg" alt="ROSSO" width="1280" height="252">
    <div class="tarjeta-tipo">{t("Tarjeta de regalo", "Gift card")}</div>
    <div class="tarjeta-monto" id="t-monto">$ —</div>
    <div class="tarjeta-para" id="t-para"></div>
    <p class="tarjeta-mensaje" id="t-mensaje"></p>
    <div class="tarjeta-codigo" id="t-codigo">—</div>
    <div class="tarjeta-pie"><span id="t-vence"></span><span>{t("Canjeable en barra · Puebla 329, Roma Norte", "Redeem at the bar · Puebla 329, Roma Norte")}</span></div>
  </article>
  <p class="nota mini tarjeta-nota" id="t-nota">{t("Abre esta página desde la liga de tu tarjeta.", "Open this page from your gift card link.")}</p>
  <p class="tarjeta-acciones"><button class="btn" type="button" onclick="window.print()">{t("Imprimir o guardar en PDF", "Print or save as PDF")}</button></p>
</section>
"""
    return pagina(t("Tu tarjeta · ROSSO", "Your card · ROSSO"), cuerpo, "/regalo/tarjeta/", t("Tarjeta de regalo de ROSSO.", "ROSSO gift card."), clase="pag-regalo pag-tarjeta", extra_head='<meta name="robots" content="noindex">', con_pixel=False)


def pag_regalo_canje():
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">Barra · uso interno</div>
  <h1>Canje de tarjetas.</h1>
  <p class="nota">Escribe el código que dicta el cliente. Si tiene saldo, pon el monto de la cuenta y el PIN de la barra.</p>
</section>
<section class="canje">
  <form class="forma" id="forma-canje-buscar" novalidate>
    <div class="campo"><label for="c-codigo">Código</label><input id="c-codigo" name="codigo" placeholder="ROSSO-XXXX-XXXX" autocomplete="off" autocapitalize="characters" maxlength="16"></div>
    <button class="btn" type="submit">Consultar</button>
  </form>
  <div class="canje-tarjeta" id="c-info" hidden></div>
  <form class="forma" id="forma-canje" novalidate hidden>
    <div class="fila">
      <div class="campo"><label for="c-monto">Monto a descontar</label><input id="c-monto" name="monto" type="number" inputmode="numeric" min="1" step="1"></div>
      <div class="campo"><label for="c-pin">PIN de barra</label><input id="c-pin" name="pin" type="password" inputmode="numeric" autocomplete="off" maxlength="8"></div>
    </div>
    <button class="btn" type="submit">Descontar</button>
  </form>
  <p class="forma-msg" id="forma-msg" role="status"></p>
</section>
"""
    return pagina("Canje · ROSSO", cuerpo, "/regalo/canje/", "Uso interno.", clase="pag-regalo", extra_head='<meta name="robots" content="noindex,nofollow">', con_pixel=False)


# ---------------------------------------------------------------- boletos de shows
def hora12(h):
    hh, mm = (int(x) for x in h.split(":"))
    return f"{(hh - 1) % 12 + 1}:{mm:02d} {'am' if hh < 12 else 'pm'}"


def shows_publicos():
    """Shows con página: visible "si" u "oculto" (el oculto no sale en portada, noches ni sitemap)."""
    return [s for s in BOLETOS if s.get("visible") in ("si", "oculto")]


def shows_anunciados():
    hoy = dt.date.today().isoformat()
    return sorted((s for s in BOLETOS if s.get("visible") == "si" and s["fecha"] >= hoy), key=lambda s: s["fecha"])


def fecha_corta(iso):
    d = dt.date.fromisoformat(iso)
    if L == "en":
        return f"{DIAS_EN[d.weekday()][:3]}, {MESES_EN[d.month - 1][:3]} {d.day}"
    return f"{DIAS[d.weekday()][:3].capitalize()} {d.day} {MESES[d.month - 1][:3]}"


def horas_cortas(s):
    """'7 y 9 pm' en vez de '7:00 pm y 9:00 pm' cuando todas son en punto y del mismo lado del día."""
    hs = [hora12(x["hora"]) for x in s["sesiones"]]
    if all(h.endswith(hs[0][-2:]) and ":00 " in h for h in hs):
        hs = [h.split(":")[0] for h in hs[:-1]] + [hs[-1].replace(":00", "")]
    return hs[0] if len(hs) == 1 else ", ".join(hs[:-1]) + t(" y ", " and ") + hs[-1]


def proximo_show():
    return next(iter(shows_anunciados()), None)


def cierre_vigente():
    """El cierre de site.json (p. ej. fin de año) mientras no haya pasado su último día."""
    c = SITE.get("cierre")
    return c if c and dt.date.today().isoformat() <= c["hasta"] else None


def attrs_cierre():
    """Para site.js: la tira 'Hoy' de la portada dice que está cerrado en esas fechas."""
    c = cierre_vigente()
    if not c:
        return ""
    txt = c["texto"] if L == "es" else c.get("texto_en", c["texto"])
    return f' data-cierre-desde="{e(c["desde"])}" data-cierre-hasta="{e(c["hasta"])}" data-cierre-txt="{e(txt)}"'


def cinta_cierre():
    """Aviso de cierre arriba de la cabecera en todo el sitio, también en la portada. site.js lo quita
    pasado el último día aunque nadie vuelva a armar el sitio."""
    c = cierre_vigente()
    if not c:
        return ""
    txt = c["texto"] if L == "es" else c.get("texto_en", c["texto"])
    return (f'<div class="cinta" data-show-hasta="{e(c["hasta"])}"><span class="cinta-k">{t("Aviso", "Notice")}</span>'
            f'<span class="cinta-t">{e(txt)}</span></div>')


def cinta_show(ruta):
    """Barra arriba de la cabecera en todo el sitio mientras haya un show anunciado. No va en la
    portada (ahí está el cartel), en las páginas del show ni en las internas (las de con_pixel=False)."""
    s = proximo_show()
    if not s or ruta == "/" or ruta.startswith("/boletos/"):
        return ""
    return (f'<a class="cinta" href="{B}/boletos/{e(s["slug"])}/" data-show-hasta="{e(s["fecha"])}"><span class="cinta-k">{t("En vivo", "Live")}</span>'
            f'<span class="cinta-t"><strong>{e(s["artista"])}</strong> · {e(fecha_corta(s["fecha"]))} · {e(horas_cortas(s))}</span>'
            f'<span class="cinta-cta">{t("Boletos", "Tickets")} →</span></a>')


def cartel_show():
    """El headline de la portada mientras haya un show anunciado: nombre grande, fecha y botón.
    El 'quedan N lugares' lo pone site.js cuando ya son pocos."""
    s = proximo_show()
    if not s:
        return ""
    d = s[L]
    liga = f'{B}/boletos/{e(s["slug"])}/'
    cupos = {int(x["cupo"]) for x in s["sesiones"]}
    n = min(cupos)
    lugares = t(f" · {n} lugares por sesión", f" · {n} seats per set") if len(cupos) == 1 else ""
    return f"""<div class="cartel" data-show="{e(s["slug"])}" data-show-hasta="{e(s["fecha"])}">
    <div class="cartel-k">{t("Show en vivo", "Live show")}{(" · " + e(d["gancho"])) if d.get("gancho") else ""}</div>
    <h2 class="cartel-nombre"><a href="{liga}">{e(s["artista"])}</a></h2>
    <p class="cartel-fecha"><span>{e(fecha_larga(s["fecha"]))}</span> <span>{e(horas_cortas(s))}</span></p>
    <p class="cartel-texto">{e(d.get("cartel") or d["descripcion"])}</p>
    <div class="cartel-pie"><a class="btn" href="{liga}">{t("Comprar boletos", "Get tickets")}</a>
      <span class="cartel-precio">${s["precio"]:,} {t("por persona", "per person")}{lugares}<span class="show-cupo" data-show-cupo></span></span></div>
  </div>"""


def show_de_hoy_attrs():
    """Para la tira 'Hoy' de la portada: la noche del show dice eso y no 'domingo de vinilos'."""
    s = proximo_show()
    if not s:
        return ""
    return (f' data-show-fecha="{e(s["fecha"])}" data-show-txt="{e(s["artista"] + " · " + horas_cortas(s))}"'
            f' data-show-url="{B}/boletos/{e(s["slug"])}/"')


def bloque_shows():
    """Aviso de los shows con boleto (noches). Lo que queda lo pinta site.js con el API."""
    out = ""
    for s in shows_anunciados():
        horas = t(" y ", " and ").join(x[L] for x in s["sesiones"])
        out += (f'<div class="hoy show-aviso" data-show="{e(s["slug"])}" data-show-hasta="{e(s["fecha"])}"><span class="k">Show</span>'
                f'<span class="t"><strong>{e(s["artista"])}</strong> · {e(fecha_larga(s["fecha"]))} · {e(horas)} · '
                f'${s["precio"]:,}<span class="show-cupo" data-show-cupo></span></span>'
                f'<a class="enlace" href="{B}/boletos/{e(s["slug"])}/">{t("Boletos", "Tickets")}</a></div>')
    return out


def pag_boleto(s):
    d = s[L]
    ruta = f"/boletos/{s['slug']}/"
    sesiones = "".join(
        f'<label class="monto"><input type="radio" name="sesion" value="{e(x["id"])}"{" checked" if i == 0 else ""}>'
        f'<span class="monto-cifra">{e(x[L])}</span>'
        f'<span class="monto-nota" data-cupo="{e(x["id"])}">{t("Puertas", "Doors")} {e(hora12(x["puertas"]))} · {x["cupo"]} {t("lugares", "seats")}</span></label>'
        for i, x in enumerate(s["sesiones"]))
    cuantos = "".join(f'<option value="{n}"{" selected" if n == min(2, s["max_por_compra"]) else ""}>{n}</option>'
                      for n in range(1, s["max_por_compra"] + 1))
    horas = t(" y ", " and ").join(x[L] for x in s["sesiones"])
    eventos = [{"@context": "https://schema.org", "@type": "Event", "name": f'{s["artista"]} · {x[L]}',
                "startDate": f'{s["fecha"]}T{x["hora"]}:00-06:00', "doorTime": f'{s["fecha"]}T{x["puertas"]}:00-06:00',
                "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                "eventStatus": "https://schema.org/EventScheduled",
                "location": {"@type": "BarOrPub", "name": SITE["nombre_largo"],
                             "address": {"@type": "PostalAddress", "streetAddress": "Puebla 329", "addressLocality": "Ciudad de México",
                                         "postalCode": "06700", "addressCountry": "MX"}},
                "performer": {"@type": "Person", "name": s["artista"]},
                "offers": {"@type": "Offer", "price": str(s["precio"]), "priceCurrency": "MXN", "url": URL + B + ruta,
                           "availability": "https://schema.org/InStock"}} for x in s["sesiones"]]
    datos = json.dumps({"slug": s["slug"], "precio": s["precio"], "max": s["max_por_compra"]}, ensure_ascii=False)
    foto_ = s.get("foto") or ["espacio_vistaconsola", "50% 72%"]
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">{t("Show con boleto", "Ticketed show")} · {e(fecha_larga(s["fecha"]))}</div>
  <h1>{e(d["titulo"])}</h1>
  <p class="nota">{e(d["texto"])}</p>
</section>
{cine(foto_[0], d["titulo"], "", foto_[1])}
<section class="regalo" id="boletos">
  <div class="regalo-pasos">
    <dl class="ficha">
      <dt>{t("Cuándo", "When")}</dt><dd>{e(fecha_larga(s["fecha"]))} · {e(horas)}</dd>
      <dt>{t("Sesiones", "Sets")}</dt><dd>{t(f"{len(s['sesiones'])} sesiones de {s.get('duracion_min', 60)} minutos; cada boleto es para una.", f"{len(s['sesiones'])} sets of {s.get('duracion_min', 60)} minutes; each ticket is for one.")}</dd>
      <dt>{t("Precio", "Price")}</dt><dd>${s["precio"]:,} {t("por persona, IVA incluido. Sin cargos extra.", "per person, tax included. No extra fees.")}</dd>
      <dt>{t("Dónde", "Where")}</dt><dd>ROSSO · Puebla 329, Roma Norte</dd>
    </dl>
    <ol class="pasos">
      <li><strong>{t("Eliges sesión y pagas.", "Pick a set and pay.")}</strong> {t("Tarjeta de crédito o débito, Apple Pay o Google Pay, cobro seguro con Stripe.", "Credit or debit card, Apple Pay or Google Pay, secure checkout with Stripe.")}</li>
      <li><strong>{t("Recibes tu código.", "Get your code.")}</strong> {t("En pantalla al terminar y en el recibo que te llega al correo.", "On screen when you finish and on the receipt we email you.")}</li>
      <li><strong>{t("En la puerta.", "At the door.")}</strong> {t("Te pedimos tu nombre y tu código. Con tu boleto pagado tu lugar está asegurado; puedes llegar desde la hora de puertas.", "We ask for your name and code. Once your ticket is paid your spot is guaranteed; you can arrive from the time doors open.")}</li>
    </ol>
    <p class="nota mini">{e(d.get("politica", ""))} <a href="{B}/privacidad/">{t("Aviso de privacidad", "Privacy notice")}</a>.</p>
  </div>
  <form class="forma" id="forma-boletos" method="post" novalidate>
    <fieldset class="montos"><legend>{t("Sesión", "Set")}</legend>{sesiones}</fieldset>
    <div class="fila">
      <div class="campo"><label for="b-cantidad">{t("Boletos", "Tickets")}</label><select id="b-cantidad" name="cantidad">{cuantos}</select></div>
      <div class="campo"><label for="b-nombre">{t("Nombre", "Name")} <span>({t("el que buscamos en la puerta", "the one we look up at the door")})</span></label><input id="b-nombre" name="nombre" maxlength="60" autocomplete="name" required></div>
    </div>
    <div class="fila">
      <div class="campo"><label for="b-email">{t("Correo", "Email")} <span>({t("para el recibo", "for the receipt")})</span></label><input id="b-email" name="email" type="email" autocomplete="email" required></div>
      <div class="campo"><label for="b-whatsapp">WhatsApp <span>({t("opcional, por si cambia algo", "optional, in case anything changes")})</span></label><input id="b-whatsapp" name="whatsapp" type="tel" inputmode="tel" autocomplete="tel" maxlength="20"></div>
    </div>
    <div class="miel" aria-hidden="true"><label for="b-x9">{t("No llenar", "Leave empty")}</label><input id="b-x9" name="b_x9" tabindex="-1" autocomplete="off"></div>
    <button class="btn" type="submit" id="b-pagar" disabled>{t("Pagar", "Pay")} ${s["precio"] * min(2, s["max_por_compra"]):,}</button>
    <p class="forma-msg" id="forma-msg" role="status"></p>
  </form>
</section>
<script id="b-datos" type="application/json">{datos}</script>
"""
    robots = '<meta name="robots" content="noindex">' if s.get("visible") != "si" else ""
    og = (URL + "/assets/fotos/" + s["og"]) if s.get("og") else None
    return pagina(d["titulo"], cuerpo, ruta, d["descripcion"], clase="pag-regalo pag-boletos", og_img=og,
                  extra_head=robots + "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in eventos))


def pag_boletos_gracias():
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">{t("Boletos", "Tickets")}</div>
  <h1 id="b-titulo">{t("Confirmando tu pago…", "Confirming your payment…")}</h1>
  <p class="nota" id="b-nota">{t("Un momento, estamos confirmando tus lugares.", "One moment, we are confirming your seats.")}</p>
</section>
<section class="regalo-resultado" id="b-resultado" hidden>
  <div class="codigo-caja">
    <div class="etiqueta">{t("Tu código", "Your code")}</div>
    <div class="codigo" id="b-codigo">···-···</div>
    <div class="codigo-datos" id="b-datos-compra"></div>
    <div class="codigo-acciones">
      <button class="btn" type="button" id="b-copiar">{t("Copiar código", "Copy code")}</button>
      <a class="btn btn-linea" id="b-wa" href="#" rel="noopener">{t("Mandármelo por WhatsApp", "Send it to myself on WhatsApp")}</a>
    </div>
  </div>
  <p class="nota mini">{t("En la puerta te pedimos tu nombre y este código. También viene en el recibo de Stripe que te llegó al correo.", "At the door we ask for your name and this code. It is also on the Stripe receipt we emailed you.")}</p>
</section>
"""
    return pagina(t("Tus boletos · ROSSO", "Your tickets · ROSSO"), cuerpo, "/boletos/gracias/", t("Tus boletos de ROSSO.", "Your ROSSO tickets."),
                  clase="pag-regalo pag-boletos", con_pixel=False,
                  extra_head='<meta name="robots" content="noindex"><meta name="referrer" content="no-referrer">')


def pag_boletos_puerta():
    # en orden de fecha; site.js preselecciona el de hoy o el siguiente
    opciones = "".join(f'<option value="{e(s["slug"])}" data-fecha="{e(s["fecha"])}">{e(s["artista"])} · {e(s["fecha"])}</option>'
                       for s in sorted(BOLETOS, key=lambda s: s["fecha"]))
    cuantos = "".join(f'<option value="{n}">{n}</option>' for n in range(1, 7))
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">Puerta · uso interno</div>
  <h1>Lista de puerta.</h1>
  <p class="nota">Usa los datos del celular, no el WiFi del bar: si alguien se equivoca de PIN en la barra, todo el WiFi espera 15 minutos.</p>
</section>
<section class="canje puerta">
  <form class="forma" id="forma-puerta" novalidate>
    <div class="fila">
      <div class="campo"><label for="p-show">Show</label><select id="p-show" name="show">{opciones}</select></div>
      <div class="campo"><label for="p-pin">PIN</label><input id="p-pin" name="pin" type="password" inputmode="numeric" autocomplete="off" maxlength="12"></div>
    </div>
    <button class="btn" type="submit">Abrir lista</button>
  </form>
  <div id="p-panel" hidden>
    <div class="puerta-barra"><span id="p-estado" class="mini"></span><button class="btn btn-linea" type="button" id="p-refrescar">Actualizar</button></div>
    <div class="campo"><label for="p-buscar">Buscar</label><input id="p-buscar" type="search" placeholder="Nombre, código o últimos 4 del WhatsApp" autocomplete="off" autocapitalize="off"></div>
    <div id="p-sesiones"></div>
    <details class="puerta-mas">
      <summary>Venta en puerta o cortesía</summary>
      <form class="forma" id="forma-puerta-venta" novalidate>
        <div class="fila">
          <div class="campo"><label for="pv-sesion">Sesión</label><select id="pv-sesion" name="sesion"></select></div>
          <div class="campo"><label for="pv-cantidad">Cuántos</label><select id="pv-cantidad" name="cantidad">{cuantos}</select></div>
        </div>
        <div class="fila">
          <div class="campo"><label for="pv-tipo">Tipo</label><select id="pv-tipo" name="tipo"><option value="puerta">Venta</option><option value="cortesia">Cortesía</option></select></div>
          <div class="campo"><label for="pv-metodo">Cómo pagó</label><select id="pv-metodo" name="metodo"><option value="efectivo">Efectivo</option><option value="clip">Clip</option><option value="transferencia">Transferencia</option></select></div>
        </div>
        <div class="fila">
          <div class="campo"><label for="pv-nombre">Nombre</label><input id="pv-nombre" name="nombre" maxlength="60" autocomplete="off"></div>
          <div class="campo"><label for="pv-pidio">Cortesía de parte de <span>(opcional)</span></label><input id="pv-pidio" name="pidio" maxlength="30" autocomplete="off"></div>
        </div>
        <label class="casilla"><input type="checkbox" id="pv-entran" name="entran" checked> Ya está aquí: marcar su entrada</label>
        <button class="btn" type="submit" id="pv-registrar">Registrar y marcar entrada</button>
      </form>
    </details>
    <details class="puerta-mas">
      <summary>Pablo</summary>
      <div class="puerta-acciones">
        <button class="btn btn-linea" type="button" data-accion="pausa" id="p-pausa">Pausar venta en línea</button>
        <button class="btn btn-linea" type="button" data-accion="lista">Mandar lista a Telegram</button>
        <button class="btn btn-linea" type="button" data-accion="liquidacion">Mandar liquidación a Telegram</button>
        <button class="btn btn-linea" type="button" data-accion="cortesias">Tope de cortesías</button>
      </div>
      <p class="nota mini">El cupo y los pagos en curso se cambian en cada sesión. La liquidación sólo le llega a Pablo.</p>
    </details>
  </div>
  <div class="dialogo" id="p-dialogo" role="dialog" aria-modal="true" aria-labelledby="p-dialogo-texto" hidden>
    <div class="dialogo-caja">
      <p id="p-dialogo-texto"></p>
      <div class="campo" id="p-dialogo-campo-caja" hidden><input id="p-dialogo-campo" autocomplete="off" maxlength="80"></div>
      <div class="puerta-acciones"><button class="btn" type="button" id="p-dialogo-si">Sí</button><button class="btn btn-linea" type="button" id="p-dialogo-no">No</button></div>
    </div>
  </div>
  <p class="forma-msg" id="forma-msg" role="status"></p>
</section>
"""
    return pagina("Puerta · ROSSO", cuerpo, "/boletos/puerta/", "Uso interno.", clase="pag-regalo pag-puerta", con_pixel=False,
                  extra_head='<meta name="robots" content="noindex,nofollow"><meta name="referrer" content="no-referrer">')


# ---------------------------------------------------------------- club ROSSO y privacidad
def pag_club():
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">Club ROSSO</div>
  <h1>{t("Los de la casa se enteran primero.", "Friends of the house hear it first.")}</h1>
  <p class="nota">{t("Déjanos tu WhatsApp y te avisamos de las noches especiales, los DJs invitados y lo nuevo de la carta. Si nos dices cuándo cumples años, la casa invita un cóctel esa semana.", "Leave us your WhatsApp and we will tell you about special nights, guest DJs and what is new on the menu. Tell us your birthday and the house buys you a cocktail that week.")}</p>
</section>
{cine("espacio_corner", t("Banca roja de ROSSO bajo luz roja", "ROSSO's red bench under red light"), t("La banca, para quedarse", "The bench, to stay a while"), "50% 50%")}
<section class="club">
  <form class="forma" id="forma-club" novalidate>
    <div class="campo"><label for="k-nombre">{t("Nombre", "Name")}</label><input id="k-nombre" name="nombre" required maxlength="80" autocomplete="name"></div>
    <div class="campo"><label for="k-whatsapp">WhatsApp</label><input id="k-whatsapp" name="whatsapp" required inputmode="tel" autocomplete="tel" placeholder="55 1234 5678"></div>
    <div class="fila">
      <div class="campo"><label for="k-email">{t("Correo", "Email")} <span>({t("opcional", "optional")})</span></label><input id="k-email" name="email" type="email" autocomplete="email"></div>
      <div class="campo"><label for="k-cumple">{t("Cumpleaños", "Birthday")} <span>({t("día/mes, opcional", "day/month, optional")})</span></label><input id="k-cumple" name="cumple" placeholder="14/02" inputmode="numeric" maxlength="10"></div>
    </div>
    <label class="acepto"><input type="checkbox" name="acepto" value="1"> <span>{t("Acepto el", "I accept the")} <a href="{B}/privacidad/">{t("aviso de privacidad", "privacy notice")}</a>. {t("Solo mensajes de ROSSO, nunca más de dos al mes, y me puedo dar de baja cuando quiera.", "Only messages from ROSSO, never more than two a month, and I can opt out any time.")}</span></label>
    <div class="campo miel" aria-hidden="true"><label for="empresa_web">Sitio web</label><input id="empresa_web" name="empresa_web" tabindex="-1" autocomplete="off"></div>
    <button class="btn" type="submit">{t("Unirme", "Join")}</button>
    <p class="forma-msg" id="forma-msg" role="status"></p>
  </form>
</section>
"""
    return pagina("Club ROSSO", cuerpo, "/club/", t("Únete al Club ROSSO: noches especiales, DJs invitados y un cóctel de cumpleaños por cuenta de la casa.", "Join Club ROSSO: special nights, guest DJs and a birthday cocktail on the house."), clase="pag-club")


def pag_privacidad():
    if L == "en":
        cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">Privacy notice</div>
  <h1>What we do with your data.</h1>
  <p class="nota">Short version: we only use it to write to you about ROSSO. We never sell or share it.</p>
</section>
<section class="legal">
  <p><strong>Who is responsible.</strong> {e(SITE.get('razon_social', SITE['nombre_largo']))}, Puebla 329, Roma Norte, 06700, Mexico City, under Mexico's Federal Law on the Protection of Personal Data Held by Private Parties.</p>
  <p><strong>What we collect.</strong> Name, WhatsApp number and, if you give them, email and birthday (day and month). When you book or request a quote, also the date, time and party size. When you buy a show ticket, your name, email and, if you give it, WhatsApp, so you are on the door list.</p>
  <p><strong>What for.</strong> To tell you about special nights, guest DJs and menu news; to buy you a birthday cocktail; to handle your booking or quote; and to measure where our visits come from, without identifying you. The site uses the Meta pixel to measure the results of our Instagram and Facebook ads; you can limit it in your Meta account's ad settings.</p>
  <p><strong>How often.</strong> No more than two messages a month. Opt out any time by replying "baja" on WhatsApp or writing to hola@rossospeakeasy.com.</p>
  <p><strong>Who we share it with.</strong> No one. Data is stored on Google services; gift card and ticket payments are processed by Stripe and reservations for up to {SITE['max_widget']} guests go through OpenTable, each under their own terms.</p>
  <p><strong>Your rights.</strong> You can access, correct, delete or object to the use of your data, or withdraw consent, by writing to <a href="mailto:hola@rossospeakeasy.com">hola@rossospeakeasy.com</a>. We answer within 20 business days. The Spanish version at <a href="{A}/privacidad/">rossospeakeasy.com/privacidad</a> is the binding one.</p>
  <p class="mini">Last updated: {SITE.get('privacidad_fecha', '05/09/2026')}.</p>
</section>
"""
        return pagina("Privacy notice · ROSSO", cuerpo, "/privacidad/", "Privacy notice of Rosso Speakeasy.", clase="pag-legal")
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">Aviso de privacidad</div>
  <h1>Qué hacemos con tus datos.</h1>
  <p class="nota">Versión corta: solo los usamos para escribirte de ROSSO. No los vendemos ni los compartimos.</p>
</section>
<section class="legal">
  <p><strong>Responsable.</strong> {e(SITE.get('razon_social', SITE['nombre_largo']))}, con domicilio en Puebla 329, Roma Norte, 06700, Ciudad de México, es responsable del tratamiento de tus datos personales conforme a la Ley Federal de Protección de Datos Personales en Posesión de los Particulares.</p>
  <p><strong>Datos que recabamos.</strong> Nombre, número de WhatsApp y, si nos los das, correo electrónico y fecha de cumpleaños (día y mes). Al reservar o cotizar un evento, también la fecha, hora y número de personas. Al comprar un boleto para un show, tu nombre, correo y, si nos lo das, WhatsApp, para que estés en la lista de la puerta.</p>
  <p><strong>Para qué.</strong> Para avisarte de noches especiales, DJs invitados y novedades de la carta; para invitarte un cóctel en tu cumpleaños; para atender tu reservación o cotización; y para medir de dónde llegan nuestras visitas, sin identificarte. El sitio usa el píxel de Meta para medir el resultado de nuestros anuncios en Instagram y Facebook; puedes limitarlo desde la configuración de anuncios de tu cuenta de Meta. No usamos tus datos para ningún otro fin.</p>
  <p><strong>Cuántos mensajes.</strong> No más de dos al mes. Puedes darte de baja en cualquier momento contestando "baja" al WhatsApp o escribiendo a hola@rossospeakeasy.com.</p>
  <p><strong>Con quién se comparten.</strong> Con nadie. Los datos se guardan en servicios de Google (hojas de cálculo y nube) y, si compras una tarjeta de regalo o un boleto, el pago lo procesa Stripe con sus propios términos. Las reservaciones de hasta {SITE['max_widget']} personas se hacen a través de OpenTable, sujeto a su aviso de privacidad.</p>
  <p><strong>Tus derechos (ARCO).</strong> Puedes acceder, rectificar, cancelar u oponerte al uso de tus datos, o revocar tu consentimiento, escribiendo a <a href="mailto:hola@rossospeakeasy.com">hola@rossospeakeasy.com</a> con tu nombre y el dato que quieres consultar o borrar. Respondemos en un máximo de 20 días hábiles.</p>
  <p><strong>Cambios.</strong> Si este aviso cambia, publicamos la nueva versión en esta misma página.</p>
  <p class="mini">Última actualización: {SITE.get('privacidad_fecha', '05/09/2026')}.</p>
</section>
"""
    return pagina("Aviso de privacidad · ROSSO", cuerpo, "/privacidad/", "Aviso de privacidad de Rosso Speakeasy.", clase="pag-legal")


# ---------------------------------------------------------------- locación para producciones
def pag_producciones():
    hoy = dt.date.today()
    # Pablo, 20-dic-2026: nada con menos de una semana (LOC_ANTICIPACION en api/app.py). La
    # página es estática y este mínimo es el del día en que se construyó: site.js lo recalcula.
    minimo = (hoy + dt.timedelta(days=7)).isoformat()
    # Tiene que decir lo mismo que cobra el cotizador: LOC_* en api/app.py.
    precio = t("$2,200 por hora con mínimo de 3 horas. Jornada de 8 horas, $17,000, y $2,250 cada hora extra. Lunes, jornada completa de 12 horas, $23,000. Limpieza posterior, $1,500. Más IVA.",
               "$2,200 MXN per hour, 3-hour minimum. 8-hour day, $17,000, plus $2,250 per extra hour. Mondays, full 12-hour day, $23,000. Post-shoot cleaning, $1,500. Plus VAT.")
    tipos = [("foto", t("Fotografía", "Photography")), ("video", t("Video / comercial", "Video / commercial")), ("cine", t("Cine / serie", "Film / series")), ("redes", t("Contenido para redes", "Social content")), ("podcast", t("Podcast / grabación", "Podcast / recording")), ("otro", t("Otro", "Other"))]
    necesidades = [("barra", t("Barra con bartender", "Bar with bartender")), ("audio", t("Audio y cabina de DJ", "Sound and DJ booth")), ("cocina", t("Cocina de Pavorosso", "Pavorosso's kitchen")), ("vestidor", t("Espacio de vestidor y maquillaje", "Dressing and makeup space"))]
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">{t("Locación", "Location hire")}</div>
  <h1>{t("ROSSO también se renta como set.", "ROSSO is also for hire as a set.")}</h1>
  <p class="nota">{t("Fotografía, video, cine, contenido de marca y grabaciones. Un speakeasy de luz roja con techo de círculos, bancas alrededor de la barra y la cabina de DJ de frente al entrar, disponible en las horas en que el bar está cerrado.", "Photography, video, film, brand content and recordings. A red-lit speakeasy with a ceiling of circles, benches around the bar and the DJ booth facing you as you walk in, available in the hours the bar is closed.")}</p>
</section>
{mosaico(("voyeur", t("Detalle del salón de ROSSO bajo luz roja", "Detail of ROSSO's room under red light"), t("El salón", "The room")),
         ("espacio_corner", t("Banca roja con mesas de cóctel", "Red bench with cocktail tables"), t("La banca", "The bench")),
         ("shake_barra", t("Bartender agitando un cóctel en la barra", "Bartender shaking a cocktail at the bar"), t("La barra", "The bar")))}
<section class="eventos">
  <div class="eventos-datos">
    <dl class="ficha">
      <dt>{t("Espacio", "Space")}</dt><dd>{t("40 m² de salón: barra completa con bancas alrededor, cabina de DJ de frente a la entrada y techo de círculos de luz. Se entra por la cocina de Pavorosso.", "40 m² (430 sq ft) room: full bar with benches around it, DJ booth facing the entrance and a ceiling of light circles. Entrance through Pavorosso's kitchen.")}</dd>
      <dt>{t("Cuándo", "When")}</dt><dd>{t("Lunes todo el día. Martes a sábado hasta las 4:00 pm. Domingo hasta las 2:00 pm.", "Mondays all day. Tuesday to Saturday until 4:00 pm. Sundays until 2:00 pm.")}</dd>
      <dt>{t("Incluye", "Included")}</dt><dd>{t("Solo el lugar: acceso, luz de sala y energía. Bartender, barra, cocina, audio y personal se cotizan aparte.", "The venue only: access, room lighting and power. Bartender, bar, kitchen, sound and staff are quoted separately.")}</dd>
      <dt>{t("Aforo", "Capacity")}</dt><dd>{t(f"Hasta {SITE['aforo_total']} personas entre equipo y talento.", f"Up to {SITE['aforo_total']} people including crew and talent.")}</dd>
      <dt>{t("Tarifa", "Rate")}</dt><dd>{e(precio)}</dd>
      <dt>{t("Apartado", "Booking")}</dt><dd>{t("50% para bloquear la fecha; el saldo y un depósito en garantía de $10,000, reembolsable, a más tardar 48 horas antes del llamado. Cancelación: con 7 días o más de aviso, el apartado se usa para otra fecha dentro de los 3 meses siguientes; con menos, no se devuelve. Pedimos al menos 7 días de anticipación. Respondemos en menos de 24 horas.", "50% to hold the date; the balance and a $10,000 refundable security deposit no later than 48 hours before the call. Cancellation: if you cancel 7 or more days before the call, the 50% goes toward another date within the following 3 months; otherwise it is not refunded. We ask for at least 7 days' notice. We answer within 24 hours.")}</dd>
    </dl>
    <p class="nota">{t("Para fiestas y cenas privadas, la página es", "For parties and private dinners, see")} <a href="{B}/eventos/">{t("eventos", "events")}</a>.</p>
  </div>
  <form class="forma" id="forma-produccion" novalidate>
    <div class="campo"><label for="p-nombre">{t("Nombre", "Name")}</label><input id="p-nombre" name="nombre" required maxlength="80" autocomplete="name"></div>
    <div class="fila">
      <div class="campo"><label for="p-whatsapp">WhatsApp</label><input id="p-whatsapp" name="whatsapp" required inputmode="tel" autocomplete="tel" placeholder="55 1234 5678"></div>
      <div class="campo"><label for="p-email">{t("Correo", "Email")} <span>({t("opcional", "optional")})</span></label><input id="p-email" name="email" type="email" autocomplete="email"></div>
    </div>
    <div class="fila">
      <div class="campo"><label for="p-proyecto">{t("Productora o proyecto", "Production company or project")}</label><input id="p-proyecto" name="proyecto" required maxlength="120"></div>
      <div class="campo"><label for="p-tipo">{t("Tipo de producción", "Type of production")}</label><select id="p-tipo" name="tipo">{"".join(f'<option value="{v}">{tx}</option>' for v, tx in tipos)}</select></div>
    </div>
    <div class="fila">
      <div class="campo"><label for="p-fecha">{t("Fecha", "Date")}</label><input id="p-fecha" name="fecha" type="date" required min="{minimo}"></div>
      <div class="campo"><label for="p-hora">{t("Hora de llamado", "Call time")}</label><input id="p-hora" name="hora" placeholder="9:00 am" required></div>
    </div>
    <div class="fila">
      <div class="campo"><label for="p-horas">{t("Horas en locación", "Hours on location")}</label><select id="p-horas" name="horas">{"".join(f'<option value="{h}"{" selected" if h == 4 else ""}>{h} {t("horas", "hours")}</option>' for h in range(2, 13))}</select></div>
      <div class="campo"><label for="p-crew">{t("Personas en el equipo", "Crew size")}</label><input id="p-crew" name="crew" type="number" min="1" max="80" required></div>
    </div>
    <fieldset class="opciones"><legend>{t("Necesitan", "You need")}</legend>{"".join(f'<label class="opcion"><input type="checkbox" name="necesidades" value="{v}"> <span>{tx}</span></label>' for v, tx in necesidades)}</fieldset>
    <div class="campo"><label for="p-mensaje">{t("¿Qué van a grabar?", "What will you shoot?")} <span>({t("De qué trata, para qué marca o cliente y dónde se va a publicar", "What it's about, for which brand or client, and where it will be published")})</span></label><textarea id="p-mensaje" name="mensaje" rows="3" maxlength="1000" required></textarea></div>
    <div class="campo miel" aria-hidden="true"><label for="empresa_web">Sitio web</label><input id="empresa_web" name="empresa_web" tabindex="-1" autocomplete="off"></div>
    <button class="btn" type="submit">{t("Pedir cotización", "Request a quote")}</button>
    <p class="forma-msg" id="forma-msg" role="status"></p>
  </form>
</section>
"""
    return pagina(t("Locación para producciones · ROSSO", "Location hire · ROSSO"), cuerpo, "/producciones/", t("Renta ROSSO como locación para fotografía, video, cine y contenido: speakeasy de luz roja en Roma Norte, disponible cuando el bar está cerrado.", "Hire ROSSO as a location for photo, video, film and content: a red-lit speakeasy in Roma Norte, available when the bar is closed."), clase="pag-producciones")


# ---------------------------------------------------------------- perfil de DJ y Sello ROSSO
def pag_dj():
    # maridaje por género: qué pedir según lo que suena (nombres de la carta)
    maridaje = {c["slug"]: {"nombre": c["nombre"], "notas": c[L]["notas"], "ingredientes": c[L]["ingredientes"]} for c in QUIZ["cocteles"]}
    cuerpo = f"""
<section class="dj-hero">
  <div class="dj-hero-img">{img("espacio_vistaconsola", t("La cabina de ROSSO bajo el techo de círculos rojos", "ROSSO's booth under the ceiling of red circles"), "100vw", lazy=False)}</div>
  <div class="dj-hero-txt">
    <div class="etiqueta">{t("Selector en ROSSO", "Selector at ROSSO")}</div>
    <h1 id="dj-nombre">…</h1>
    <div class="dj-chips" id="dj-chips"></div>
  </div>
</section>
<section class="dj-sec" id="dj" hidden>
  <div class="dj-rejilla">
    <div class="dj-col">
      <div class="dj-proxima" id="dj-proxima" hidden>
        <div class="etiqueta" id="dj-proxima-k">{t("Próxima fecha", "Next date")}</div>
        <div class="dj-fecha" id="dj-proxima-fecha"></div>
        <div class="hero-cta">
          <a class="btn" id="dj-reservar" href="{B}/reservar/">{t("Reservar esa noche", "Book that night")}</a>
          <button class="btn btn-linea" type="button" id="dj-historia" hidden>{t("Imagen para tu historia", "Image for your story")}</button>
        </div>
      </div>
      <figure class="dj-foto" id="dj-foto" hidden></figure>
      <p class="dj-bio" id="dj-bio" hidden></p>
      <p id="dj-ig"></p>
      <p id="dj-resumen" class="nota"></p>
    </div>
    <div class="dj-col">
      <div class="dj-trago" id="dj-trago" hidden>
        <div class="etiqueta" id="dj-trago-k">{t("Para esta música, pide", "For this music, order")}</div>
        <h2 id="dj-trago-nombre"></h2>
        <p class="q-notas" id="dj-trago-notas"></p>
        <p class="nota" id="dj-trago-ing"></p>
        <a class="enlace" href="{B}/quiz/">{t("¿O prefieres saber qué cóctel eres?", "Or find out which cocktail you are")}</a>
      </div>
      <div class="dj-llegar">
        <div class="etiqueta">{t("Cómo llegar", "How to get in")}</div>
        <p>{t("Puebla 329, Roma Norte. Entras por Pavorosso, cruzas la cocina y abres la cortina roja. La cabina es lo primero que ves.", "Puebla 329, Roma Norte. Walk in through Pavorosso, cross the kitchen and pull back the red curtain. The booth is the first thing you see.")}</p>
        <p class="nota">{t(f"Sesión de 9 pm a 1 am · sin cover · mesas de hasta {SITE['max_widget']} personas con reserva; grupos por", f"Session 9 pm to 1 am · no cover · tables for up to {SITE['max_widget']} with a booking; groups via")} <a href="{wa(t('Hola, ROSSO. Quiero reservar para un grupo.', 'Hi ROSSO, I would like to book for a group.'))}">WhatsApp</a>.</p>
      </div>
    </div>
  </div>
  <div id="dj-fechas-caja">
    <div class="etiqueta" style="margin-top:2.5rem" id="dj-prox-k">{t("Próximas fechas", "Upcoming dates")}</div>
    <ul class="agenda" id="dj-proximas"></ul>
    <div class="etiqueta" style="margin-top:2rem">{t("Ha tocado en ROSSO", "Has played at ROSSO")}</div>
    <ul class="agenda agenda-pasada" id="dj-pasadas"></ul>
  </div>
  <div id="dj-semana-caja" hidden>
    <div class="etiqueta" style="margin-top:2.5rem">{t("También esta semana", "Also this week")}</div>
    <ul class="agenda" id="dj-semana"></ul>
  </div>
  <p class="nota" style="margin-top:2rem"><a class="enlace" href="{B}/noches/">{t("Todas las noches", "All the nights")}</a></p>
</section>
<p class="nota" id="dj-error" hidden style="padding:0 var(--gutter) 4rem">{t("No encontramos a ese selector.", "We could not find that selector.")}</p>
<script id="dj-maridaje" type="application/json">{json.dumps(maridaje, ensure_ascii=False)}</script>
"""
    return pagina(t("Selector · ROSSO", "Selector · ROSSO"), cuerpo, "/dj/", t("Selectores que tocan en ROSSO.", "Selectors who play at ROSSO."), clase="pag-dj", extra_head='<meta name="robots" content="noindex">')


def pag_sello():
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">Barra · uso interno</div>
  <h1>Sello ROSSO.</h1>
  <p class="nota">Busca al cliente por los últimos dígitos de su WhatsApp o por nombre. Cada {SITE.get('sello_premio_cada', 5)} visitas, cóctel de la casa.</p>
</section>
<section class="canje">
  <form class="forma" id="forma-sello-buscar" novalidate>
    <div class="fila">
      <div class="campo"><label for="s-q">WhatsApp o nombre</label><input id="s-q" name="q" placeholder="4 últimos dígitos" autocomplete="off"></div>
      <div class="campo"><label for="s-pin">PIN de barra</label><input id="s-pin" name="pin" type="password" inputmode="numeric" autocomplete="off" maxlength="8"></div>
    </div>
    <button class="btn" type="submit">Buscar</button>
  </form>
  <div id="s-lista" class="sello-lista"></div>
  <p class="forma-msg" id="forma-msg" role="status"></p>
  <p class="nota mini">¿No está en el Club? Que se dé de alta en <a href="{A}/club/">rossospeakeasy.com/club</a> desde su teléfono y vuelve a buscar.</p>
</section>
"""
    return pagina("Sello ROSSO · barra", cuerpo, "/club/sello/", "Uso interno.", clase="pag-sello", extra_head='<meta name="robots" content="noindex,nofollow">', con_pixel=False)


# ---------------------------------------------------------------- quiz: ¿qué cóctel eres?
def pag_quiz():
    datos = {"pesos": QUIZ.get("pesos", {}), "etiquetas": {k: v.get(L, k) for k, v in QUIZ.get("etiquetas", {}).items()},
             "preguntas": [{"q": p[L], "sentido": (p.get("sentido") or {}).get(L, ""), "opciones": [{"t": o[L], "rasgos": o["rasgos"], "sin_alcohol": o.get("sin_alcohol", False)} for o in p["opciones"]]} for p in QUIZ["preguntas"]],
             "cocteles": [{"slug": c["slug"], "nombre": c["nombre"], "rasgos": c["rasgos"], "sin_alcohol": c.get("sin_alcohol", False),
                           "ingredientes": c[L]["ingredientes"], "notas": c[L]["notas"], "porque": c[L]["porque"], "prioridad": c.get("prioridad", 99)} for c in QUIZ["cocteles"]]}
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">{t("El quiz", "The quiz")}</div>
  <h1>{t("¿Qué cóctel eres?", "Which cocktail are you?")}</h1>
  <p class="nota">{t("ROSSO explora el placer a través de los sentidos. Tres preguntas y te decimos cuál de los cócteles de la casa eres, y por qué.", "ROSSO explores pleasure through the senses. Three questions and we tell you which house cocktail you are, and why.")}</p>
</section>
<section class="quiz" id="quiz">
  <div class="quiz-progreso" aria-hidden="true"><span id="q-barra"></span></div>
  <div id="q-caja" class="quiz-caja">
    <p class="nota">{t("Cargando…", "Loading…")}</p>
  </div>
  <div class="q-fijo" id="q-fijo"><a class="btn" href="{B}/reservar/">{t("Reservar mesa", "Book a table")}</a></div>
  <div id="q-resultado" class="quiz-resultado" hidden data-fotos="{' '.join(sorted(p.stem for p in (RAIZ / 'assets' / 'fotos' / 'cocteles').glob('*.jpg') if not p.stem.endswith('-m')))}">
    <figure class="q-foto" id="q-foto" hidden><img alt="" loading="lazy"></figure>
    <div class="q-texto">
    <div class="etiqueta">{t("Tú eres", "You are")}</div>
    <h2 id="q-nombre"></h2>
    <p class="q-notas" id="q-notas"></p>
    <p class="q-ingredientes" id="q-ingredientes"></p>
    <p class="q-porque" id="q-porque"></p>
    <div class="hero-cta">
      <a class="btn" href="{B}/reservar/">{t("Reservar mesa", "Book a table")}</a>
      <button class="btn btn-linea" type="button" id="q-compartir">{t("Compartir", "Share")}</button>
      <a class="btn btn-linea" href="{B}/carta/">{t("Ver la carta", "See the menu")}</a>
    </div>
    <p class="nota mini"><a class="enlace" href="{B}/quiz/">{t("Volver a empezar", "Start over")}</a></p>
    </div>
  </div>
</section>
<script id="q-datos" type="application/json">{json.dumps(datos, ensure_ascii=False)}</script>
"""
    return pagina(t("¿Qué cóctel eres? · ROSSO", "Which cocktail are you? · ROSSO"), cuerpo, "/quiz/",
                  t("Tres preguntas y te decimos cuál cóctel de la casa de ROSSO eres.", "Three questions and we tell you which ROSSO house cocktail you are."), clase="pag-quiz")


# ---------------------------------------------------------------- invitación: noche de creadores y prensa
def inv_utc(hora):
    """Fecha y hora del evento en UTC (la CDMX va en UTC-6 todo el año) como AAAAMMDDTHHMMSSZ."""
    d = dt.datetime.fromisoformat(f"{INV['fecha']}T{hora}:00") + dt.timedelta(hours=6)
    return d.strftime("%Y%m%dT%H%M%SZ")


def inv_ics():
    lugar = f"ROSSO, {SITE['direccion']}, {SITE['ciudad']}"
    return ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//ROSSO//invitacion//ES\r\nBEGIN:VEVENT\r\n"
            f"UID:invitacion-{INV['fecha']}@{SITE['dominio']}\r\nDTSTAMP:{inv_utc(INV['hora_inicio'])}\r\n"
            f"DTSTART:{inv_utc(INV['hora_inicio'])}\r\nDTEND:{inv_utc(INV['hora_fin'])}\r\n"
            f"SUMMARY:ROSSO · Tres tragos{chr(92)}, a tu medida\r\nLOCATION:{lugar.replace(',', chr(92) + ',')}\r\n"
            f"DESCRIPTION:Entrada por la cocina de Pavorosso. {URL}/invitacion/\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")


def pag_invitacion():
    from urllib.parse import quote
    d = INV[L]
    datos = {"pesos": QUIZ.get("pesos", {}), "q1": d["q1"], "q1_pista": d["q1_pista"], "intensidad": INV.get("intensidad", {}),
             "tiempos": d["tiempos"], "saludo": d["saludo"], "cuando": d["cuando"], "whatsapp": SITE["whatsapp"],
             "fotos": sorted(p.stem for p in (RAIZ / "assets" / "fotos" / "cocteles").glob("*.jpg") if not p.stem.endswith("-m")),
             "preguntas": [{"q": p[L], "sentido": (p.get("sentido") or {}).get(L, ""), "opciones": [{"t": o[L], "rasgos": o["rasgos"], "sin_alcohol": o.get("sin_alcohol", False)} for o in p["opciones"]]} for p in QUIZ["preguntas"]],
             "cocteles": [{"slug": c["slug"], "nombre": c["nombre"], "rasgos": c["rasgos"], "sin_alcohol": c.get("sin_alcohol", False),
                           "ingredientes": c[L]["ingredientes"], "notas": c[L]["notas"], "prioridad": c.get("prioridad", 99)} for c in QUIZ["cocteles"]]}
    lugar = f"ROSSO, {SITE['direccion']}, {SITE['ciudad']}"
    gcal = ("https://calendar.google.com/calendar/render?action=TEMPLATE&text=" + quote("ROSSO · " + d["titulo"])
            + f"&dates={inv_utc(INV['hora_inicio'])}/{inv_utc(INV['hora_fin'])}&location=" + quote(lugar)
            + "&details=" + quote(t("Entrada por la cocina de Pavorosso.", "Enter through the kitchen of Pavorosso.") + f" {URL}{B}/invitacion/"))
    cuerpo = f"""
<section class="inv-hero">
  <div class="inv-fondo">{img("cortinaentrada", t("Una mano abre la cortina roja de la entrada a ROSSO", "A hand opens the red curtain at the entrance to ROSSO"), "100vw", lazy=False)}</div>
  <div class="inv-hero-caja">
    <img class="inv-marca" src="{A}/assets/rosso-wordmark-letras.svg" alt="ROSSO" width="1280" height="252">
    <div class="inv-abajo">
      <div class="etiqueta">{e(d["etiqueta"])}</div>
      <p class="inv-saludo" id="inv-saludo">{e(d["saludo_sin_nombre"])}</p>
      <h1>{e(d["titulo"])}</h1>
      <p class="inv-ficha">{e(d["cuando"])}<br>{e(d["donde"])}</p>
      <div class="hero-cta"><a class="btn" href="#inv-quiz">{e(d["boton"])}</a></div>
    </div>
  </div>
</section>
<section class="inv-texto">
  <p>{e(d["texto"])}</p>
</section>
<section class="quiz inv-quiz" id="inv-quiz">
  <div class="quiz-progreso" aria-hidden="true"><span id="inv-barra"></span></div>
  <div id="inv-caja" class="quiz-caja">
    <p class="nota">{t("Cargando…", "Loading…")}</p>
  </div>
  <div id="inv-resultado" class="inv-resultado" hidden>
    <div class="etiqueta">{e(d["resultado_etiqueta"])}</div>
    <h2 id="inv-eres"></h2>
    <p class="inv-servir">{e(d["resultado_titulo"])}</p>
    <ol class="inv-trio" id="inv-trio"></ol>
    <p class="nota mini"><button class="inv-otra" type="button" id="inv-otra">{t("Cambiar mis respuestas", "Change my answers")}</button></p>
    <div class="inv-confirma">
      <div class="etiqueta">{e(d["confirmar_etiqueta"])}</div>
      <p>{e(d["confirmar_texto"])}</p>
      <form class="forma" id="inv-forma">
        <div class="campo"><label for="inv-nombre">{t("Tu nombre", "Your name")}</label><input id="inv-nombre" name="nombre" autocomplete="name" required maxlength="60"></div>
        <div class="campo"><label for="inv-medio">{t("Instagram o medio", "Instagram or outlet")}</label><input id="inv-medio" name="medio" placeholder="@" maxlength="60" autocapitalize="none"></div>
        <div class="campo"><label for="inv-alergias">{t("Alergias o algo que no tomes", "Allergies or anything you avoid")} <span>({t("opcional", "optional")})</span></label><input id="inv-alergias" name="alergias" maxlength="120"></div>
        <button class="btn" type="submit">{t("Confirmar por WhatsApp", "Confirm on WhatsApp")}</button>
      </form>
      <p class="inv-ligas"><a class="enlace" href="{gcal}" rel="noopener" target="_blank">Google Calendar</a><a class="enlace" href="{A}/invitacion/rosso-1-dic.ics">{t("Calendario del teléfono", "Phone calendar")}</a><a class="enlace" href="{SITE['maps']}" rel="noopener">{t("Cómo llegar", "Directions")}</a></p>
    </div>
  </div>
</section>
<section class="inv-cierre">
  <p class="inv-ficha">{e(d["cuando"])}<br>{e(d["donde"])}</p>
  <p class="nota mini">{e(d["privada"])}</p>
</section>
<script id="inv-datos" type="application/json">{json.dumps(datos, ensure_ascii=False)}</script>
"""
    return pagina(t("Invitación · ROSSO", "Invitation · ROSSO"), cuerpo, "/invitacion/",
                  t(f"{d['cuando']}. Tres tragos pensados para ti, detrás de la cocina de Pavorosso.", f"{d['cuando']}. Three drinks made for you, behind the kitchen of Pavorosso."),
                  clase="pag-invitacion", extra_head='<meta name="robots" content="noindex,nofollow">',
                  og_img=URL + "/assets/invitacion-og.jpg", con_pixel=False, contactos=INV.get("contactos"))


# ---------------------------------------------------------------- páginas para búsqueda
def pag_seo(p):
    d = p[L]
    faq_html = "".join(f'<details class="faq"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in d["faq"])
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in d["faq"]]}, ensure_ascii=False)
    otras = "".join(f'<a class="enlace" href="{B}/{o["slug"]}/">{e(o[L]["etiqueta"])}</a>' for o in SEO["paginas"] if o["slug"] != p["slug"])
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">{e(d["etiqueta"])}</div>
  <h1>{e(d["h1"])}</h1>
</section>
{cine(p["foto"][0], d["h1"], d["pie"], p["foto"][1])}
<section class="legal seo">
  {"".join(f"<p>{e(x)}</p>" for x in d["parrafos"])}
  <div class="hero-cta">
    <a class="btn" href="{B}/reservar/">{t("Reservar mesa", "Book a table")}</a>
    <a class="btn btn-linea" href="{B}/carta/">{t("Ver la carta", "See the menu")}</a>
    <a class="btn btn-linea" href="{B}/noches/">{t("Esta semana", "This week")}</a>
  </div>
  <div data-agenda="4" hidden></div>
  <div class="etiqueta" style="margin-top:3rem">{t("Preguntas frecuentes", "Frequently asked questions")}</div>
  {faq_html}
  <p class="nota" style="margin-top:2rem">{otras}</p>
</section>
"""
    return pagina(d["titulo"], cuerpo, f"/{p['slug']}/", d["descripcion"], clase="pag-seo",
                  extra_head=f'<script type="application/ld+json">{faq_ld}</script>')


def pag_404():
    cuerpo = f"""
<section class="encabezado">
  <div class="etiqueta">404</div>
  <h1>{t("Esa puerta no existe.", "That door does not exist.")}</h1>
  <p class="nota"><a class="enlace" href="{B}/">{t("Volver a ROSSO", "Back to ROSSO")}</a></p>
</section>"""
    return pagina(t("No encontrado · ROSSO", "Not found · ROSSO"), cuerpo, "/404.html")


# ---------------------------------------------------------------- assets
def og_image():
    """La miniatura para compartir (assets/og.png) la genera herramientas/logos.py: foto + wordmark."""
    return


def main():
    if DOCS.exists():
        shutil.rmtree(DOCS)
    (DOCS / "assets").mkdir(parents=True)
    for f in ASSETS.iterdir():
        if f.is_file():
            shutil.copy(f, DOCS / "assets" / f.name)
        elif f.is_dir():
            shutil.copytree(f, DOCS / "assets" / f.name)
    og_image()

    global L, B
    total = 0
    for idioma in ("es", "en"):
        L, B = idioma, (A + "/en" if idioma == "en" else A)
        paginas = {"index.html": pag_inicio(), "carta/index.html": pag_carta(), "noches/index.html": pag_noches(),
                   "reservar/index.html": pag_reservar(), "eventos/index.html": pag_eventos(), "404.html": pag_404(),
                   "regalo/index.html": pag_regalo(), "regalo/gracias/index.html": pag_regalo_gracias(),
                   "regalo/tarjeta/index.html": pag_regalo_tarjeta(), "regalo/canje/index.html": pag_regalo_canje(),
                   "club/index.html": pag_club(), "privacidad/index.html": pag_privacidad(),
                   "producciones/index.html": pag_producciones(), "dj/index.html": pag_dj(), "club/sello/index.html": pag_sello(),
               "quiz/index.html": pag_quiz(), "invitacion/index.html": pag_invitacion()}
        for p_ in SEO["paginas"]:
            paginas[f"{p_['slug']}/index.html"] = pag_seo(p_)
        paginas["boletos/gracias/index.html"] = pag_boletos_gracias()
        paginas["boletos/puerta/index.html"] = pag_boletos_puerta()
        for s_ in shows_publicos():
            paginas[f"boletos/{s_['slug']}/index.html"] = pag_boleto(s_)
        if idioma == "en":
            paginas.pop("regalo/canje/index.html")     # la barra trabaja en español
            paginas.pop("club/sello/index.html")
            paginas.pop("boletos/puerta/index.html")
        for ruta, contenido in paginas.items():
            destino = DOCS / ("en/" if idioma == "en" else "") / ruta
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(contenido, encoding="utf-8")
            total += 1
    L, B = "es", A
    paginas = {"total": total}

    # ligas cortas por canal: /ig, /qr, /google... -> destino con ?de=<canal>
    canales = json.loads((CONT / "canales.json").read_text(encoding="utf-8"))
    for clave, c in canales.items():
        if clave.startswith("_"):
            continue
        destino = c["destino"] if c["destino"].startswith("http") else f"{B}{c['destino']}?de={clave}"
        (DOCS / clave).mkdir(parents=True, exist_ok=True)
        (DOCS / clave / "index.html").write_text(
            f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>ROSSO</title>'
            f'<meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url={destino}">'
            f'<script>location.replace("{destino}")</script></head>'
            f'<body style="background:#28000F;color:#E6E6E6;font-family:sans-serif;padding:2rem">'
            f'<a href="{destino}" style="color:#E6E6E6">Entrar a ROSSO</a></body></html>', encoding="utf-8")

    (DOCS / "invitacion" / "rosso-1-dic.ics").write_bytes(inv_ics().encode("utf-8"))
    (DOCS / "carta.json").write_text(json.dumps(CARTA, ensure_ascii=False), encoding="utf-8")
    (DOCS / ".nojekyll").write_text("")
    (DOCS / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n")
    urls = ["/", "/carta/", "/noches/", "/reservar/", "/eventos/", "/producciones/", "/club/", "/privacidad/", "/quiz/"] + [f"/{p_['slug']}/" for p_ in SEO["paginas"]] + (["/regalo/"] if SITE.get("regalo_activo") else []) + [f"/boletos/{s_['slug']}/" for s_ in shows_anunciados()]
    urls = urls + ["/en" + u for u in urls]
    (DOCS / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{URL}{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    if SITE.get("cname"):
        (DOCS / "CNAME").write_text(SITE["dominio"] + "\n")
    print(f"docs/ generado: {paginas['total']} páginas (es+en), base='{A}', api='{SITE['api'] or '(sin API, sólo snapshot)'}'")


if __name__ == "__main__":
    main()
