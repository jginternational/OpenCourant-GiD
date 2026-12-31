# Verified .rad cards

Complete, runnable example: `../reference/make_tube.py`.

Two files: `CASE_0000.rad` (model, read by the Starter) and `CASE_0001.rad` (control, read by the Engine).

| Card | Contents used |
|---|---|
| `/BEGIN` | name; version (2026, 0); input and working units (kg, mm, ms) |
| `/MAT/PLAS_JOHNS/id` | density; E, nu; a, b, n; two lines of zeros |
| `/PROP/SHELL/id` | Ishell=24; line hm..dn set to zero; NIP=5, 10 blanks, thickness, 10 blanks, ITHICK=0, IPLAS=1 |
| `/PART/id` | title; prop, mat, subset |
| `/NODE` | id (10), x y z (20) |
| `/SHELL/part_id` | id, n1..n4 |
| `/SH3N/part_id` | id, n1..n3 (`tests/test_cards.py`) |
| `/GRNOD/NODE/id` | title; 10 ids per line |
| `/INIVEL/TRA/id` | vx vy vz, group; mandatory second line with two zeros |
| `/ADMAS/0/id` | mass per node, group |
| `/ADMAS/1/id` | total mass of the group, group: same result as `/ADMAS/0` with mass/n nodes (`tests/test_cards.py`) |
| `/RWALL/PLANE/id` | header, parameters, point M, point M1 (normal) |
| `/TH/RWALL/id` | `DEF`, wall id |

Engine: `/RUN/CASE/1` + end time, `/VERS/2026`, `/ANIM/DT`, `/ANIM/VECT/DISP`, `/ANIM/VECT/VEL`,
`/ANIM/ELEM/VONM`, `/ANIM/ELEM/EPSP`, `/TFILE/4`, `/PRINT/-1000`.

## Phase 2 cards
Run in `tests/test_cards_solid.py`, which has complete examples.

| Card | Contents used |
|---|---|
| `/MAT/ELAST/id` | density; E, nu |
| `/PROP/SOLID/id` | Isolid (24 or 17) and 7 zeros, dn; two lines of 5 zeros; 3 integer zeros |
| `/BRICK/part_id` | id, n1..n8, in GiD's order |
| `/TETRA4/part_id` | id, n1..n4, in GiD's order |
| `/FUNCT/id` | one time and value per line. The solver extrapolates after the last one |
| `/BCS/id` | 3 blanks, `111 111` (translations, rotations), skew, group |
| `/IMPVEL/id` | curve, direction, skew, sensor, group, frame, Icoor; time scale, value, Tstart, Tstop |
| `/CLOAD/id` | curve, direction, skew, sensor, group, 0, time scale, force on each node |
| `/RBODY/id` | main node, 3 zeros, added mass, group, 3 zeros; two lines of inertia; 3 integer zeros |
| `/SURF/SEG/id` | segment, n1..n4 (triangle: n4 = n3). On solids, normal outwards |
| `/INTER/TYPE7/id` | nodes, surface, `Igap`, other options at 0 (solver defaults); friction and minimum gap on the 4th line. `Igap` = 1 when the gap is 0: it adds the half thickness of the shells. The default (1000) is a constant gap: the thickness if the surface is a shell, 10% of the smallest side if it is a solid |

Engine: `/ANIM/VECT/CONT` (contact forces).

## Phase 5 cards
Run in `tests/test_cards_loads.py`, which has complete examples.

| Card | Contents used |
|---|---|
| `/GRAV/id` | curve, direction, skew, sensor, nodes; 10 blanks; time scale, acceleration |
| `/PLOAD/id` | surface, curve and 4 zeros; time scale, pressure. Positive: pushes **along** the normal of the segment, so the tree's value is written with the sign changed |
| `/MAT/PLAS_JOHNS/id`, 4th line | c, reference rate, ICC=1, Fsmooth=1, F_cut=10 kHz, Chard. With c and without the filter, warning 1220 |
| `/FAIL/JOHNSON/mat_id` | D1 = failure strain, D2..D5 = 0; reference rate, Ifail_sh=1, Ifail_so=1, two zeros, 10 blanks, Ixfem; one more line with a 0 (without it, warning) |
| `/PROP/BEAM/id` | 10 blanks, Ismstr; damping (2 zeros); area, Iyy, Izz, Ixx; `   000 000`, Ishear |
| `/BEAM/part_id` | id, n1, n2, 0, Vx, Vy, Vz. The vector is the local y axis: a load along it bends about z, so Izz = b h³ / 12 with h along the vector |
| `/PROP/SPRING/id` | mass, 30 blanks, 3 zeros; stiffness, damping, 3 zeros; 5 zeros, 10 blanks, 2 zeros; 4 zeros. Its `/PART` has material 0 |
| `/SPRING/part_id` | id, n1, n2 |
| `/TH/NODE/id` | variables, 10 columns each; one line per node: id, skew, name |
| `/TH/SPRING/id` | the same, with 10 blanks instead of the skew |
| `/TH/RWALL/id`, `/TH/INTER/id` | variables (`FNX`... normal, `FTX`... tangential); 10 ids per line |

**Forces in the time histories are impulses.** `REACX`, `FNX` and `FTX` hold the integral of the force since the start; `th2grf.py`
divides their increments by the time. `FX` of the springs is a force. The solver adds force x time step, and the total drifts when
the step changes suddenly: 1.9 % in the example of the ball that breaks the plate, 1.0 % with half the time step.

`th_to_csv` writes `CASE` + `T01.csv`: 24 general columns (time, energies, momentum, mass...) and then one per variable, named with
the title of its `/TH` card. The blocks come grouped by type, not in the order of the file, so the problemtype starts each title with a number.

## Results
`anim_to_vtk` writes ASCII VTK with `NODE_ID`, `ELEMENT_ID`, `PART_ID` and `2DELEM_*` / `3DELEM_*` fields.
Fields for the dimension that does not apply are zero. The rigid wall appears as extra nodes and cells with id <= 0.
`vtk2gid.py` filters out both. `EROSION_STATUS` is 0 for deleted elements, and also for the solids of rigid bodies from the start. With `/ANIM/GZIP` the animation files are compressed.
