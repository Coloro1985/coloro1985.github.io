# Rutina diaria del boletín «IA para pymes»

La sigue la tarea en la nube `boletin-diario` los lunes, miércoles y viernes a las 07:00 (hora de Chile). Quien cambie esta rutina cambia lo que hace el agente: se edita aquí, con commit.

**Modo: automático** (decisión de Claudio, 2026-12-30). Tú escribes y entregas la rama. A las 08:30 otro agente la revisa (`boletin/REVISION.md`) y `.github/workflows/publicar.yml` corre `scripts/control.py`: si todo pasa, la publica en el sitio. Nadie más la mira antes, así que un dato dudoso se deja fuera. No se envían correos. Si existe el archivo `boletin/PAUSA`, detente sin hacer nada.

## Para quién escribes
Dueñas y dueños de negocios pequeños en Chile: almacenes, talleres, peluquerías, contadoras, agricultores, tiendas online. No son técnicos. Quieren saber qué hizo otro negocio como el suyo y qué pueden probar mañana.

## Pasos

1. **Fecha.** `FECHA=$(TZ=America/Santiago date +%F)`. Si ya existe `boletin/ediciones/$FECHA.md` o la rama `boletin/$FECHA` en el remoto, detente: ya se hizo.
2. **Buscar.** Recorre `boletin/fuentes.md` con WebFetch o `curl`. Busca casos de los últimos 12 meses; prefiere los más recientes. No repitas una URL ni un negocio que ya salió: revisa `grep -rhE "^negocios:|\]\(http" boletin/ediciones/`.
   - Los enlaces de Google Noticias (`news.google.com/rss/articles/…`) **no se abren**: son una página intermedia. Usa el RSS sólo para sacar título y medio, y encuentra el artículo original con **WebSearch** (`"<título>" <medio>`). Abre la URL del medio con WebFetch.
   - Las portadas muestran pocas notas. Además de `fuentes.md`, busca con WebSearch frases como `pyme chilena inteligencia artificial`, `emprendedora usa IA`, `negocio familiar ChatGPT`, `almacén inteligencia artificial Chile`, y las mismas con «España» o «México».
   - Cuando un titular promete un caso (una pyme con resultado), persíguelo: busca el titular exacto y el nombre del negocio hasta dar con una página que puedas leer.
   - Revisa al menos 12 candidatos antes de concluir que no hay 3 casos.
3. **Elegir 3 casos.** Cada caso:
   - es un negocio pequeño con nombre (o una persona con nombre y oficio), con ciudad y país;
   - cuenta una tarea concreta que hace con IA (qué tarea, con qué herramienta si se nombra);
   - tiene una fuente que **abriste y leíste completa**. Nada sale de un resumen de buscador ni del resumen que entrega WebFetch: baja la página con `curl -sL` y lee el texto. Si `curl` no la abre (403, 405, pide sesión), **no sirve**: el control tampoco podrá abrirla y la edición no saldrá.
   Busca en todo el mundo. Preferencia: Chile, luego Latinoamérica, luego España, luego el resto del mundo. Un caso de fuera de la región entra como idea para copiar: di el país, explica qué podría hacer igual una pyme chilena y, si la fuente está en inglés u otro idioma, dilo junto al enlace («en inglés»). Para buscarlos usa también WebSearch en inglés (`small business uses AI`, `bakery ChatGPT orders`, `family shop AI inventory`). Si una fuente es del propio proveedor (Google, Meta, OpenAI…), dilo en el caso. Si no hay 3 casos que cumplan, **no abras PR**: termina explicando qué encontraste y por qué no alcanzó.
4. **Revisar los datos.** Cada cifra, nombre, ciudad y resultado debe estar en la fuente enlazada. Si el resultado lo declara el dueño y nadie lo midió, escríbelo así («cuenta que…»). Ninguna cifra inventada ni redondeada.
5. **Escribir** `boletin/ediciones/$FECHA.md` con este formato exacto:

   ```
   ---
   fecha: AAAA-MM-DD
   negocios: <negocio 1>; <negocio 2>; <negocio 3>   (en el orden de los casos, escritos igual que en la fuente y en tu texto)
   asunto: <una línea, sin clickbait, que nombre los tres negocios o lo que tienen en común>
   resumen: <una línea para la vista previa del correo>
   ---
   # <título; puede ser igual al asunto>

   <dos o tres frases de entrada: qué trae hoy y, si aplica, que los resultados los cuentan los dueños>

   ## 1. <título del caso>
   <qué negocio, dónde, qué hace con IA, qué resultado cuenta>. [Medio, mes y año](URL)

   **Qué harías tú:** <una acción concreta que un negocio pequeño puede probar esta semana>

   **Para profundizar:** [<nombre de la guía>](URL) — sólo si encontraste y abriste una guía o tutorial gratuito, en español si existe, de la herramienta o tarea del caso. Si no hay una buena, omite la línea.

   ## 2. …
   ## 3. …
   ```

   Cifras: escríbelas como en la fuente. No conviertas monedas ni calcules porcentajes: el control busca cada cifra en la página enlazada, también las del título, el asunto y el resumen. En «Qué harías tú» no nombres al negocio ni prometas cifras: sólo números chicos de lo que hay que hacer («10 minutos», «5 versiones»). La etiqueta del enlace termina en «mes de AAAA».

   Estilo: español de Chile, tuteo, frases cortas, verbos concretos. Sin «revolucionar», «potenciar», «en la era de», «sin duda», guiones largos ni listas de adjetivos. Entretenido por lo concreto, no por el tono. Entre 350 y 600 palabras en total.
6. **Construir y probar.**
   ```
   python3 scripts/control.py boletin boletin/ediciones/$FECHA.md --sin-revision
   python3 scripts/boletin.py construir
   python3 -m pytest tests/test_boletin.py -q
   python3 scripts/boletin.py kit-json boletin/ediciones/$FECHA.md > /dev/null
   ```
   Los cuatro deben terminar sin error. Si `control.py` marca algo, corrige el texto o cambia el caso; no toques el control. Si `pytest` no está, instala con `pip install pytest`.
7. **Entregar.** Rama `boletin/$FECHA` (si el push a esa rama es rechazado, usa la rama que te dio la sesión y dilo en el PR), un commit `boletín: edición $FECHA` **sólo con `boletin/ediciones/$FECHA.md`** (deshaz con `git stash` o no agregues lo que regeneró `construir`: lo vuelve a armar el publicador), push, y PR hacia `main` titulado `Boletín $FECHA: <asunto>`. En la descripción del PR: las 3 fuentes, qué fuentes fallaron, y cualquier duda sobre un dato. Si no puedes abrir el PR, deja la rama subida y escribe en tu respuesta final la URL `https://github.com/Coloro1985/coloro1985.github.io/compare/main...boletin/$FECHA`.

## Lo que no haces
- No haces merge ni push a `main`.
- No subes nada que no sea `boletin/ediciones/$FECHA.md`. Tampoco escribes la revisión: la hace otro agente.
- No escribes a nadie ni publicas en redes.
- Si algo falla dos veces, te detienes y lo explicas en tu respuesta final.
