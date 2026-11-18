# Hoja de captura · Anuncios de Instagram para ROSSO

## Corte al martes 17 de noviembre (datos de Meta, 6 oct al 17 nov)

Hoy no corre nada: Quiz pausada desde el 30 de octubre; Noche fuerte y CARLA terminaron el 15 de noviembre.

| Campaña | Gasto | Visitas al sitio | Costo por visita | Alcance |
|---|---|---|---|---|
| Quiz (6 al 30 oct) | $2,427.10 | 2,027 | $1.20 | 62,392 |
| Noche fuerte 7-10 oct | $748.16 | 507 | $1.48 | 23,243 |
| Noche fuerte 22-24 oct | $748.31 | 515 | $1.45 | 27,052 |
| Noche fuerte 4-7 nov | $748.92 | 713 | $1.05 | 27,994 |
| CARLA base (30 oct al 15 nov) | $3,669.72 | 2,517 | $1.46 | 98,078 |
| CARLA retorno (3 al 15 nov) | $742.60 | 457 | $1.62 | 11,154 |
| **Total** | **$9,084.81** | **6,736** | **$1.35** | |

- CARLA: $4,412.32 en anuncios y 13 boletos vendidos ($8,450). El show se canceló el 15 de noviembre por la mañana (vuelo cancelado) y los boletos se devuelven. La campaña no se pausó ese día: gastó $247.23 el domingo 15 (base $199.85, retorno $47.38) antes de terminar sola a las 7:27 pm.
- Al 3 de noviembre iban 6 boletos con $530 gastados; los $3,882 siguientes (subida a $250 + retorno) coincidieron con 7 boletos más.
- Meta sigue sin atribuir reservaciones ni contactos a ningún anuncio.
- Agenda de la API vacía el 17 de noviembre: sin DJs cargados no se puede generar la imagen semanal de Noche fuerte.

## Renovación de Noche fuerte del 18 de noviembre (publicada)

- Conjunto "Base 25-40 radio 5 km mie-sab 16-21h (18 nov - 29 nov)": $750 del 17 al 29 de noviembre, mismo público y horario (miércoles a sábado de 4 a 9 pm), Instagram historias y reels.
- Anuncio "Noche fuerte - semana 18-21 nov": SAUANI, EL ASA, MINT CONDITION y 13 SOULS, con `plan/anuncios/noche-fuerte-semana-2026-11-18.jpg`, liga `/noches/?de=noche`, botón "Book now". Publicado el miércoles 18 de noviembre.
- Ojo al terminar el asistente de medios: Meta dejó la imagen de la semana anterior como "Related media" y Reels la seguía mostrando. Hay que borrarla (botón "delete" de esa sección) antes de publicar y revisar que las dos vistas previas traigan la imagen nueva.
- Fechas de la agenda: el equipo las escribió como "18-11" (fecha real con formato dd-mm) y la API no las leía, así que la página de noches salía sin DJs. Se arregló copiando el formato de las filas anteriores con la brocha de formato. La imagen se generó con `NOCHE_FUERTE_AGENDA=archivo.json python herramientas/imagen_noche_fuerte.py`, que salta la API.
- El lunes 23 toca cambiar imagen y texto para la semana del 25 al 28 (el conjunto sigue hasta el 29).

## Estado al martes 3 de noviembre

- **CARLA**: en 4 días, 441 visitas a la página de boletos a $1.20 ($530). Boletos vendidos: 6 de 60 (1 en la sesión de 7 pm, 5 en la de 9). Para empujar la venta: conjunto base subido de $150 a $250 diarios; conjunto nuevo "CARLA · Retorno · visitó el sitio 30d + IG 365d · hasta 15 nov" a $60 diarios con el público guardado "ROSSO · Retorno" (públicos personalizados "ROSSO visitantes web 30 dias" + "ROSSO · Interactuó en Instagram 365 días", México, 21+; 1,200 a 1,400 personas). Total $310 diarios hasta el 15 de noviembre. Mismo anuncio (post carrusel) en los dos conjuntos.
- **Noche fuerte**: renovada el 3 de noviembre: conjunto "Base 25-40 radio 5 km mie-sab 16-21h (4 nov - 15 nov)", $750 del 3 al 15 de noviembre, anuncio "Noche fuerte - semana 4-7 nov" (TOLEDO, BARRETO, MUSICA PARA ADULTOS, SIESTA RECORDS) con `plan/anuncios/noche-fuerte-semana-2026-11-04.jpg`. Resumen del lunes 2: canal "noche" 400 visitas → 1 mesa; canal "carla" 407 visitas (el resumen no cuenta boletos); quiz 392 visitas, 16 iniciados, 11 terminados.
- **Cómo subir la imagen sin el explorador de Windows** (Meta no deja automatizar el selector): desde la extensión de Claude en Chrome, inyectar un `<input type=file>` en la página, cargarle el archivo con file_upload, y antes de pulsar "Upload" sobreescribir `HTMLInputElement.prototype.click` para que el input de Meta reciba esos files y dispare `change`. Funcionó el 3 de noviembre.
- **Quiz**: pausada desde el 30 de octubre.

