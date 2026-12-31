# 6. Ball against a plate

A heavy ball falls on a plate, dents it and bounces. You learn to use contact between parts and rigid bodies.

**Model:** `ball.gid` ([how to open and run it](../README.md#open-and-run-an-example)). It takes about 8 seconds.

## The problem
A steel ball, 40 mm across, hits a plate of 200 x 200 x 2 mm, clamped on its edges, at 20 m/s. The ball hardly deforms, so it
is a rigid body.

## The data
| Group | Section of the tree | Values |
|---|---|---|
| `plate` (surface) | Shell parts | property Shell (2 mm), material Steel |
| `ball` (volume) | Solid parts | property Solid, material Steel |
| `ball` | Rigid bodies > Rigid body | |
| `ball` | Initial conditions > Velocity | Vz = -20 m/s |
| `edges` (4 lines) | Constraints and loads > Fixed | the three displacements and the three rotations |
| `ball_surface` (surface of the ball) | Contacts > Contact surface | nodes that touch it: `plate`, friction 0.1 |
| `ball` | Output > Curves of a group | Displacement and Velocity |

- **Rigid body:** its nodes move together, and its mass comes from the material. To push it, fix it or follow it, use
  **the same group**.
- **Contact:** the group is the surface, and "Nodes that touch it" is the other side. Between a solid and a shell, take the
  face of the solid as the surface. With gap 0, contact starts at half the thickness of the shell, as in reality.
- **Leave room.** The ball is drawn 2 mm above the plate. Parts that overlap at the start give wrong forces.
- **Mesh:** quadrilaterals of 5 mm on the plate, tetrahedra in the ball.

## The results
![Plastic strain of the plate at 1.05 ms](result.png)

The ball is drawn without colours because it is rigid: it has no strain.

![Contact force over time](curves.png)

"Contact forces" shows the force of the plate on the ball. It lasts 1.2 ms and reaches 8 kN. In "Velocities", the ball goes
from -20 to 6.8 m/s: the plate returns 12 % of the energy and keeps the rest as a dent. It sinks 9.4 mm at most.

| | OpenCourant | Expected |
|---|---|---|
| Impulse of the contact (kN·ms) | 6.856 | 6.851, the change of momentum of the ball |

## Try
- Give the ball a sideways velocity, Vx = 10 m/s, and change the friction.
- Remove the rigid body: the ball now deforms, and the run takes longer.
