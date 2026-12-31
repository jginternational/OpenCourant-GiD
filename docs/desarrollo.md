# Desarrollo y pruebas

## Cómo funciona
1. GiD llama a `OpenCourant::AlEscribir` (`scripts/escritura.tcl`), que comprueba los datos y escribe los dos `.rad`. Si
   algo falla, avisa y cancela el cálculo.
2. `scripts/ejecucion.tcl` pasa al `.bat` el Python de GiD, la carpeta de OpenCourant, los hilos y el nombre del caso.
3. El `.bat` lanza `tools/run_case.py`: Starter, Engine, `anim_to_vtk` para cada paso y `tools/vtk2gid.py`.

En Windows el `.win.bat` lo interpreta GiD, no `cmd`: admite pocas construcciones (`%~1`, por ejemplo, no).

El formato de las tarjetas está en [formato_rad.md](formato_rad.md) y las decisiones, en [diseno.md](diseno.md) y
[fase1.md](fase1.md).

## Pruebas
Variables: `OC` = carpeta de OpenCourant; `GID` = carpeta de GiD. Basta Python 3 sin paquetes extra (probado con 3.11 y
3.12). Con la opción `CARPETA`, los ficheros del cálculo se conservan ahí.

| Prueba | Necesita | Comprueba |
|---|---|---|
| `tests/test_tubo.py [CARPETA]` | OC | la cadena completa con el tubo de `referencia/`, al 2 % de los valores de cada plataforma |
| `tests/test_tarjetas.py` | OC | `/SH3N` y `/ADMAS/1` |
| `tests/test_lanzador.py` | OC | `run_case.py` y, en Linux, `opencourant.unix.bat` con los argumentos que pasa GiD |
| `tests/test_gid_post.py CARPETA [CASO]` | GID | que GiD lee los resultados de `test_tubo.py` tal como están en los VTK |
| `tests/test_gid_mixto.py` | GID | mallas con varios tipos de elemento |
| `tests/test_problemtype_tubo.py [CARPETA]` | GID, OC | el tubo montado en GiD da los valores de `test_tubo.py` |
| `tests/test_problemtype_guia.py [CARPETA]` | GID, OC | el ejemplo de [guia.md](guia.md) |
| `tests/test_problemtype_datos.py` | GID, OC | unidades, varias Parts, mensajes de error, guardar y reabrir |
| `tests/test_problemtype_ventanas.py` | GID | menú, árbol y descarga del problemtype, con GiD minimizado |

En PowerShell:
```powershell
$env:OC = "C:\ruta\OpenCourant"; $env:GID = "C:\ruta\GiD"
python tests/test_problemtype_tubo.py
```
En Linux:
```bash
OC=/ruta/OpenCourant python3 tests/test_tubo.py
```

Las pruebas con GiD solo se han ejecutado en Windows; `tests/gid_offscreen.py` usa los nombres de los ejecutables de
Windows.

## Reglas
- Antes de escribir una tarjeta nueva, lee su definición en `hm_cfg_files/config/CFG/` de OpenCourant y añade un caso que
  corra con 0 errores y 0 avisos.
- No se copian modelos de `qa-tests/` de OpenCourant (CC BY-NC 4.0) ni se incluyen sus binarios (AGPL v3).
