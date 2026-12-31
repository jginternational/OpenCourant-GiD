# Fase 0: cadena validada en Windows (31-12-2026)

Windows 11 (10.0.22631), Python 3.11, GiD 18.2.0-IR, OpenCourant `latest-20261011` (win64).

## Ejecutables y entorno en Windows
`exec/starter_win64.exe`, `exec/engine_win64.exe`, `exec/anim_to_vtk_win64.exe`. Variables: `RAD_CFG_PATH`,
`RAD_H3D_PATH`, `KMP_STACKSIZE=400m`, `KMP_AFFINITY=disabled`, `OMP_NUM_THREADS`, y en `PATH`
`extlib/hm_reader/win64` y `extlib/intelOneAPI_runtime/win64`.

## Resultado del tubo
0 errores, 0 avisos, `NORMAL TERMINATION`, 11 pasos. Los valores no entran en el 2 %:

| Magnitud (t = 10 ms) | Linux 20261005 | Windows (20261005 y 20261011) | Diferencia |
|---|---|---|---|
| max abs(dz) (mm) | 70,33 | 72,44 | 3,0 % |
| max def. plástica | 0,873 | 0,8941 | 2,4 % |
| max von Mises (GPa) | 0,475 | 0,506 | 6,5 % |

En Windows el resultado es idéntico con 1, 3 y 4 hilos y al repetir. En cambio, un ruido de 1e-6 mm en x, y de los
nodos lo cambia mucho: el tubo perfecto pandea según el redondeo. Dispersión (máx - mín) / media en t = 10 ms:

| Caso | dz medio superior | def. plástica media | def. plástica máx. | von Mises máx. |
|---|---|---|---|---|
| Tubo perfecto (original + 2 ruidos) | 1,57 % | 2,35 % | 20,4 % | 8,5 % |
| Con imperfección de 1 mm (original + 3 ruidos) | 0,03 % | 0,05 % | 0,89 % | 0,50 % |

La imperfección es media onda en z (0 a 80 mm desde el suelo), con caras alternas hacia dentro y hacia fuera.
El máximo de dispersión en los pasos medidos es 1,86 %.

### ¿Versión o plataforma?
Se repitió en Windows con `latest-20261005`, el mismo tag que dio las referencias en Linux. Los resultados son
idénticos a los de `latest-20261011`: diferencia 0 en desplazamiento nodal y deformación plástica por elemento, en los
11 pasos, tanto en el tubo perfecto como en el imperfecto. Los dos tubos con ruido dan también los mismos valores finales.

Por tanto la versión no influye en este caso: la diferencia con las referencias viene de la plataforma. Los binarios de
Windows están compilados con Intel (lo dice la cabecera del `.out`) y los de Linux llevan el sufijo `_gf`. No se ha separado
el compilador del sistema operativo ni del equipo, ni se ha corrido el tubo imperfecto en Linux.

## Lectura en GiD (sin ventana, `gid_offscreen`)
- 1240 nodos, 1200 cuadriláteros, ningún id repetido, 11 pasos.
- von Mises, deformación plástica y desplazamiento: mínimo y máximo iguales a los del VTK en los 11 pasos.
- La deformada x1 coincide con las coordenadas del solver (diferencia máxima 5e-4 mm).
- Corregido: con tipos de elemento mezclados, GiD partía cada campo por tipo. Ahora se usa `GP_ELEMENT_1`.
- `gid_offscreen.exe` necesita como directorio de trabajo la raíz de GiD, y esa raíz en `PATH`.
