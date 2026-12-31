# 1. Bar in tension

A steel bar is pulled until it yields. It is the simplest solid model, and its solution is known: use it to learn the steps
that all the models share.

**Model:** `bar.gid` ([how to open and run it](../README.md#open-and-run-an-example)). It takes about 2 seconds.

## The problem
A bar of 20 x 20 x 80 mm is stretched from both ends at 2 m/s. It is symmetric in the three directions, so only one eighth
is modelled: 10 x 10 x 40 mm. The nodes on each plane of symmetry cannot leave it.

## The data
| Group | Section of the tree | Values |
|---|---|---|
| `bar` (volume) | Solid parts | property Solid, material Steel |
| `symmetry_x`, `symmetry_y`, `symmetry_z` (faces) | Constraints and loads > Fixed | only the displacement in X, Y or Z |
| `end` (upper face) | Constraints and loads > Imposed velocity | direction Z, 2 m/s, curve Ramp |
| `end` | Output > Curves of a group | Displacement and Reaction force |

- **Curve `Ramp`:** `0 0; 0.2 1`. The velocity rises from 0 to 2 m/s in 0.2 ms. A sudden start would send a shock wave
  along the bar.
- **Material:** Johnson-Cook, stress = 250 + 350 · (plastic strain)^0.5 MPa.
- **Analysis:** end time 1.01 ms. **Output:** results every 0.1 ms, curves every 0.01 ms.
- **Mesh:** hexahedra, structured: 4 divisions on the short lines and 16 on the long ones.

## The results
![Displacement of the bar at 1 ms](result.png)

At 1 ms the end has moved 1.80 mm. The von Mises stress is the same in the whole bar, 0.322 GPa, and so is the plastic
strain, 0.0425. Results are in kg, mm, ms, kN and GPa: 0.322 GPa = 322 MPa.

![Reaction force at the end of the bar](curves.png)

"Reaction forces" shows the force needed to pull: it rises quickly while the steel is elastic, bends at the yield point
(25 kN = 250 MPa · 100 mm²) and then grows slowly with the hardening.

| At 1 ms | OpenCourant | Exact |
|---|---|---|
| Displacement of the end (mm) | 1.8004 | 1.8004 |
| Von Mises stress (GPa) | 0.3221 to 0.3222 | 0.3222 |
| Plastic strain | 0.04246 to 0.04253 | 0.04249 |
| Reaction force (kN) | 30.84 | 30.85 |

## Try
- Change **Behaviour** of the material to Elastic: the bar never yields, and the force at 1 ms is about 30 times larger.
  A real bar would not take it: always check that the material can yield.
- Pull at 20 m/s: the inertia of the bar starts to show.
