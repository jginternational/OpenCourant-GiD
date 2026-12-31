# 3. Block on springs

A steel block hangs from four springs and is released. You learn to use springs, damping and gravity.

**Model:** `springs.gid` ([how to open and run it](../README.md#open-and-run-an-example)). It takes about 4 seconds.

## The problem
A steel cube of 100 mm (7.8 kg) hangs from four vertical springs, each of 5 N/mm and with a damping of 10 N·s/m. At the start
the springs are not stretched: the block falls, bounces and settles.

## The data
| Group | Section of the tree | Values |
|---|---|---|
| `block` (volume) | Solid parts | property Solid, material Steel |
| `springs` (4 lines) | Springs | property Spring |
| `hooks` (4 upper points) | Constraints and loads > Fixed | the three displacements |
| `block` | Constraints and loads > Gravity | direction Z, -9.81 m/s² |
| `block` | Output > Curves of a group | Displacement |

- **Spring:** in Properties > Spring, stiffness 0.005 kN/mm, damping 10 kg/s (the same as 10 N·s/m) and mass 0.001 kg. The
  solver needs a mass, however small, to compute the time step.
- **One line, one spring.** Mesh each line with **one** element (**Mesh > Structured > Lines**, 1 division). Two elements
  would be two springs in a row, half as stiff and with a loose node between them; the program detects it and tells you.
- A spring pulls and pushes only along its line. It has no material.
- **Analysis:** end time 300.1 ms, 1 thread.

## The results
![The block and its springs at 150 ms](result.png)

![Displacement of the block over time](curves.png)

The block falls 7.1 mm in 62 ms and bounces around 3.8 mm, a little less each time. That is where it will settle: weight
divided by stiffness, 7.8 · 9.81 / 20 = 3.8 mm. The curve matches the exact solution of a damped oscillator within 0.002 mm.

"Spring forces" and "Spring elongations" show the mean of the four springs.

## Try
- Raise the damping to 200 kg/s: the block no longer bounces.
- Remove two springs on the same side from the group `springs`, delete their lines and mesh again: the block tilts.
