# 5. Pressure pulse on a plate

A plate receives a short, strong pressure, like the one of an explosion. You learn to apply a pressure that changes in time,
and to include the effect of the strain rate.

**Model:** `pulse.gid` ([how to open and run it](../README.md#open-and-run-an-example)). It takes about 4 seconds.

## The problem
A steel plate, 400 x 400 x 3 mm, clamped on its four edges, receives a pressure of 2 MPa that falls to zero in 0.5 ms.

## The data
| Group | Section of the tree | Values |
|---|---|---|
| `plate` (surface) | Shell parts | property Shell (3 mm), material Steel |
| `edges` (4 lines) | Constraints and loads > Fixed | the three displacements and the three rotations |
| `plate` | Constraints and loads > Pressure | 2 MPa, curve Pulse |
| `plate` | Output > Curves of a group | Displacement |
| `edges` | Output > Curves of a group | only Reaction force |

- **Curve `Pulse`:** `0 1; 0.5 0`. It multiplies the pressure: 1 at the start, 0 from 0.5 ms on.
- **Sign of the pressure:** on a solid, a positive pressure pushes inwards. On a shell, it pushes against the side that the
  normal points to. Here the normals point up, so the plate goes down. To see them, use **View > Normals**. If it goes the wrong way, change the sign of the pressure.
- **Strain rate:** steel is stronger when it deforms quickly. In Materials > Steel, "c: strain rate" is 0.02 and the
  reference strain rate is 1 1/s: at 1000 1/s, the stress is 14 % higher. With c = 0 the effect is off.
- **Mesh:** quadrilaterals, 40 divisions per side.

## The results
![Plastic strain of the plate at 5 ms](result.png)

The steel yields in the centre and along the edges, up to a plastic strain of 0.014. At 5 ms the centre is 16 mm down.

![Mean displacement of the plate over time](curves.png)

The curve is the **mean** of the group, 6 mm at most. The plate keeps moving after the pressure ends, and then vibrates around
its new shape: it will not go back to zero.

| | OpenCourant | Expected |
|---|---|---|
| Impulse of the edges, and momentum left at 5 ms (kN·ms) | 76.04 | 76.05, the impulse of the pressure |

The pressure on the nodes of the edges goes straight to the supports, so the comparison uses the plate without a strip of half
an element.

## Try
- Set c to 0: the plate sinks more.
- To know the displacement of the centre, create a group with one node of the mesh and use it in Curves of a group.
