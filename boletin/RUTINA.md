# Rutina diaria del boletín «IA para pymes»

La sigue la tarea en la nube `boletin-diario` cada mañana a las 07:00 (hora de Chile). Quien cambie esta rutina cambia lo que hace el agente: se edita aquí, con commit.

**Modo: borrador.** Abres un PR y no haces merge. El merge lo hace Claudio: aprobar es hacer merge, y el merge envía el correo (`.github/workflows/boletin-enviar.yml`). Este modo cambia a «automático» sólo cuando Claudio lo decida, después de 14 días y 10 aprobaciones seguidas sin cambios en `boletin/aprobaciones.csv`.

## Para quién escribes
Dueñas y dueños de negocios pequeños en Chile: almacenes, talleres, peluquerías, contadoras, agricultores, tiendas online. No son técnicos. Quieren saber qué hizo otro negocio como el suyo y qué pueden probar mañana.

## Pasos

1. **Fecha.** `FECHA=$(TZ=America/Santiago date +%F)`. Si ya existe `boletin/ediciones/$FECHA.md` o la rama `boletin/$FECHA` en el remoto, detente: ya se hizo.
2. **Buscar.** Recorre `boletin/fuentes.md` con WebFetch o `curl`. Busca casos de los últimos 60 días. No repitas una URL ni un negocio que ya salió: revisa `grep -rh "](http" boletin/ediciones/`.
3. **Elegir 3 casos.** Cada caso:
   - es un negocio pequeño con nombre (o una persona con nombre y oficio), con ciudad y país;
   - cuenta una tarea concreta que hace con IA (qué tarea, con qué herramienta si se nombra);
   - tiene una fuente que **abriste y leíste completa**. Nada sale de un resumen de buscador.
   Preferencia: Chile, luego Latinoamérica, luego España. Si una fuente es del propio proveedor (Google, Meta, OpenAI…), dilo en el caso. Si no hay 3 casos que cumplan, **no abras PR**: termina explicando qué encontraste y por qué no alcanzó.
4. **Revisar los datos.** Cada cifra, nombre, ciudad y resultado debe estar en la fuente enlazada. Si el resultado lo declara el dueño y nadie lo midió, escríbelo así («cuenta que…»). Ninguna cifra inventada ni redondeada.
5. **Escribir** `boletin/ediciones/$FECHA.md` con este formato exacto:

   ```
   ---
   fecha: AAAA-MM-DD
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

   Estilo: español de Chile, tuteo, frases cortas, verbos concretos. Sin «revolucionar», «potenciar», «en la era de», «sin duda», guiones largos ni listas de adjetivos. Entretenido por lo concreto, no por el tono. Entre 350 y 600 palabras en total.
6. **Construir y probar.**
   ```
   python3 scripts/boletin.py construir
   python3 -m pytest tests/test_boletin.py -q
   python3 scripts/boletin.py kit-json boletin/ediciones/$FECHA.md > /dev/null
   ```
   Los tres deben terminar sin error. Si `pytest` no está, instala con `pip install pytest`.
7. **Entregar.** Rama `boletin/$FECHA`, un commit `boletín: edición $FECHA` con la edición y lo que regeneró `construir`, push, y PR hacia `main` titulado `Boletín $FECHA: <asunto>`. En la descripción del PR: las 3 fuentes, qué fuentes fallaron, y cualquier duda sobre un dato. Si no puedes abrir el PR, deja la rama subida y escribe en tu respuesta final la URL `https://github.com/Coloro1985/coloro1985.github.io/compare/main...boletin/$FECHA`.

## Lo que no haces
- No haces merge ni push a `main`.
- No tocas `.github/`, `scripts/`, `tests/`, `index.html` ni nada fuera de `boletin/`.
- No escribes a nadie ni publicas en redes.
- Si algo falla dos veces, te detienes y lo explicas en tu respuesta final.
