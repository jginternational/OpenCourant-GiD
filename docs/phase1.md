# Phase 1: minimal shell problemtype

Builds a shell model in GiD, runs it with OpenCourant and loads the results in the postprocessor.

## Status (31 December 2026, Windows 11, GiD 18.2.0-IR, OpenCourant latest-20261011)
Run:
- `tests/test_problemtype_tube.py`: tube built in the tree, saved with a space in its name and started with Calculate.
  0 errors, 0 warnings, 11 steps; |dz| 72.44 mm, plastic strain 0.8941, von Mises 0.506 GPa (same as `test_tube.py`).
- `tests/test_problemtype_data.py`: mesh generated in GiD (quadrilaterals and triangles), geometry in metres, two
  materials and two properties, other units, error messages, model saved and reopened, solver failure.
- `tests/test_problemtype_windows.py`: menu, tree, drop-down lists and unloading with Tk, with GiD minimised.
- `tests/test_problemtype_guide.py` (now `tests/test_examples.py`): the tube drawn and meshed in GiD, as in [guide.md](guide.md).

On Linux (WSL2, Ubuntu 24.04, OpenCourant `latest-20261005`):
- The four `test_problemtype_*.py` tests, `test_gid_post.py` and `test_gid_mixed.py` with GiD 18.2.0-IR for Linux. The tube
  built in GiD gives the Linux references. Ubuntu lacked `libXft` (package `libxft2`), which GiD needs to start.
- `tests/test_tube.py` and `tests/test_cards.py`.
- `tests/test_launcher.py`: `opencourant.unix.bat` with the data GiD passes, with spaces and accents in the paths.
- The `.rad` files GiD writes on Windows: on Linux, the tube of `test_problemtype_tube.py` gives the same as `test_tube.py`
  (70.33 mm; 0.8729; 0.4746 GPa), and the one in the guide gives 73.3 mm; 0.95; 0.54 GPa. All with 0 errors and 0 warnings.
- GiD (on Windows) reads the results calculated on Linux correctly, checked with `tests/test_gid_post.py`.

Not checked: the look and use of the windows (tree, folder selection, messages, calculation output).

GiD for Linux joins all the extra `.bat` arguments into one, so there the data travels in `OPENCOURANT_*` environment variables.
Since phase 3 the OpenCourant folder travels that way on both systems.

Usage: [guide.md](guide.md). If no OpenCourant folder is selected, the `OC` environment variable is used.

## Tree (.spd)
Type: C = condition on groups, B = list that the user duplicates (`blockdata`), V = values.
Labels are in Spanish on screen; [guide.md](guide.md) lists them.

| Node | Type | Fields (initial value) | Card |
|---|---|---|---|
| Units | V | geometry unit (mm) | `/BEGIN`, always in kg, mm, ms |
| Analysis | V | end time (10 ms), threads (4) | `/RUN`; threads through `OMP_NUM_THREADS` |
| Materials > Johnson-Cook | B | density, E, nu, a, b, n | `/MAT/PLAS_JOHNS` |
| Properties > Shell | B | thickness, integration points (5) | `/PROP/SHELL` |
| Parts | C, surfaces | property, material | `/PART`, `/SHELL`, `/SH3N` |
| Initial conditions > Velocity | C, nodes | Vx, Vy, Vz | `/GRNOD/NODE`, `/INIVEL/TRA` |
| Masses > Added mass | C, nodes | mass; per node or group total | `/GRNOD/NODE`, `/ADMAS/0` or `/ADMAS/1` |
| Walls > Rigid plane | C, nodes that may touch it | point, normal, search distance | `/GRNOD/NODE`, `/RWALL/PLANE`, `/TH/RWALL` |
| Output | V | animation interval (1 ms) and time history interval (0.1 ms); von Mises, plastic strain, velocity | `/ANIM/*`, `/TFILE` |

- Displacement is always written: without it there is no deformed shape.
- Each field accepts any GiD unit; the writer converts to kg-mm-ms (stress in GPa).
- The values of the tested case are fixed: Ishell 24, Ithick 0, Iplas 1, sliding wall. The strain rate and temperature
  terms of Johnson-Cook will not appear until there is a case that tests them.
- `/SH3N` and `/ADMAS/1` have their own cases, without warnings, in `tests/test_cards.py`.

## Files
```
opencourant.gid/
  opencourant.xml            declaration (CustomLib, native groups, minimum GiD version)
  opencourant.spd            tree
  opencourant.tcl            GiD events and menu
  opencourant.win.bat        calls tools/run_case.py
  opencourant.unix.bat       the same on Linux
  xml/materials.xml         sample materials
  scripts/writing.tcl      _0000.rad and _0001.rad
  scripts/execution.tcl      OpenCourant folder, checks before running
  tools/run_case.py          Starter, Engine, anim_to_vtk and conversion
  tools/vtk2gid.py           VTK to .post.msh/.post.res
```
The tests are described in [development.md](development.md).

## How it works
1. `GiD_Event_AfterWriteCalculationFile` writes the two `.rad` files in the model folder. If something is missing (no
   Parts, unassigned material, elements that are not shells with 3 or 4 nodes), it shows a message and cancels.
2. The OpenCourant folder is selected in the Calculate menu, stored per user and passed to the `.bat` as an extra argument
   through `GiD_Event_SelectGIDBatFile`.
3. The `.bat` uses GiD's bundled Python. The user installs nothing but OpenCourant.
4. The case name given to the solver has no spaces or accents. `run_case.py` leaves `<model>.post.msh/.res`, which GiD
   opens when switching to postprocess.

## Discarded alternatives
- **Writing in the units chosen by the user:** allows inconsistent combinations (e.g. MPa with kg-mm-ms).
- **Meshing the tube inside GiD for the 2% test:** the element order changes the values by up to 14%.
- **`.bas` templates:** the goal asks for CustomLib and groups.
