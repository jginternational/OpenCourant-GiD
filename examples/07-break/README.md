# 7. Ball through a plate

The ball of chapter 6, faster and against a thinner plate, goes through it. You learn to make a material that breaks.

**Model:** `break.gid` ([how to open and run it](../README.md#open-and-run-an-example)). It takes about 6 seconds.

## The problem
The same ball, 40 mm across, hits a plate of 200 x 200 x 1 mm at 100 m/s.

## The data
The groups are the ones of [chapter 6](../06-ball/README.md#the-data). Only this changes:

| Section of the tree | Value |
|---|---|
| Properties > Shell | thickness 1 mm |
| Initial conditions > Velocity | Vz = -100 m/s |
| Materials > Steel | **failure strain 0.3**, c = 0.02 |
| Analysis, Output | end time 1.01 ms; results every 0.05 ms, curves every 0.005 ms |
| Mesh | 50 divisions per side: elements of 4 mm |

**Failure strain:** an element that reaches this plastic strain is deleted. It stops resisting, and GiD no longer colours it.
With 0, the material never breaks. It works for shells, solids and beams.

## The results
![Plastic strain of the plate at 0.4 ms, with the hole](result.png)

The white gaps are the broken elements: 27 of 2500.

![Velocity of the ball](curves.png)

The ball slows from 100 to 90 m/s while it goes through, and then keeps a constant velocity.

| | OpenCourant | Expected |
|---|---|---|
| Impulse of the contact (kN·ms) | 2.53 | 2.48, the change of momentum of the ball |

The 2 % comes from how the solver adds up the contact force when the time step drops suddenly. With half the time step it is
1 %. The velocity of the ball does not have this error.

## Before you trust a model that breaks
- **The result depends on the mesh.** Smaller elements reach the failure strain sooner. Fit the failure strain to a test,
  with the element size that you will use.
- The failure strain is the same in tension, compression and shear. Real metals resist compression much better.
- Deleted elements take their energy with them. Check "Energy error".

## Try
- Mesh the plate with 25 and with 75 divisions, and compare the final velocity.
- Raise the failure strain to 0.6, or the thickness to 2 mm, and see how much more the ball slows down.
