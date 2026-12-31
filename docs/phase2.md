# Phase 2: solids, supports, loads, contact and rigid bodies

## Status (31 December 2026)
Run on Windows 11 (GiD 18.2.0-IR, OpenCourant `latest-20261011`) and on Linux (WSL2 Ubuntu 24.04, the same GiD version,
OpenCourant `latest-20261005`). All cases give 0 errors and 0 warnings.

- `tests/test_cards_solid.py`, without GiD: one small case per card.
- `tests/test_problemtype_solids.py`: a model with six volumes, drawn, meshed, run and read in GiD.
- `tests/test_problemtype_contact.py`: the tube with self-contact and its upper end as a rigid body.
- A model saved with version 0.1 opens in 0.2 and writes the same `.rad` (checked by hand on Windows, with the tube).

| Case in GiD (Windows) | Result | Exact |
|---|---|---|
| Tetrahedra, imposed velocity: von Mises | 0.2092 GPa | 0.2094 (E · strain) |
| Hexahedra, force: von Mises | 0.1923 to 0.1931 GPa | 0.1921 (force / area) |
| Half-rigid bar pushed by a force: displacement | 1.479 mm | 1.479 (F t² / 2M) |
| Two equal bars collide at 5 mm/ms: final velocities | 0.19 and 4.81 mm/ms | 0 and 5 |

Not checked: the look and use of the windows (checked in phase 3); prisms and pyramids (the problemtype rejects them); Isolid 17 from GiD
(only in `test_cards_solid.py`); friction against a known solution; contact between a shell and a solid
(checked in phase 3).

## Corrected in phase 3
With gap 0, contact on a face of a solid ignored the thickness of the shells that touched it: they came half a thickness
too close. See [phase3.md](phase3.md).

## Decisions
- Shells and solids have separate sections (Shell parts, Solid parts), so each one only offers its own properties.
- Contact is `/INTER/TYPE7`. The group is the main surface and a list gives the group of nodes that touch it. By default
  it is the surface itself (self-contact). For contact in both directions, add two contacts.
- The main node of a rigid body is created when writing. A support, load or imposed velocity on the same group as the
  rigid body is applied to that node. On only some of its nodes it is an error, because the solver does not allow it.
- A curve is a list of time and factor pairs. The last factor is kept; without that, the solver extrapolates.
- A total force is shared equally among the nodes, not by area.

## Solver behaviour worth knowing
- If every element is rigid, nothing limits the time step and the Engine ends in one cycle. The problemtype rejects it.
- The nodes of a rigid body cannot touch a rigid wall (warnings 446 and 312). They are left out of the wall.
- The faces of a contact surface on solids must point outwards (warning 3025). GiD gives them inwards, so they are reversed.
- The frame that falls exactly on the end time may be missing. A slightly longer end time avoids it.
