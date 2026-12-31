# Design of the `opencourant` problemtype

## Decisions
- Native `.rad` input, not `.k`: it is the one that has been run.
- The user selects the folder of their OpenCourant installation; no binaries are bundled.
- The tree is organised by Part (group + property + material), like the solver.
- The results converter is written in Python and uses GiD's bundled interpreter: the user installs nothing but OpenCourant.

## Tree (.spd)
| Block | Contents | Cards | Phase |
|---|---|---|---|
| Units | GiD unit system | `/BEGIN` | 1 |
| Analysis | end time, animation and TH intervals, threads | `_0001` file | 1 |
| Materials | Johnson-Cook; elastic | `/MAT/PLAS_JOHNS`, `/MAT/ELAST` | 1; 2 |
| Properties | shell; solid | `/PROP/SHELL`; `/PROP/SOLID` | 1; 2 |
| Parts | group, property, material | `/PART`, `/SHELL`, `/SH3N`, `/BRICK`, `/TETRA4` | 1; 2 |
| Initial conditions | velocity | `/INIVEL` | 1 |
| Masses | added mass | `/ADMAS` | 1 |
| Walls | rigid plane | `/RWALL/PLANE` | 1 |
| Constraints and loads | fixed supports, imposed velocity, curves, forces | `/BCS`, `/IMPVEL`, `/FUNCT`, `/CLOAD` | 2 |
| Contacts | self-contact and between parts | `/INTER/TYPE7`, `/SURF/SEG` | 2 |
| Rigid bodies | main node and secondary nodes | `/RBODY` | 2 |
| Output | animation fields, time histories | `/ANIM/*`, `/TH/*` | 1 |

## Files
See [phase1.md](phase1.md), [phase2.md](phase2.md), [phase3.md](phase3.md) and [phase4.md](phase4.md). A `.transform` file will only be needed when a field of the
tree changes its name: until then GiD updates the saved models by itself.

## Execution and postprocessing
Launcher: Starter, Engine, `anim_to_vtk` for each step, `vtk2gid.py`. Result: `<model>.post.msh/.res`.

## Phases and exit criteria
1. Shells. The tube built in GiD reproduces `tests/test_tube.py` and can be viewed in the postprocessor.
2. Solids, constraints, loads, contact and rigid bodies. One case of our own per card, without warnings.
3. Windows, installation, our own examples, help.
4. Look: icons, toolbar and the colours of OpenCourant. Readable on the light and dark themes of GiD.

## Open points
- Should the `hm_cfg_files` definitions be reused to generate the tree? They are part of an AGPL repository.
