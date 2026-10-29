# -*- coding: utf-8 -*-
"""Lee el mensaje libre del cliente y saca lo que el formulario no captura.

EL PROBLEMA QUE RESUELVE

De 38 solicitudes entre el 3-sep y el 26-oct-2026, 25 traian mensaje escrito y
el bot no leia ninguno: cotizaba con los campos del formulario y pegaba el
texto crudo al final del aviso de Telegram. Cinco cotizaciones salieron
diciendo algo distinto de lo que el cliente habia pedido:

  · un horario escrito en el mensaje se cotizo con otra hora de inicio
  · un numero de invitados escrito con letra se cotizo con el del
    formulario, diez veces mayor
  · un mensaje que decia que la fecha todavia no estaba definida se cotizo
    con un dia concreto y vigencia de 10 dias
  · un tope de presupuesto se contesto con una cifra un orden de magnitud
    arriba
  · una peticion de otro producto recibio la cotizacion del producto que
    traia marcado el formulario

Ninguna de esas se detecta con los campos del formulario: las cinco estaban
escritas con letra en el mensaje.

COMO FUNCIONA

Detectores deterministas (regex, sin modelo de lenguaje: no inventa y se puede
probar contra los 38 mensajes reales). Cada senal trae nivel, la cita textual
que la disparo y una nota para Pablo:

  ROJO   el documento dice algo distinto de lo que pidio el cliente, o el
         precio se calculo sobre un dato falso -> NO MANDAR y sin borrador
         de correo listo para reenviar
  AMBAR  el cliente pidio algo que el documento no menciona -> se avisa, y
         cuando ROSSO tiene una respuesta verdadera, entra al PDF
  GRIS   es una prueba del formulario

Lo que NO hace: cambiar el precio por su cuenta. Un numero mal leido cotizado
en automatico es peor que un numero obviamente pendiente.
"""
import re

ROJO, AMBAR, GRIS = "rojo", "ambar", "gris"
MAX_CITA = 90


