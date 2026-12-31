# Tarjetas .rad comprobadas (caso del tubo)

Ejemplo completo y ejecutable: `../referencia/genera_tubo.py`.

Dos ficheros: `CASO_0000.rad` (modelo, lo lee el Starter) y `CASO_0001.rad` (control, lo lee el Engine).

| Tarjeta | Contenido usado |
|---|---|
| `/BEGIN` | nombre; versión (2026, 0); unidades de entrada y de trabajo (kg, mm, ms) |
| `/MAT/PLAS_JOHNS/id` | densidad; E, nu; a, b, n; dos líneas a cero |
| `/PROP/SHELL/id` | Ishell=24; línea hm..dn a cero; NIP=5, 10 en blanco, espesor, 10 en blanco, ITHICK=0, IPLAS=1 |
| `/PART/id` | título; prop, mat, subset |
| `/NODE` | id (10), x y z (20) |
| `/SHELL/part_id` | id, n1..n4 |
| `/SH3N/part_id` | id, n1..n3 (`tests/test_tarjetas.py`) |
| `/GRNOD/NODE/id` | título; 10 ids por línea |
| `/INIVEL/TRA/id` | vx vy vz, grupo; segunda línea obligatoria con dos ceros |
| `/ADMAS/0/id` | masa por nodo, grupo |
| `/ADMAS/1/id` | masa total del grupo, grupo: da lo mismo que `/ADMAS/0` con masa/n nodos (`tests/test_tarjetas.py`) |
| `/RWALL/PLANE/id` | cabecera, parámetros, punto M, punto M1 (normal) |
| `/TH/RWALL/id` | `DEF`, id de la pared |

Engine: `/RUN/CASO/1` + tiempo final, `/VERS/2026`, `/ANIM/DT`, `/ANIM/VECT/DISP`, `/ANIM/VECT/VEL`,
`/ANIM/ELEM/VONM`, `/ANIM/ELEM/EPSP`, `/TFILE/4`, `/PRINT/-1000`.

No comprobado todavía: `/INTER/*`, `/BCS`, `/IMPVEL`, `/FUNCT`, `/CLOAD`, `/RBODY`, `/BRICK`, `/TETRA4`,
`/PROP/SOLID`, `/MAT/ELAST`.

## Resultados
`anim_to_vtk` escribe VTK ASCII con `NODE_ID`, `ELEMENT_ID`, `PART_ID` y campos `2DELEM_*` / `3DELEM_*`.
Los campos de la dimensión que no toca vienen a cero. La pared rígida aparece como nodos y celdas extra
con id <= 0. `vtk2gid.py` filtra ambas cosas. Con `/ANIM/GZIP` los anim salen comprimidos.
