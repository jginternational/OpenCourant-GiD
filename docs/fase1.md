# Fase 1: problemtype mínimo de láminas

Monta un modelo de láminas en GiD, lo calcula con OpenCourant y carga los resultados en el postproceso.

## Estado (31-12-2026, Windows 11, GiD 18.2.0-IR, OpenCourant latest-20261011)
Ejecutado:
- `tests/test_problemtype_tubo.py`: tubo montado en el árbol, guardado con un espacio en el nombre y lanzado con Calcular.
  0 errores, 0 avisos, 11 pasos; |dz| 72,44 mm, def. plástica 0,8941, von Mises 0,506 GPa (los de `test_tubo.py`).
- `tests/test_problemtype_datos.py`: malla generada en GiD (cuadriláteros y triángulos), geometría en metros, dos
  materiales y dos propiedades, otras unidades, mensajes de error, modelo guardado y reabierto, fallo del solver.
- `tests/test_problemtype_ventanas.py`: menú, árbol, desplegables y descarga con Tk, con GiD minimizado.
- `tests/test_problemtype_guia.py`: el tubo dibujado y mallado en GiD, como en [guia.md](guia.md).

En Linux (WSL2, Ubuntu 24.04, OpenCourant `latest-20261005`), sin GiD:
- `tests/test_tubo.py` y `tests/test_tarjetas.py`.
- `tests/test_lanzador.py`: `opencourant.unix.bat` con los argumentos que pasa GiD, con espacios y acentos en las rutas.
- Los `.rad` que GiD escribe en Windows: el tubo de `test_problemtype_tubo.py` da en Linux lo mismo que `test_tubo.py`
  (70,33 mm; 0,8729; 0,4746 GPa) y el de la guía, 73,3 mm; 0,95; 0,54 GPa. Todos con 0 errores y 0 avisos.
- GiD (en Windows) lee bien los resultados calculados en Linux, con `tests/test_gid_post.py`.

Sin comprobar: el aspecto y manejo de las ventanas (árbol, elegir la carpeta, mensajes, salida del cálculo) y GiD para Linux.

Uso: [guia.md](guia.md). Si no se elige la carpeta de OpenCourant, vale la variable de entorno `OC`.

## Árbol (.spd)
Tipo: C = condición sobre grupos, B = lista que el usuario duplica (`blockdata`), V = valores.

| Nodo | Tipo | Campos (valor inicial) | Tarjeta |
|---|---|---|---|
| Unidades | V | unidad de la geometría (mm) | `/BEGIN` siempre en kg, mm, ms |
| Análisis | V | tiempo final (10 ms), hilos (4) | `/RUN`; hilos por `OMP_NUM_THREADS` |
| Materiales > Johnson-Cook | B | densidad, E, nu, a, b, n | `/MAT/PLAS_JOHNS` |
| Propiedades > Lámina | B | espesor, puntos de integración (5) | `/PROP/SHELL` |
| Parts | C, superficies | propiedad, material | `/PART`, `/SHELL`, `/SH3N` |
| Condiciones iniciales > Velocidad | C, nodos | Vx, Vy, Vz | `/GRNOD/NODE`, `/INIVEL/TRA` |
| Masas > Masa añadida | C, nodos | masa; por nodo o total del grupo | `/GRNOD/NODE`, `/ADMAS/0` o `/ADMAS/1` |
| Paredes > Plano rígido | C, nodos que pueden tocarla | punto, normal, distancia de búsqueda | `/GRNOD/NODE`, `/RWALL/PLANE`, `/TH/RWALL` |
| Salidas | V | intervalo de animación (1 ms) y de historias (0,1 ms); von Mises, def. plástica, velocidad | `/ANIM/*`, `/TFILE` |

- El desplazamiento se escribe siempre: sin él no hay deformada.
- Cada campo admite cualquier unidad de GiD; la escritura convierte a kg-mm-ms (tensión en GPa).
- Quedan fijos los valores del caso probado: Ishell 24, Ithick 0, Iplas 1, pared deslizante. Los términos de velocidad de
  deformación y temperatura de Johnson-Cook no aparecen hasta tener un caso que los pruebe.
- `/SH3N` y `/ADMAS/1` tienen caso propio sin avisos en `tests/test_tarjetas.py`.

## Ficheros
```
opencourant.gid/
  opencourant.xml            declaración (CustomLib, grupos nativos, versión mínima de GiD)
  opencourant.spd            árbol
  opencourant.tcl            eventos de GiD y menú
  opencourant.win.bat        llama a tools/run_case.py
  opencourant.unix.bat       igual en Linux
  xml/materiales.xml         materiales de ejemplo
  scripts/escritura.tcl      _0000.rad y _0001.rad
  scripts/ejecucion.tcl      carpeta de OpenCourant, comprobaciones previas
  tools/run_case.py          Starter, Engine, anim_to_vtk y conversión
  tools/vtk2gid.py           VTK a .post.msh/.post.res
tests/
  test_tubo.py               como ahora
  test_problemtype_tubo.py   monta el tubo en GiD, calcula y compara
  test_problemtype_datos.py  lo que el tubo no cubre
  test_problemtype_ventanas.py  menú y árbol con Tk
  test_tarjetas.py           /SH3N y /ADMAS/1
```

## Funcionamiento
1. `GiD_Event_AfterWriteCalculationFile` escribe los dos `.rad` en la carpeta del modelo. Si falta algo (Parts vacías,
   material sin asignar, elementos que no son láminas de 3 o 4 nodos), avisa y cancela.
2. La carpeta de OpenCourant se elige en el menú Calcular, se guarda por usuario y llega al `.bat` como argumento extra
   mediante `GiD_Event_SelectGIDBatFile`.
3. El `.bat` usa el Python que trae GiD. El usuario no instala nada más que OpenCourant.
4. El nombre del caso para el solver va sin espacios ni acentos. `run_case.py` deja `<modelo>.post.msh/.res`, que GiD abre al pasar a postproceso.

## Alternativas descartadas
- **Escribir en las unidades que elija el usuario:** permite combinaciones incoherentes (p. ej. MPa con kg-mm-ms).
- **Mallar el tubo dentro de GiD para la prueba del 2 %:** el orden de los elementos cambia los valores hasta un 14 %.
- **Plantillas `.bas`:** el objetivo pide CustomLib y grupos.