## Estado al viernes 30 de octubre

- **Quiz**: pausada el 30 de octubre (en 30 días: 1,980 visitas a $1.20, $2,368, sin reservaciones atribuibles). Su presupuesto pasa a CARLA.
- **Noche fuerte**: activa con la renovación del 22 oct al 3 nov (853 visitas a $1.50 en 30 días). Renovar el lunes 2 de noviembre.
- **CARLA 15 nov** (publicada el 30 de octubre, Meta la revisa): campaña "ROSSO · CARLA 15 nov · Trafico", conjunto "CARLA · Base 25-40 Roma-Condesa · hasta 15 nov" ($150 diarios del 30 oct a las 7:27 pm al 15 nov a las 7:27 pm, público ROSSO, Instagram feed + perfil + historias + reels), anuncio "CARLA 15 nov - post IG" con el post carrusel del 28 de octubre, botón "Buy tickets" y liga `https://rossospeakeasy.com/boletos/carla/?de=carla` (canal propio "carla").

## Estado al martes 6 de octubre

- **Quiz**: campaña, conjunto y anuncio ya publicados con la foto de la cortina. Meta la tiene "en revisión"; en cuanto apruebe, corre sola con $100 diarios.
- **Noche fuerte**: campaña, conjunto y anuncio completos en borrador (radio 5 km, miércoles a sábado de 4 a 9 pm, $750 del 6 al 18 de octubre, imagen semanal, texto y botón "Reservar"). Solo falta "Revisar y publicar" (3 borradores).
- **Quiz, cambios del 22 de octubre en el sitio** (commit bf43168 en main): el quiz bajó de cinco a tres preguntas (Vista, Oído, Gusto), hay un botón "Reservar mesa" fijo durante todo el quiz y se mide "quiz_inicio" (contestó la primera pregunta). La API se redesplegó el 22 de octubre a las 12:15 y ya cuenta ese evento; el resumen del lunes traerá "quiz iniciados". (Hay una fila de prueba con canal "prueba" de ese día; ignorarla.) El anuncio Quiz ya se publicó con el texto nuevo ("Tres preguntas..."); la imagen `quiz-cortina-1080x1920.jpg` regenerada dice "tres preguntas" por si se quiere reemplazar la del anuncio.
- **Públicos**: existe "ROSSO" (base), "ROSSO 5 km - copy" y "ROSSO visitantes web 30 dias". Faltan "Interactuó en Instagram 90 días" y "Equipo" (exclusión); no estorban para encender.

Para pegar valor por valor en el Administrador de anuncios (business.facebook.com). Sigue el orden: públicos primero, campañas después. Todo queda en **borrador**; tú publicas al final.

Antes de empezar, confirma en Configuración › Cuentas:

- [ ] Página de Facebook de ROSSO existe
- [ ] Instagram @rosso.speakeasy conectado al portafolio
- [ ] Cuenta publicitaria en MXN, zona horaria Ciudad de México
- [ ] Método de pago cargado
- [ ] Píxel "ROSSO web" (1111695471183815) aparece con eventos recientes: PageView, ViewContent, Schedule, Contact, Lead, CompleteRegistration. Ya está instalado en el sitio desde el 17 de septiembre.

---

## Corte del jueves 22 de octubre (datos de Meta, 6 al 21 de octubre)

| Campaña | Estado | Visitas al sitio | Costo por visita | Gasto | Impresiones | Alcance |
|---|---|---|---|---|---|---|
| Quiz | Activa | 1,310 | $1.20 | $1,571 | 77,097 | 42,484 |
| Noche fuerte | Terminó el 18 oct | 507 | $1.48 | $748 | 33,850 | 23,243 |

- Criterio 1 (costo por visita ≤ $6): las dos pasan de sobra.
- Criterio 2 (10 de cada 100 buscan mesa): **no pasa**. Resumen de Telegram de la semana: canal ads 1,183 visitas → 6 buscaron mesa (0.5 de cada 100). Los demás canales: directo 28 de cada 100, ig 47, google 31. Meta tampoco atribuye Schedule ni Contact a los anuncios aunque el píxel los registra (478 Schedule y 43 Contact en cuatro semanas). Los dos anuncios compartían el canal "ads"; desde el 22 de octubre Noche fuerte usa `?de=noche` para medirlos por separado.
- Los eventos diarios del píxel pasaron de ~120 a ~270 desde que arrancaron los anuncios.
- Renovación del 22 de octubre: conjunto duplicado "Base 25-40 radio 5 km mie-sab 16-21h (22 oct - 31 oct)", $750 del 22 oct al 3 nov, mismo horario y público; anuncio "Noche fuerte - semana 22-24 oct" (JIMENO, PABLO MIYA, UNEG) con imagen `plan/anuncios/noche-fuerte-semana-2026-10-22.jpg`. Publicada el 22 de octubre por la tarde; Meta la revisa.

