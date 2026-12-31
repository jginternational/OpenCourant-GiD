# Diseño del problemtype `opencourant`

## Decisiones
- Entrada nativa `.rad`, no `.k`: es la que se ha ejecutado.
- El usuario indica la carpeta de su instalación de OpenCourant; no se empaquetan binarios.
- El árbol organiza por Part (grupo + propiedad + material), igual que el solver.
- Conversor de resultados en Python, con el intérprete que trae GiD: el usuario no instala nada más que OpenCourant.

## Árbol (.spd)
| Bloque | Contenido | Tarjetas | Fase |
|---|---|---|---|
| Unidades | sistema de unidades de GiD | `/BEGIN` | 1 |
| Análisis | tiempo final, intervalo de anim y TH, hilos | fichero `_0001` | 1 |
| Materiales | Johnson-Cook; elástico | `/MAT/PLAS_JOHNS`, `/MAT/ELAST` | 1; 2 |
| Propiedades | lámina; sólido | `/PROP/SHELL`; `/PROP/SOLID` | 1; 2 |
| Parts | grupo, propiedad, material | `/PART`, `/SHELL`, `/SH3N`, `/BRICK`, `/TETRA4` | 1; 2 |
| Condiciones iniciales | velocidad | `/INIVEL` | 1 |
| Masas | masa añadida | `/ADMAS` | 1 |
| Paredes | plano rígido | `/RWALL/PLANE` | 1 |
| Restricciones y cargas | fijaciones, velocidad impuesta, curvas, fuerzas | `/BCS`, `/IMPVEL`, `/FUNCT`, `/CLOAD` | 2 |
| Contacto | autocontacto y entre piezas | `/INTER/TYPE7` (o 24) | 2 |
| Cuerpos rígidos | maestro y esclavos | `/RBODY` | 2 |
| Salidas | campos de animación, historias | `/ANIM/*`, `/TH/*` | 1 |

## Ficheros
Ver `fase1.md`. `.transform`, desde la primera versión publicada.

## Ejecución y postproceso
Lanzador: Starter, Engine, `anim_to_vtk` por cada paso, `vtk2gid.py`. Resultado: `<modelo>.post.msh/.res`.

## Fases y criterio de salida
1. Láminas. El tubo montado en GiD reproduce `tests/test_tubo.py` y se ve en el postproceso.
2. Sólidos, restricciones, cargas, contacto y cuerpos rígidos. Un caso propio por tarjeta, sin avisos.
3. Windows, instalación, ejemplos propios, ayuda.

## Abierto
- Linux: falta probar el problemtype y `run_case.py` (el `.unix.bat` está escrito, no ejecutado).
- ¿Reutilizar las definiciones de `hm_cfg_files` para generar el árbol? Son parte de un repo AGPL.
