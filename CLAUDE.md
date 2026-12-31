# Problemtype de GiD para OpenCourant

Contesta y documenta en español.

## Objetivo
Problemtype CustomLib (`.spd`) que lleve un modelo de GiD a OpenCourant (fork comunitario de
OpenRadioss, FEM explícito), lance el cálculo y cargue los resultados en el postproceso de GiD.
Alcance y fases: `docs/diseno.md`. Formato de entrada comprobado: `docs/formato_rad.md`.

## Estado (31-12-2026)
- `referencia/genera_tubo.py` escribe un caso que corre con 0 errores y 0 avisos (Linux y Windows).
- `tools/run_case.sh` (Linux) y `tools/run_case.py` (probado solo en Windows) encadenan Starter, Engine,
  anim_to_vtk y `tools/vtk2gid.py`.
- `tests/test_tubo.py` es la regresión. Ejecútalo antes y después de cambiar algo. En Windows la
  cadena termina bien pero los tres valores se salen del 2 % (igual con `latest-20261005` y `latest-20261011`: es
  la plataforma, no la versión). Ver `docs/fase0_windows.md`.
- `tests/test_gid_post.py` y `tests/test_gid_mixto.py` abren los `.post.*` en GiD sin ventana (18.2.0-IR).
- No hay todavía ningún código Tcl/XML del problemtype. No lo des por bueno hasta verlo funcionar en GiD.

## Entorno
- OpenCourant: descargar de https://github.com/OpenCourant/OpenCourant/releases
  (probado: tag `latest-20261005`, `OpenCourant_linux64.zip`). Variable `OC` = carpeta extraída.
- Fuente del solver (opcional): commit 540a60c72eb413598d2d21d13a218571688a958c.
- Windows: `OpenCourant_win64.zip`, tag `latest-20261011`. GiD de desarrollo: 18.2.0-IR; variable `GID` = su carpeta.
- `OC=/ruta/OpenCourant python3 tests/test_tubo.py [CARPETA]`, y después
  `GID=/ruta/GiD python tests/test_gid_post.py CARPETA`

## Reglas
- Antes de escribir una tarjeta nueva, lee su definición en `$OC/hm_cfg_files/config/CFG/radiossNNNN/`
  (vale el bloque FORMAT de la versión más reciente) y añade un caso que corra sin avisos.
- Campos de ancho fijo: enteros 10 columnas, reales 20.
- No copies modelos de `qa-tests/` al problemtype: sus cabeceras dicen CC BY-NC 4.0 (Siemens).
- No incluyas binarios ni ficheros de OpenCourant (AGPL v3) sin una decisión expresa.

## Referencias
- Manual de personalización de GiD (espacio GCM en gidsimulation.atlassian.net):
  "Writing the input file for calculation", "XML declaration file", "Transform file".
- "Writing the calculation files" (manual de usuario, espacio GUM, página 2385552636).
- Ejemplo CustomLib mínimo: https://github.com/jginternational/cmas2d-customlib (de 2017, sin licencia:
  solo como referencia).