# --------------------------------------------------------------- utilidades
def _frase(texto, ini, fin):
    """La frase que contiene el match, recortada a MAX_CITA caracteres."""
    izq = max((texto.rfind(c, 0, ini) for c in ".;!?\n"), default=-1)
    der = min((p for p in (texto.find(c, fin) for c in ".;!?\n") if p != -1),
              default=len(texto))
    cita = texto[izq + 1:der].strip(" *-–\t")
    if len(cita) > MAX_CITA:
        corte = max(0, (ini - izq - 1) - MAX_CITA // 3)
        cita = ("…" if corte else "") + cita[corte:corte + MAX_CITA].strip() + "…"
    return cita


def _busca(patron, texto):
    """(cita, match) del primer acierto, o (None, None)."""
    m = re.search(patron, texto, re.I)
    return (_frase(texto, m.start(), m.end()), m) if m else (None, None)


def _h24(h, minutos, ampm, noche=True):
    """Hora a reloj de 24. Un «8:00» pelado en un evento es de noche."""
    h, minutos = int(h), int(minutos or 0)
    if ampm:
        pm = ampm.lower().replace(".", "").startswith("p")
        h = (h % 12) + (12 if pm else 0)
    elif h <= 12 and noche:
        h = h + 12 if h < 12 else 12
    return h + minutos / 60.0


HORA_SUELTA = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?", re.I)


def hora_campo(txt, noche=True):
    """La hora del formulario («8:00 pm», «19:00», «6:00pm») a reloj de 24."""
    m = HORA_SUELTA.search(str(txt or ""))
    return _h24(m.group(1), m.group(2), m.group(3), noche) if m else None


def _reloj(h):
    ent = int(h) % 24
    mins = int(round((h - int(h)) * 60))
    suf = "am" if ent < 12 else "pm"
    return f"{(ent % 12) or 12}:{mins:02d} {suf}"


# ----------------------------------------------------------------- patrones
PAX_RANGO = re.compile(
    r"(\d{1,3})\s*(?:a|y|to|-|–|—)\s*(\d{1,3})\s*"
    r"(?:personas|invitados|guests|pax|people|asistentes)", re.I)
PAX_SUELTO = re.compile(
    r"(\d{1,3})\s*(?:c-?suite\s+)?"
    r"(?:personas|invitados|guests|pax|people|asistentes|modelos)", re.I)
HORAS = re.compile(r"(\d{1,2}(?:[.,]\d{1,2})?)\s*(?:horas?|hrs?\.?|hours?)\b", re.I)
VENTANA = re.compile(
    r"(?:de|desde|from)\s+(?:las\s+)?(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?\s*"
    r"(?:a|hasta|to|al|–|—)\s+(?:las\s+)?"
    r"(?:(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?|(medianoche|midnight))", re.I)
MONEDA = re.compile(r"\$\s*(\d[\d,\. ]*\d|\d)", re.I)
# «presupuesto» sola ya es senal; «maximo» sola NO: casi siempre habla de
# personas («maximo 50 personas»), no de dinero.
PRESU_FUERTE = re.compile(r"presupuesto|budget", re.I)
PRESU_DEBIL = re.compile(r"\btope\b|no m[áa]s de|m[áa]ximo a pagar|m[áa]ximo de \$", re.I)

# clave -> (nivel, titulo, patron)
PATRONES = [
    ("sin_renta", ROJO, "No quiere pagar renta, sólo consumo",
     r"no se cobre renta|sin (?:cobro de )?renta|sin costo de renta|no pagar renta"
     r"|[úu]nicamente se pague el consumo|s[óo]lo (?:el )?consumo|solo (?:el )?consumo"
     r"|only (?:pay(?:ing)? )?(?:for )?consumption|no (?:rental|venue) fee"),

    # dos entradas con la misma clave: la especifica primero, para que la CITA
    # que lee Pablo sea la peticion concreta y no la presentacion del remitente
    ("otro_producto", ROJO, "No es lo que pidió el formulario",
     r"(?:alojar|hospedar|host(?:ear)?|presentar|albergar) (?:mi|el|un|my|the|a)\s*"
     r"(?:show|concierto|concert|set|tour|evento m[íi]o)"
     r"|mi show|my show|showcase|empezar mi tour|live set"),

    ("otro_producto", ROJO, "No es lo que pidió el formulario",
     r"artista de|tocando mis|en directo|soy (?:artista|m[úu]sic[oa]|dj)"),

    ("colaboracion", ROJO, "Propone colaboración o canje, no una compra",
     r"colaboraci[óo]n|canje|intercambio|patrocinio|sponsor\w*|a cambio de"
     r"|conservar[íi]an el \d+|se quedan con (?:el )?\d+|yo me encargar[íi]a de la convocatoria"),

    ("fecha_no_firme", ROJO, "La fecha no está firme",
     r"a[úu]n no (?:tenemos|hay|est[áa])\s*(?:la\s*)?fecha|no tenemos fecha"
     r"|fecha (?:por|sin) definir|fechas? (?:flexibles?|tentativas?)"
     r"|flexibles? (?:de|con|en) (?:la )?fecha|fechas entre|mirando a fechas"
     r"|cualquier (?:fecha|d[íi]a)|entre el \d{1,2}[^.]{0,40}?y (?:el )?\d{1,2}"),

    ("barra_libre", AMBAR, "Pide barra libre",
     r"barra libre|open bar|barra abierta|todo incluido|all[- ]inclusive"),

    ("consumo_invitados", AMBAR, "Cada invitado paga su consumo",
     r"cada (?:quien|uno|invitado) (?:paga|cubre)|cada quien (?:su|lo suyo)"
     r"|cuentas separadas|separate (?:checks|tabs|bills)|consumo individual"
     r"|paga su (?:propio )?consumo"),

    ("anfitrion_paga", AMBAR, "El anfitrión cubre el consumo",
     r"(?:lo )?pago yo|puedo pagarlo|pagarlo yo|yo cubro|corre por mi cuenta"
     r"|(?:el )?consumo (?:lo )?(?:puedo|pago)"),

    ("sin_alimentos", AMBAR, "Sólo bebidas, sin alimentos",
     r"\bno alimentos\b|sin (?:alimentos|comida)|no (?:quiero|queremos|requerimos|"
     r"necesitamos|vamos a querer) (?:alimentos|comida)|s[óo]lo\w{0,3}\s?\w{0,8}\s?"
     r"(?:bebidas|c[óo]cteles|coteles)|solamente[^.]{0,20}(?:bebidas|c[óo]cteles|coteles)"
     r"|no food|drinks only"),

    ("comida_externa", AMBAR, "Quiere traer comida de fuera",
     r"llevar (?:nuestr\w+|mis|propi\w+)|traer (?:nuestr\w+|comida|alimentos|pastel|el pastel)"
     r"|bring (?:our|my) own|outside (?:food|catering)|descorche"),

    ("alimentos", AMBAR, "Pide alimentos",
     r"canap[ée]s?|alimentos|comida|men[úu]s?|\bfood\b|catering|botanas|snacks|\bcena\b"),

    ("cata", AMBAR, "Pide una cata o experiencia guiada",
     r"\bcatas?\b|tasting|maridaje|mixolog[íi]a|clase de c[óo]cteles|taller"
     r"|experiencia de (?:vino|mezcal|whisky|tequila)"),

    ("proyeccion", AMBAR, "Necesita pantallas o proyección",
     r"pantallas?|proyect(?:or|ores|ar|ando)|proyecci[óo]n|screens?|projector"
     r"|presentaci[óo]n|\bdemo\b|\btv\b"),

    ("decoracion", AMBAR, "Quiere decorar o poner su marca",
     r"decoraci[óo]n|decorar|ambientaci[óo]n|branding|personalizar|flores|globos"),

    ("musica", AMBAR, "Trae DJ, música o quiere bailar",
     r"\bdj\b|tornamesas?|playlist|poner m[úu]sica|nuestra m[úu]sica|m[úu]sica propia"
     r"|banda en vivo|sonido propio|bailar"),

    ("montaje_previo", AMBAR, "Necesita entrar antes a montar",
     r"montaje|set[\s-]?up|load[\s-]?in|instalaci[óo]n previa|acceso previo"
     r"|desde la ma[ñn]ana|por la ma[ñn]ana|un d[íi]a antes|d[íi]a previo"),

    ("foto_video", AMBAR, "Va a grabar o fotografiar el evento",
     r"producci[óo]n de (?:foto|video)|foto y video|fot[óo]graf[oa]|videogr[áa]f[oa]"
     r"|creador[ae]? de contenido|content creator"),

    ("canal", AMBAR, "Pidió que lo contacten por otro canal",
     r"marcar por tel[ée]fono|por tel[ée]fono|ll[áa]m\w+|una llamada|call me|phone call"
     r"|por whats\w*|mensaje por whats|por wa\b"),

    ("urgente", AMBAR, "Lo pidió con urgencia",
     r"urgente|urgent\b|asap|cuanto antes|lo antes posible|hoy mismo|\bhoy\b|\btoday\b"
     r"|esta semana|this week|fecha pr[óo]xima"),

    # --- solo locacion
    ("marca_final", AMBAR, "El cliente final es una marca",
     r"campa[ñn]a|cliente final|la marca|\bbrand\b|comercial para|\bmodelos?\b"
     r"|cat[áa]logo|lookbook|para redes sociales"),

    ("uso_editorial", AMBAR, "Es editorial, no campaña de marca",
     r"editorial|revista|magazine|fotos? de autor"),

    ("proyecto_chico", AMBAR, "Proyecto chico o sin presupuesto",
     r"proyecto (?:nuevo|peque[ñn]o|independiente|personal)|algo (?:bastante )?"
     r"(?:peque[ñn]o|chico|sencillo)|bajo presupuesto|autogestiv\w+|independiente"
     r"|videoclip|cortometraje|tesis|estudiante|escolar|sin presupuesto"),

    ("prueba", GRIS, "Es una prueba del formulario",
     r"\bprueba\b|\btest\b|ignorar|ignore (?:this|esto)|disregard"),
]

# Senales que SOLO aplican a /produccion, y senales que solo aplican a /eventos
SOLO_LOCACION = {"marca_final", "uso_editorial", "proyecto_chico"}
SOLO_EVENTOS = {"barra_libre", "consumo_invitados", "anfitrion_paga", "sin_alimentos",
                "cata", "montaje_previo"}

# La respuesta entra al PDF SOLO donde ROSSO ya tiene una contestacion
# verdadera. Las demas senales se quedan en el aviso de Telegram: un parrafo
# inventado en el documento del cliente es peor que no decir nada.
RESPUESTAS = {
    "barra_libre": (
        "Nos preguntas por barra libre. Esta cotización no la incluye: trabaja con consumo "
        "mínimo a precio de carta, donde pagas lo que de verdad se consume. Barra libre sí "
        "es posible, acotando la selección de etiquetas; dinos y te la cotizamos sobre el "
        "número final de invitados.",
        "You asked about an open bar. This proposal does not include one: it works on a "
        "minimum spend at menu prices, so you pay for what is actually consumed. An open bar "
        "is possible with an agreed list of labels — tell us and we will quote it on your "
        "final guest count."),
    "sin_alimentos": (
        "Nos dices que sólo quieren bebidas. El consumo mínimo se cubre indistintamente con "
        "barra o cocina, así que se cumple igual sin pedir nada de comer: no hay un mínimo "
        "de alimentos aparte.",
        "You mentioned drinks only. The minimum spend is met with the bar or the kitchen "
        "interchangeably, so it is satisfied with drinks alone: there is no separate food "
        "minimum."),
    "alimentos": (
        "Sobre los alimentos: la cocina es la de Pavorosso, aquí al lado, y no la vendemos "
        "por paquete. Se pide de la carta y todo lo que ordenen se abona al consumo mínimo. "
        "Va la carta completa para que puedan armarlo con precios reales.",
        "On food: the kitchen is Pavorosso's, right next door, and we do not sell it as a "
        "package. You order from the menu and everything counts toward the minimum spend. "
        "The full menu is attached so you can plan with real prices."),
    # montaje_previo y proyeccion NO entran al PDF: las condiciones de la
    # exclusiva ya dan dos horas de montaje y ya dicen que pantalla o
    # proyeccion se cotizan aparte. Una vineta mas las contradeciria.
    "cata": (
        "Sobre la cata: es algo que estamos armando y todavía no es un producto con precio. "
        "Dinos qué destilado les interesa y lo consultamos con el equipo antes de cotizarlo.",
        "On the guided tasting: it is something we are still putting together and it is not "
        "yet a priced offering. Tell us which spirit interests you and we will check with the "
        "team before quoting it."),
}


# --------------------------------------------------------------- detectores
def _pax(texto, campo):
    """Numeros de personas escritos en el mensaje, contra el campo del formulario.

    Un desglose («8 Modelos 17 Personas de Crew» con el campo en 25) NO es una
    contradiccion: es la misma cifra explicada.
    """
    if not campo:
        return None
    rango = PAX_RANGO.search(texto)
    if rango:
        lo, hi = sorted((int(rango.group(1)), int(rango.group(2))))
        cita = _frase(texto, rango.start(), rango.end())
        if lo <= campo <= hi:
            return dict(clave="pax_rango", nivel=AMBAR, titulo="Dio un rango de invitados",
                        cita=cita, nota=(f"escribió de {lo} a {hi}; cotizamos {campo}. "
                                         f"El mínimo cambia si llegan {hi}"))
        return dict(clave="pax_distinto", nivel=ROJO, titulo="Las personas no cuadran",
                    cita=cita, nota=(f"escribió de {lo} a {hi}; el formulario dice {campo}, "
                                     f"que queda fuera del rango"))
    sueltos = [int(m.group(1)) for m in PAX_SUELTO.finditer(texto)]
    sueltos = [n for n in sueltos if 1 <= n <= 300]
    if not sueltos or campo in sueltos or sum(sueltos) == campo:
        return None
    m = PAX_SUELTO.search(texto)
    return dict(clave="pax_distinto", nivel=ROJO, titulo="Las personas no cuadran",
                cita=_frase(texto, m.start(), m.end()),
                nota=(f"escribió {' y '.join(str(n) for n in sueltos)}; "
                      f"el formulario dice {campo}"))


def _horas(texto, campo):
    if not campo:
        return None
    vistas = []
    for m in HORAS.finditer(texto):
        try:
            vistas.append((float(m.group(1).replace(",", ".")), m))
        except ValueError:
            pass
    vistas = [(h, m) for h, m in vistas if 0.5 <= h <= 14]
    if not vistas or any(abs(h - campo) < 0.25 for h, _ in vistas):
        return None
    h, m = vistas[0]
    return dict(clave="horas_distintas", nivel=ROJO, titulo="Las horas no cuadran",
                cita=_frase(texto, m.start(), m.end()),
                nota=f"escribió {h:g} h; cotizamos {campo} h")


def _ventana(texto, campo_hora, noche=True):
    m = VENTANA.search(texto)
    if not m:
        return None
    ini = _h24(m.group(1), m.group(2), m.group(3), noche)
    if m.group(7):
        fin = 24.0
    else:
        fin = _h24(m.group(4), m.group(5), m.group(6), noche)
        if fin <= ini:
            fin += 12 if fin + 12 > ini else 24
    campo = hora_campo(campo_hora, noche)
    cita = _frase(texto, m.start(), m.end())
    dur = fin - ini
    if campo is None or abs(campo - ini) < 0.25:
        return dict(clave="ventana", nivel=AMBAR, titulo="Escribió el horario completo",
                    cita=cita, nota=f"de {_reloj(ini)} a {_reloj(fin)} ({dur:g} h)")
    return dict(clave="ventana_distinta", nivel=ROJO, titulo="El horario no cuadra",
                cita=cita, nota=(f"escribió de {_reloj(ini)} a {_reloj(fin)}; "
                                 f"cotizamos desde {_reloj(campo)}"))


def _presupuesto(texto):
    m = PRESU_FUERTE.search(texto) or PRESU_DEBIL.search(texto)
    if not m:
        return None
    # la cifra tiene que venir CERCA de la palabra: un «$» al otro extremo del
    # mensaje habla de otra cosa y daria un tope falso
    dinero = MONEDA.search(texto, m.end(), m.end() + 140)
    if not dinero:
        if not PRESU_FUERTE.search(texto):
            return None
        return dict(clave="presupuesto", nivel=AMBAR, titulo="Habló de presupuesto",
                    cita=_frase(texto, m.start(), m.end()), nota="sin cifra")
    monto = int(re.sub(r"[^\d]", "", dinero.group(1)) or 0)
    return dict(clave="presupuesto", nivel=ROJO, titulo="Dijo su presupuesto",
                cita=_frase(texto, m.start(), dinero.end()),
                nota=f"tope de ${monto:,}")


# ------------------------------------------------------------------ fachada
def leer(mensaje, campos=None, origen="eventos"):
    """Lista de senales ordenadas: rojas primero.

    campos: personas/crew, horas, hora, barra — para cruzar contra el texto.
    origen: "eventos" o "locacion".
    """
    texto = re.sub(r"\s+", " ", str(mensaje or "")).strip()
    if not texto:
        return []
    campos = campos or {}
    fuera = SOLO_LOCACION if origen != "locacion" else SOLO_EVENTOS
    senales, claves = [], set()

    for clave, nivel, titulo, patron in PATRONES:
        if clave in fuera or clave in claves:
            continue
        cita, _ = _busca(patron, texto)
        if cita:
            senales.append(dict(clave=clave, nivel=nivel, titulo=titulo, cita=cita, nota=""))
            claves.add(clave)

    # una prueba del formulario no se analiza: solo se marca
    if "prueba" in claves:
        return [s for s in senales if s["clave"] == "prueba"]

    noche = origen != "locacion"
    for s in (_pax(texto, campos.get("personas") or campos.get("crew")),
              _horas(texto, campos.get("horas")),
              _ventana(texto, campos.get("hora"), noche),
              _presupuesto(texto)):
        if s:
            senales.append(s)
            claves.add(s["clave"])

    # quien paga: solo es senal cuando CONTRADICE al formulario
    barra = campos.get("barra")
    if barra == "anfitrion" and "consumo_invitados" in claves:
        for s in senales:
            if s["clave"] == "consumo_invitados":
                s.update(nivel=ROJO, titulo="Quién paga la barra no cuadra",
                         nota="escribió que cada invitado paga; cotizamos con el anfitrión "
                              "cubriendo el consumo, y así la liquidación del PDF está al revés")
    elif barra == "invitados" and "anfitrion_paga" in claves:
        for s in senales:
            if s["clave"] == "anfitrion_paga":
                s.update(nivel=ROJO, titulo="Quién paga la barra no cuadra",
                         nota="escribió que él cubre el consumo; cotizamos con cuentas separadas")
    senales = [s for s in senales
               if not (s["clave"] == "consumo_invitados" and barra == "invitados")
               and not (s["clave"] == "anfitrion_paga" and barra == "anfitrion")]
    claves = {s["clave"] for s in senales}

    # el que pide comida de fuera, o el que no quiere comida, ya dijo lo suyo
    if "sin_alimentos" in claves or "comida_externa" in claves:
        senales = [s for s in senales if s["clave"] != "alimentos"]

    orden = {ROJO: 0, AMBAR: 1, GRIS: 2}
    senales.sort(key=lambda s: orden[s["nivel"]])
    return senales


def freno(senales):
    """True si alguna senal roja: la cotizacion contradice lo que pidio."""
    return any(s["nivel"] == ROJO for s in senales)


def muta_crew(senales):
    """Un videoclip autogestivo con crew de 15 no es campana de marca."""
    claves = {s["clave"] for s in senales}
    return "proyecto_chico" in claves or ("uso_editorial" in claves and "marca_final" not in claves)


def bloque_telegram(senales, limite=8):
    """El bloque del aviso. La cita solo va en las rojas: lo demas es ruido."""
    if not senales:
        return ""
    icono = {ROJO: "🔴", AMBAR: "🟡", GRIS: "⚪"}
    lineas = [f"📝 <b>Lo que escribió</b> ({len(senales)})"]
    for s in senales[:limite]:
        nota = f" — {s['nota']}" if s["nota"] else ""
        cita = ""
        if s["nivel"] == ROJO and s["cita"]:
            seguro = (s["cita"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
            cita = f"\n   «{seguro}»"
        lineas.append(f"{icono[s['nivel']]} {s['titulo']}{nota}{cita}")
    if len(senales) > limite:
        lineas.append(f"   …y {len(senales) - limite} más")
    return "\n".join(lineas) + "\n\n"


def bloque_pdf(senales, es=True):
    """Bloque de vinetas para el documento, o None si no hay nada verdadero que decir."""
    items = [RESPUESTAS[s["clave"]][0 if es else 1]
             for s in senales if s["clave"] in RESPUESTAS]
    if not items:
        return None
    return {"tipo": "vinetas",
            "titulo": "Sobre lo que nos preguntaste" if es else "About what you asked",
            "items": items}