---

## Paso 3 · Públicos

Administrador de anuncios › Públicos › Crear público.

### 3a · Público guardado "ROSSO · Base"

| Campo | Valor |
|---|---|
| Nombre | ROSSO · Base |
| Ubicación | Personas que viven en este lugar o estuvieron hace poco |
| Lugares | Roma Norte, Roma Sur, Condesa, Hipódromo Condesa, Juárez, Cuauhtémoc, Escandón, Nápoles, Del Valle (todas en Ciudad de México). Si Meta no encuentra una colonia, usa un pin con radio de 2 km sobre ella. |
| Edad | 25 a 40 |
| Género | Todos |
| Intereses (segmentación detallada) | Coctelería, Cócteles, Bares, Vida nocturna, Música electrónica, Música disco, Discos de vinilo, Mixología |
| Idiomas | Dejar vacío |
| Tamaño estimado | Entre 150 mil y 400 mil. Si sale fuera de ese rango, quita o agrega intereses hasta entrar. |

### 3b · Público personalizado "ROSSO · Visitó el sitio 30 días"

| Campo | Valor |
|---|---|
| Fuente | Sitio web |
| Píxel | ROSSO web |
| Evento | Todos los visitantes del sitio web |
| Periodo | 30 días |
| Nombre | ROSSO · Visitó el sitio 30 días |

### 3c · Público personalizado "ROSSO · Interactuó en Instagram 90 días"

| Campo | Valor |
|---|---|
| Fuente | Cuenta de Instagram |
| Cuenta | @rosso.speakeasy |
| Evento | Todas las personas que interactuaron con esta cuenta profesional |
| Periodo | 90 días |
| Nombre | ROSSO · Interactuó en Instagram 90 días |

### 3d · Público personalizado "ROSSO · Equipo" (exclusión)

| Campo | Valor |
|---|---|
| Fuente | Lista de clientes |
| Archivo | Un CSV con una columna `email` y otra `phone` del equipo (tú, Doris, barra, DJs de casa). Prepáralo en tu computadora; no va al repo. |
| Nombre | ROSSO · Equipo |

Los públicos 3b y 3c se llenan solos con el tiempo. No esperes a que tengan gente para seguir.

---

## Paso 4 · Campaña "Quiz"

Administrador de anuncios › Crear › Configuración manual.

### Nivel campaña

| Campo | Valor |
|---|---|
| Nombre | ROSSO · Quiz |
| Objetivo | Tráfico |
| Categoría de anuncio especial | Ninguna |
| Presupuesto Advantage | Apagado (el presupuesto va en el conjunto) |

### Nivel conjunto de anuncios

| Campo | Valor |
|---|---|
| Nombre | Quiz · Base · Historias y reels |
| Conversión / destino | Sitio web |
| Optimización de la entrega | Visitas a la página de destino |
| Presupuesto | $100.00 MXN diarios |
| Programación | Continua, inicio el lunes que decidas encender |
| Público | Usar público guardado **ROSSO · Base** |
| Excluir | **ROSSO · Equipo** |
| Ubicaciones | Manual. Solo **Instagram**: Historias de Instagram y Reels de Instagram. Desmarcar Facebook, Messenger y Audience Network. |

### Nivel anuncio

| Campo | Valor |
|---|---|
| Nombre | Quiz · Cortina · Imagen 9:16 |
| Identidad | Página de Facebook ROSSO, cuenta de Instagram @rosso.speakeasy |
| Formato | Una sola imagen |
| Pieza | Foto de la cortina con el texto ya puesto: `plan/anuncios/quiz-cortina-1080x1920.jpg` (1080x1920, 9:16). Subirla tal cual, sin recortar ni dejar que Meta la ajuste a 1:1. |
| Texto en la imagen (ya viene) | ¿Qué cóctel eres? Cinco preguntas. Un trago con tu nombre. rossospeakeasy.com/ads |
| Texto principal | Cinco preguntas. Un trago con tu nombre. Descubre qué cóctel eres. |
| Sitio web (URL) | https://rossospeakeasy.com/ads |
| Mostrar enlace | rossospeakeasy.com |
| Llamada a la acción | Más información |
| Seguimiento | Píxel ROSSO web encendido; sin parámetros de URL (la liga /ads ya marca el canal). |

