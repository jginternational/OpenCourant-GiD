# Phase 5: curves over time, more loads, beams and springs, and the examples

Version 0.5. It was developed at the same time as [phase 4](phase4.md), on its own branch.

## What it adds
- **Curves over time** in GiD: energies and their error, forces on walls, contacts and springs, and displacement, velocity and
  reaction of the groups that the user chooses. A warning when the energy balance is off by more than 10 %.
- **Loads:** gravity and pressure.
- **Material:** effect of the strain rate, and failure: elements that reach a plastic strain are deleted.
- **Beams** with circular, tubular, rectangular or general section, and **springs** with stiffness, damping and mass.
- **[examples/](../examples/README.md):** seven models ready to open, with a user manual by use case. Four are new, also in the menu.

## Checked (31 December 2026)
On Windows 11 (OpenCourant `latest-20261011`) and Linux (WSL2, Ubuntu 24.04, `latest-20261005`), GiD 18.2.0-IR, without windows:
all the tests in [development.md](development.md). Every case runs with 0 errors and 0 warnings.

| Case | Quantity | Result | Reference |
|---|---|---|---|
| Free fall | displacement at 5 ms (mm) | -0.12264 | -0.12264, exact |
| Block under pressure | shortening (mm), reaction (kN) | 0.01904, 10.00 | 0.01905, 10, exact |
| Strain rate | stress (GPa) | 0.4345 | 0.4310, formula with the mean strain rate |
| Failure | solid, shell and beam | deleted at the plastic strain given | |
| Cantilever, both directions | deflection (mm) | 1.920, 7.628 | 1.905, 7.619, without shear |
| Mass on a spring | largest difference (mm), amplitude 1 | 0.0003 | exact |
| Frame example | sway (mm) | 7.37 | 7.26, without shear or stretching |
| Springs example | largest difference (mm), amplitude 3.8 | 0.002 | exact |
| Bar example | reaction force (kN) | 30.84 | 30.85, exact |
| Tube, ball and pulse examples | impulse of the forces | within 0.4 % | change of momentum |
| Break example | impulse of the contact | within 2 % | change of momentum |

- With windows, on Windows: the problemtype installed in the folder of a temporary user, the frame example opened from
  `examples/`, calculated, and its curves in the graphs window.
- A model saved with version 0.3 opens in 0.5 and writes the same `.rad`, plus the time histories.

- Each form shows only the fields that apply to its kind of section or material.
- The icons of the new branches, in a browser on a light and a dark background; GiD loads them all.

Not checked: the new forms and icons by eye inside GiD, windows on Linux, the results of the "Try" sections of the examples.

## Decisions
- **`<model>.grf`, loaded by the problemtype.** GiD opens it by itself only when the model has a `.vv` file (saved view).
- **Forces are the slope of the impulse**, because that is what the solver saves. Each value is the mean over an interval.
- **Groups give one curve:** mean of the displacement and velocity, sum of the reaction. For one node, use a group with that node.
- **Broken elements have no value** in the results, so GiD leaves a gap. Their mesh lines can still be seen.
- **Pressure pushes against the surface** when positive, as users expect; the solver has the opposite sign.
- **Springs are not split:** a loose node between two springs is an error with an explanation, not a wrong result.
- **Example models by script.** `tools/build_examples.py` makes them from the procs of the menu, and a test compares both.

## Limits
- Failure by a constant plastic strain: it does not depend on the kind of load, and it depends on the mesh.
- Springs are linear and only act along their line. There are no trusses: use beams.
- Beams take no pressure and cannot be a contact surface. Their nodes can touch one, but contact with beams has not been tested.

## Pending
- Publishing the two zips as a release.
