# Phase 0: calculation chain validated on Windows (31 December 2026)

Windows 11 (10.0.22631), Python 3.11, GiD 18.2.0-IR, OpenCourant `latest-20261011` (win64).

## Executables and environment on Windows
`exec/starter_win64.exe`, `exec/engine_win64.exe`, `exec/anim_to_vtk_win64.exe`. Variables: `RAD_CFG_PATH`,
`RAD_H3D_PATH`, `KMP_STACKSIZE=400m`, `KMP_AFFINITY=disabled`, `OMP_NUM_THREADS`, and in `PATH`
`extlib/hm_reader/win64` and `extlib/intelOneAPI_runtime/win64`.

## Tube result
0 errors, 0 warnings, `NORMAL TERMINATION`, 11 steps. The values are not within 2%:

| Quantity (t = 10 ms) | Linux 20261005 | Windows (20261005 and 20261011) | Difference |
|---|---|---|---|
| max abs(dz) (mm) | 70.33 | 72.44 | 3.0% |
| max plastic strain | 0.873 | 0.8941 | 2.4% |
| max von Mises (GPa) | 0.475 | 0.506 | 6.5% |

On Windows the result is identical with 1, 3 and 4 threads and when repeated. However, a noise of 1e-6 mm in the x and y
coordinates of the nodes changes it a lot: the way the perfect tube buckles depends on rounding. Spread
(max - min) / mean at t = 10 ms:

| Case | mean dz of upper end | mean plastic strain | max plastic strain | max von Mises |
|---|---|---|---|---|
| Perfect tube (original + 2 with noise) | 1.57% | 2.35% | 20.4% | 8.5% |
| With a 1 mm imperfection (original + 3 with noise) | 0.03% | 0.05% | 0.89% | 0.50% |

The imperfection is a half wave in z (0 to 80 mm from the bottom), with faces alternately inwards and outwards.
The largest spread over the measured steps is 1.86%.

### Version or platform?
The runs were repeated on Windows with `latest-20261005`, the same tag that gave the Linux references. The results are
identical to those of `latest-20261011`: zero difference in nodal displacement and element plastic strain, in all 11
steps, for both the perfect and the imperfect tube. The two tubes with noise also give the same final values.

So the version has no influence in this case: the difference from the references comes from the platform. The Windows
binaries are compiled with Intel (according to the `.out` header) and the Linux ones carry the `_gf` suffix. The effects
of the compiler, the operating system and the machine have not been separated.

### Sensitivity to numbering
Same geometry on Windows, different numbering; maximum difference from the original at t = 10 ms:

| Change | Perfect tube (max dz / max plastic strain / max von Mises) | Tube with imperfection |
|---|---|---|
| Renumber nodes | 0 / 0 / 0% | 0 / 0 / 0% |
| Reorder elements | 3.9 / 5.6 / 14.0% | 0 / 0 / 0% |
| Rotate the first node of each quadrilateral | 2.0 / 6.7 / 7.6% | 0 / 0 / 0% |

The zeros are to the precision of the comparison (3 decimals for mm, 4 for the rest). As a consequence, the perfect tube
can only meet the 2% tolerance if the element order and connectivity of `make_tube.py` are kept. GiD keeps them, and the
coordinates too, when the mesh is imported with `Files MeshRead` (checked in 18.2.0-IR with 1240 nodes and 1200 elements).

### References (decision of 31 December 2026)
The perfect tube is kept, with per-platform references in `tests/references.py`.

### Linux
Repeated on 31 December 2026 in WSL2 (Ubuntu 24.04, Python 3.12, OpenCourant `latest-20261005`): `test_tube.py` gives the
Linux references (70.33 mm; 0.8729; 0.4746 GPa). `run_case.py` and `tools/run_case.sh` give the same `.post.res`, and the
result is identical with 2 and 4 threads. The tube with a 1 mm imperfection gives the same result on Linux and Windows in
all 11 steps (difference below 0.01%): 81.807 mm; 0.7877; 0.4728 GPa. The platforms only differ for the perfect tube,
because of its sensitivity to rounding.

### Python
GiD 18.2.0-IR bundles Python (`scripts/tohil/windows/x64/python`; proc `GiD_Python_GetPythonExe`). `run_case.py` runs with
it and gives the same `.post.res`.

## Reading in GiD (without windows, `gid_offscreen`)
- 1240 nodes, 1200 quadrilaterals, no repeated ids, 11 steps.
- von Mises, plastic strain and displacement: minimum and maximum equal to those in the VTK files in all 11 steps.
- The x1 deformed shape matches the solver's coordinates (maximum difference 5e-4 mm).
- Fixed: with mixed element types, GiD split each field by type. `GP_ELEMENT_1` is now used.
- `gid_offscreen.exe` needs the GiD root as its working directory, and that root in `PATH`.