---

## Paso 5 · Campaña "Noche fuerte"

### Nivel campaña

| Campo | Valor |
|---|---|
| Nombre | ROSSO · Noche fuerte |
| Objetivo | Tráfico |
| Presupuesto Advantage | Apagado |

### Nivel conjunto de anuncios

| Campo | Valor |
|---|---|
| Nombre | Noche fuerte · 5 km · Mié-Sáb tarde |
| Conversión / destino | Sitio web |
| Optimización de la entrega | Visitas a la página de destino |
| Presupuesto | Total por tiempo: $375.00 MXN por semana. Si Meta solo permite presupuesto total por periodo, pon $750 para dos semanas y fecha de fin a los 14 días. |
| Programación de anuncios | Activar "Publicar anuncios según un calendario". Marcar **miércoles, jueves, viernes y sábado de 16:00 a 21:00**, hora de la cuenta. |
| Público | **ROSSO · Base**, cambiando la ubicación a: pin en Puebla 329, Roma Norte, Ciudad de México, radio **5 km**. Mantener edad e intereses. |
| Excluir | **ROSSO · Equipo** |
| Ubicaciones | Manual. Solo Instagram: Historias y Reels. |

### Nivel anuncio (uno por semana, se renueva cada lunes)

Un solo anuncio con las noches de la semana (miércoles a sábado). Si fuera un anuncio por noche en el mismo conjunto, Meta mostraría el del jueves también el sábado; separarlos en conjuntos repartiría el presupuesto en pedazos muy chicos y no aprendería nada.

| Campo | Valor |
|---|---|
| Nombre | Noche fuerte · semana del [fecha del miércoles] |
| Formato | Una sola imagen |
| Pieza | `plan/anuncios/noche-fuerte-semana-AAAA-MM-DD.jpg` (1080x1920). Se genera cada lunes con `python herramientas/imagen_noche_fuerte.py` (lee la agenda de la API: miércoles a sábado con DJ, género y hora). |
| Texto principal | Miércoles [DJ], jueves [DJ], viernes [DJ] y sábado [DJ] en ROSSO. Puebla 329, Roma Norte. Reserva tu mesa. |
| Sitio web (URL) | `https://rossospeakeasy.com/noches/?de=noche` (canal propio; Quiz se queda con `ads`) |
| Llamada a la acción | Reservar |

Alternativa por noche, si algún día se quiere empujar a un solo DJ: imagen `plan/anuncios/noche-fuerte-AAAA-MM-DD-slug.jpg` y liga `https://rossospeakeasy.com/dj/?n=SLUG&de=ads` (el parámetro de la página del DJ es `n`, no `dj`).

Cada lunes, al salir la agenda: cambiar la imagen y el texto del anuncio por los de la nueva semana (o duplicarlo y apagar el anterior).

---

## Paso 6 · Revisión y encendido

- [ ] Todo en borrador. Revisar juntos: públicos, presupuestos, ubicaciones solo Instagram, ligas correctas.
- [ ] Publicar. Meta aprueba en 2 a 24 horas.
- [ ] Al día siguiente, confirmar en Administrador de eventos que llegan visitas con `de=ads`.

## Paso 7 · Corte a dos semanas

El resumen del lunes trae el canal "ads". Cada campaña sigue solo si cumple las dos:

| Medida | Sigue si |
|---|---|
| Costo por visita al sitio | $6 o menos |
| De cada 100 visitas, cuántas buscan mesa | 10 o más |

Si una no pasa, se apaga y su presupuesto va a la otra.

## Calendario recorrido (arranque semana del 6 de octubre)

| Fecha | Qué |
|---|---|
| Martes 6 oct | Quiz publicada (en revisión). Noche fuerte en borrador; falta imagen, texto y botón. |
| Miércoles 7 oct | Primera noche con anuncio: OZZO. Jueves ALEJAINA, viernes HARFUSH, sábado RO LAUTREC. |
| Lunes 12 oct | Correr `herramientas/imagen_noche_fuerte.py`, subir la imagen nueva al anuncio de Noche fuerte y cambiar el texto. Confirmar en Administrador de eventos que llegan visitas con `de=ads`. |
| Lunes 19 oct | Corte a dos semanas (paso 7). |
| Semana del 26 oct | Segunda ola si pasó el corte: campaña en inglés ($1,000/mes, liga /en/speakeasy-roma-norte, texto "A speakeasy behind a kitchen.") y retorno ($500/mes, público "Visitó el sitio 30 días" excluyendo quien ya buscó mesa, texto "Tu mesa te espera", liga /reservar/). |
