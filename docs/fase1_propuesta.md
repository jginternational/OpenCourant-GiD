# Fase 1: problemtype mínimo de láminas (PROPUESTA, pendiente de aprobación)

Objetivo: montar el tubo en GiD, calcularlo con OpenCourant y verlo en el postproceso. Nada de esto está programado.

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
- Tarjetas nuevas que necesitan caso propio sin avisos: `/SH3N` y `/ADMAS/1`.

## Ficheros
```
opencourant.gid/
  opencourant.xml            declaración (CustomLib, grupos nativos, versión mínima de GiD)
  opencourant_default.spd    árbol
  opencourant.tcl            eventos de GiD y menú
  opencourant.win.bat        llama a tools/run_case.py
  opencourant.unix.bat       igual en Linux
  xml/materiales.xml         materiales de ejemplo
  scripts/escritura.tcl      _0000.rad y _0001.rad
  scripts/ejecucion.tcl      carpeta de OpenCourant, comprobaciones previas
  tools/run_case.py          se mueve desde tools/
  tools/vtk2gid.py           se mueve desde tools/
tests/
  test_tubo.py               como ahora
  test_problemtype_tubo.py   monta el tubo en GiD, calcula y compara
  casos/                     un caso pequeño por tarjeta nueva
```
El nombre `opencourant_default.spd` sale del diseño inicial; el ejemplo de GiD 18.2 usa `<nombre>.spd`. Se comprobará cuál carga.

## Funcionamiento
1. `GiD_Event_AfterWriteCalculationFile` escribe los dos `.rad` en la carpeta del modelo. Si falta algo (Parts vacías,
   material sin asignar, elementos que no son láminas de 3 o 4 nodos), avisa y cancela.
2. La carpeta de OpenCourant se elige en el menú Calcular, se guarda por usuario y llega al `.bat` como argumento extra
   mediante `GiD_Event_SelectGIDBatFile`.
3. El `.bat` usa el Python que trae GiD. El usuario no instala nada más que OpenCourant.
4. `run_case.py` deja `<modelo>.post.msh/.res`, que GiD abre al pasar a postproceso.

## Alternativas descartadas
- **Escribir en las unidades que elija el usuario:** permite combinaciones incoherentes (p. ej. MPa con kg-mm-ms).
- **Mallar el tubo dentro de GiD para la prueba del 2 %:** el orden de los elementos cambia los valores hasta un 14 %.
- **Plantillas `.bas`:** el objetivo pide CustomLib y grupos.

## Prueba de salida
`test_problemtype_tubo.py` importa en GiD la malla de `genera_tubo.py`, asigna los grupos en el árbol, escribe, calcula y
exige: 0 errores, 0 avisos, 11 pasos, los valores de `test_tubo.py` al 2 % y lectura correcta en el postproceso.
Además, una comprobación a mano con la ventana de GiD, que hace el usuario.
