# Informe semanal del boletín

Lo sigue la tarea en la nube `boletin-semanal` cada lunes a las 08:00 (hora de Chile), después de que `.github/workflows/boletin-metricas.yml` guarda `boletin/metricas.json` (07:15).

## Pasos

1. `git pull`. Lee `boletin/metricas.json`. Si `medido_utc` tiene más de 2 días, dilo arriba del informe: las métricas no se actualizaron.
2. **Aprobaciones (hasta el 2026-12-30).** Desde el 2026-12-30 las ediciones se publican solas: no agregues filas nuevas. Antes era: para cada edición de `boletin/ediciones/` que ya está en `main` y no aparece en `boletin/aprobaciones.csv`, agrega una fila `fecha_merge,edicion,cambios_del_dueno`. `cambios_del_dueno` es `si` cuando el merge trajo commits de alguien distinto del agente sobre ese archivo (`git log --format='%an %s' -- boletin/ediciones/<edicion>.md`), si no `no`.
3. **Escribe** `boletin/informes/AAAA-MM-DD.md` (fecha del lunes, hora de Chile) con:
   - suscriptores activos y bajas, y la diferencia con el informe anterior;
   - por cada edición de la semana: destinatarios, aperturas (%), clics (%) y bajas, tal como vienen en `metricas.json`;
   - plan de Kit y si sigue en prueba;
   - publicación automática de los últimos 7 días: qué ediciones (lun, mié, vie) y qué artículo (jue) salieron, según `boletin/ediciones/` y `articulos/textos/` en `main`, y cuáles faltaron. De las que faltaron, copia el motivo del comentario del PR si lo puedes leer; si no, di que no lo sabes;
   - **una** mejora concreta para la próxima semana, con el dato que la justifica (por ejemplo, el caso con más clics). Una sola.
   - Cada número sale de `metricas.json` o de `aprobaciones.csv`. Nada estimado.
4. Rama `boletin/informe-AAAA-MM-DD`, commit con `aprobaciones.csv` y el informe, push y PR hacia `main` titulado `Informe semanal AAAA-MM-DD`. Si no puedes abrir el PR, deja la rama y escribe la URL de comparación en tu respuesta final.

No haces merge, no tocas nada fuera de `boletin/` y no cambias `RUTINA.md`: la mejora se propone, no se aplica.
