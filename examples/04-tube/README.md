# 4. Tube against a wall

A steel tube with a mass on top hits a wall and folds. It is the typical crash model. You learn to use shells, initial
velocity, added mass and rigid walls, and to read the energies.

**Model:** `tube.gid` ([how to open and run it](../README.md#open-and-run-an-example)). It takes about 20 seconds. The
[user guide](../../docs/guide.md#example-step-by-step-tube-against-a-wall) explains how to draw it step by step.

## The problem
A square tube, 80 x 80 x 240 mm and 1.5 mm thick, with 100 kg on its upper end, hits a wall at 10 m/s (36 km/h).

## The data
| Group | Section of the tree | Values |
|---|---|---|
| `tube` (4 surfaces) | Shell parts | property Shell (1.5 mm), material Steel |
| `tube` | Initial conditions > Velocity | Vz = -10 m/s |
| `end` (4 upper lines) | Masses > Added mass | Group total, 100 kg |
| `tube` | Rigid walls > Rigid plane | point 0,0,0, normal 0,0,1, search distance 2 mm |
| `end` | Output > Curves of a group | Displacement |

- **Shells** are drawn as the mid-surface of the sheet. The thickness is in the property.
- **Rigid wall:** an infinite plane. The group holds the nodes that may touch it, and the normal points towards the part.
- The **added mass** stands for the rest of the vehicle: it gives the energy that the tube must absorb. It also starts at
  -10 m/s, because its nodes belong to the group `tube`.
- **Mesh:** quadrilaterals, 10 divisions on the horizontal lines and 30 on the vertical ones.

## The results
![Plastic strain of the tube at 10 ms](result.png)

The tube shortens 74 mm and folds next to the wall.

![Energies over time](curves.png)

Kinetic energy turns into internal energy, the work of bending the sheet. The total stays flat: nothing is lost, and the
calculation is sound.

![Force on the wall](curves2.png)

"Wall forces" is the force of the tube on the wall. The highest value, about 130 kN, comes at the start, before the first
fold. Each later peak is a new fold.

| | OpenCourant | Expected |
|---|---|---|
| Impulse of the wall force (kN·ms) | 478.6 | 480.3, the momentum that the tube and the mass lose |

Your results may differ slightly: a perfect tube buckles in a way that depends on rounding. The folds can also pass through
each other, because the model has no self-contact.

## Try
- Add **Contacts > Contact surface** on the group `tube`, with "(itself)": the folds touch each other.
- Change the thickness to 2 mm and compare the peak force and the shortening.
