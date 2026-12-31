# 2. Frame of beams

A frame of steel tube is pushed sideways. You learn to use beams, to choose their section, and to get a static answer from a
program that always calculates in time.

**Model:** `frame.gid` ([how to open and run it](../README.md#open-and-run-an-example)). It takes about 10 seconds.

## The problem
Two columns 1000 mm high and a beam of 1500 mm, of round tube 60 mm across and 3 mm thick, with the feet clamped. A force of
5 kN pushes one corner.

## The data
| Group | Section of the tree | Values |
|---|---|---|
| `frame` (3 lines) | Beam parts | property Beam, material Steel, direction of the height 0,1,0 |
| `feet` (2 points) | Constraints and loads > Fixed | the three displacements and the three rotations |
| `corner` (1 point) | Constraints and loads > Force | direction X, 5 kN, curve Slow |
| `corner` | Output > Curves of a group | Displacement |
| `feet` | Output > Curves of a group | only Reaction force |

- **Section:** in Properties > Beam, section Tube, diameter 60 mm, wall thickness 3 mm. There are also circles, rectangles
  and General, where you enter the area and the inertias.
- **Direction of the height:** how the section is turned about the beam. It matters for rectangles: the height points that
  way. It can be any direction that is not parallel to the beam. For a round tube it changes nothing, but the program needs one.
- **Curve `Slow`:** `0 0; 200 1`. The force grows during 200 ms. The frame sways in about 22 ms: with a force that grows much
  more slowly than that, it hardly vibrates.
- **Analysis:** end time 250.1 ms, 1 thread. Small models run faster with one thread.
- **Mesh:** 20 divisions per line. Each element is a straight beam.

## The results
![Displacement of the frame, drawn 30 times larger](result.png)

The displacements are drawn 30 times larger (**Window > View results**, factor of the deformation).

![Displacement of the corner over time](curves.png)

The displacement follows the force, with a small oscillation, and stays at 7.4 mm once the force stops growing.

| After loading, mean value | OpenCourant | Exact |
|---|---|---|
| Displacement of the corner (mm) | 7.37 | 7.26 |
| Reaction of the feet in X (kN) | -5.00 | -5 |

The exact value is the classic formula for a frame, which ignores that beams also deform by shear and by stretching.
OpenCourant includes both, so it moves 1.6 % more.

## Try
- Use the curve `0 1; 1 1` (sudden force): the corner reaches about twice the displacement.
- Change the section to Rectangle, 30 x 60 mm, and compare the directions 0,1,0 and 1,0,1.
