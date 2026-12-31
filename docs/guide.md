# User guide

![The ball example in GiD, with the OpenCourant toolbar and the data tree on the left](img/window.png)

## First steps
1. Choose the problem type in **Data > Problem type > opencourant**. The data tree opens, and an **OpenCourant** menu and toolbar appear.
2. Open **OpenCourant > Examples > Tube against a wall**. It draws, fills in and meshes a complete model.
3. Save it and choose **Calculate > Calculate** (F5). The first time, GiD asks for the OpenCourant folder: the one that
   contains `exec` and `hm_cfg_files`. To change it later, use **OpenCourant > OpenCourant folder...**
4. When it finishes, press **Postprocess**.

## Workflow with your own model
1. Draw or import the parts: mid-surfaces for shells, volumes for solids.
2. Create one group per part, plus any you need for supports, loads, contacts, velocities, masses and walls.
3. Fill in the data tree.
4. Mesh with linear triangles or quadrilaterals (shells), tetrahedra or hexahedra (solids). If you change the groups after meshing, mesh again.
5. Save the model and choose **Calculate > Calculate** (F5).
6. When it finishes, choose **Files > Postprocess**.

## Toolbar
The OpenCourant bar follows the workflow from top to bottom: show or hide the data tree; go to Materials, Properties,
Shell parts, Solid parts, Constraints and loads or Contacts; generate the mesh, calculate and read the output of the
calculation; open this guide. Like any GiD toolbar, it can be moved or hidden in **Utilities > Tools > Toolbars**.

## Data tree
| Section | What you enter | Notes |
|---|---|---|
| Units | geometry unit | starts as mm. Check it before running |
| Analysis | end time, threads | |
| Materials | behaviour, density, E, Poisson, a, b, n, c, reference strain rate, failure strain | see below. To create another, right-click "Steel" and choose **Copy**. Elastic: only density, E and Poisson |
| Properties | shell: thickness, integration points; solid: type of hexahedron; beam: section; spring: stiffness, damping, mass | for another thickness, copy "Shell" in the same way |
| Shell parts, Solid parts, Beam parts | group, property, material; beams: direction of the height | every element must be in exactly one Part |
| Springs | group of lines, property | mesh each line with one element |
| Curves | pairs of time (ms) and factor | `0 0; 2 1` rises from 0 to 1 in 2 ms and stays at 1 |
| Constraints and loads > Fixed | displacements and rotations to fix | solids have no rotations |
| Constraints and loads > Imposed velocity | direction, value, curve | velocity = value x curve |
| Constraints and loads > Force | total or per node, direction, value, curve | the total is shared equally between the nodes |
| Constraints and loads > Pressure | value, curve | solids: pushes inwards. Shells: pushes against the side that the normal points to |
| Constraints and loads > Gravity | direction, acceleration, curve | starts as -9.81 m/s² in Z. Assign it to every part that weighs |
| Contacts > Contact surface | nodes that touch it, friction, gap | see below |
| Rigid bodies > Rigid body | group, added mass | see below |
| Initial conditions > Velocity | Vx, Vy, Vz of the group | |
| Masses > Added mass | total mass of the group, or mass of each node | the total is shared equally between the nodes |
| Rigid walls > Rigid plane | point, normal, search distance | infinite, fixed, frictionless plane |
| Output | intervals and fields | displacement is always saved |
| Output > Curves of a group | displacement, velocity, reaction force | see [Curves over time](#curves-over-time) |

**Johnson-Cook material.** Stress = (a + b · p^n) · (1 + c · ln(strain rate / reference rate)), where p is the plastic strain.
With c = 0 the strain rate has no effect. An element that reaches the failure strain is deleted; with 0 it never breaks. The
failure strain depends on the size of the elements: fit it to a test ([example](../examples/07-break/README.md)).

**Beams.** The direction of the height says how the section is turned: the height of a rectangle points that way. It cannot be
parallel to the beam. In the section General, Iyy is about the direction of the height and Izz about the direction of the width.

For a rigid wall, the group holds the nodes that may touch it, and the normal points towards the part. Nodes closer than
the search distance are also included.

**Contact.** The group is a surface: shells, or faces of solids. In "Nodes that touch it", choose the group on the other
side, or leave "(itself)" for the folds of one part. With gap 0, OpenCourant computes the distance at which contact starts:

- If the group is a face of a solid, half the thickness of the shells that touch it.
- If the group is a shell, at least its whole thickness. Leave that space between the parts in the geometry.

So between a shell and a solid, the best choice is the face of the solid as the group, and the shell as the nodes that
touch it.

**Rigid bodies.** All the nodes of the group move together. To fix, push or move the body, use **the same group** in
Constraints and loads. A rigid body cannot touch a rigid wall, and the model needs at least one deformable part.

## Curves over time
They open with the results. Choose **Window > View graphs** (Ctrl-g) in the postprocessor, and the kind of curve in the list at the
top left of that window.

| Curves | What they are |
|---|---|
| Energies | internal, kinetic, of contact and total, and the work of the loads |
| Energy error | total energy minus the energy put into the model, in % of the largest energy |
| Wall forces | force on each rigid wall |
| Contact forces | force on the nodes that touch each contact surface, or on the surface: they are equal and opposite |
| Spring forces, Spring elongations | mean of the springs of each group. Positive: stretched |
| Displacements, Velocities | mean of each group in "Curves of a group". For a rigid body, its centre |
| Reaction forces | total force that the supports and the imposed velocities make on the group. It also counts the forces applied to its own nodes |

Look at the energies first. An error above 10 % means that the results are not reliable, and GiD tells you when the run ends.

## Examples
They are in **OpenCourant > Examples**. Each one starts a new model. The same models are in the folder
[examples](../examples/README.md) of the repository, ready to open, with one chapter for each: that is the best place to learn.

| Example | Shows | Result |
|---|---|---|
| Tube against a wall | shells, initial velocity, added mass, rigid wall | the tube folds; explained step by step below |
| Steel bar in tension | solids, planes of symmetry, imposed velocity with a curve | at 1 ms, von Mises stress of 0.322 GPa and plastic strain of 0.0425, the same as the exact solution |
| Ball against a plate | rigid body, contact between a solid and a shell, supports | the plate sinks 9.4 mm and the ball rebounds at 6.8 m/s |
| Frame of beams | beams, force applied slowly | the corner moves 7.4 mm; exact solution without shear, 7.3 mm |
| Block hanging from springs | springs, damping, gravity | the block falls 7.1 mm and bounces, the same as the exact solution |
| Plate under a pressure pulse | pressure, strain rate | the centre stays 16 mm down |
| Ball through a plate | failure | the ball breaks the plate and slows from 100 to 90 m/s |

![Ball against a plate: plastic strain at 1.05 ms](img/ball.png)

## Example step by step: tube against a wall
A square steel tube, 80 x 80 x 240 mm and 1.5 mm thick, with 100 kg on its upper end, hits a wall at 10 m/s.

1. **Geometry.** With **Geometry > Create > Straight line**, join the points `0,0,1`, `80,0,1`, `80,80,1` and `0,80,1`,
   and close the square at the first one. With **Utilities > Copy**, copy the 4 lines with a translation of `0,0,240`,
   extruding surfaces. You get 4 surfaces.
2. **Groups.** `tube`: the 4 surfaces. `end`: the 4 upper lines.
3. **Tree.** Leave anything not listed here as it is.
   - Shell parts: group `tube`, property `Shell`, material `Steel`.
   - Velocity: group `tube`, Vz = -10 m/s.
   - Added mass: group `end`, "Group total", 100 kg.
   - Rigid plane: group `tube`, point 0,0,0, normal 0,0,1, search distance 2 mm.
4. **Mesh.** Quadrilateral elements (**Mesh > Element type > Quadrilateral**) and a structured mesh
   (**Mesh > Structured > Surfaces > Assign number of divisions to surface lines**): 10 divisions on the horizontal lines
   and 30 on the vertical ones. The mesh should have 1240 nodes and 1200 elements.
5. **Run and view the results.** There are 11 steps, from 0 to 10 ms. It takes less than a minute.

On Windows this gives a maximum shortening of 73.9 mm, a plastic strain of 0.95 and a von Mises stress of 0.54 GPa; on
Linux, 73.3 mm, 0.95 and 0.54 GPa. `tests/test_examples.py` runs this same example without windows.

Your values may differ: this tube is perfect, so the way it buckles depends on rounding. Just changing the order of the
elements changes the result by up to 14%; with a 1 mm imperfection this no longer happens ([details](phase0_windows.md)).
There is no self-contact either, so the folds can pass through each other. To avoid it, add a contact on the group `tube`.

## Calculation files
They are in the model folder. The case name is the model name with `_` in place of spaces, accented letters and other
symbols.

| File | Contents |
|---|---|
| `<case>_0000.rad`, `<case>_0001.rad` | input for the Starter (model) and the Engine (control) |
| `<case>_0000.out`, `<case>_0001.out` | Starter and Engine listings |
| `<case>T01`, `<case>T01.csv` | time histories, in the solver's format and as a table |
| `<model>.grf` | curves over time for GiD |
| `<case>A001`, `A001.vtk`... | one result step each; they can be deleted after the run |
| `<model>.post.msh`, `<model>.post.res` | results for GiD |
| `<model>.log`, `.err`, `.warn` | output, errors and warnings of the run |

## Common problems
| Message | What to do |
|---|---|
| OpenCourant was not found | Select its folder in **OpenCourant > OpenCourant folder...** |
| ... is not an OpenCourant folder | Select the folder that contains `exec` and `hm_cfg_files`, from the version for your system |
| N mesh elements are not in any Part | Add their lines, surfaces or volumes to a group used in Shell parts, Solid parts, Beam parts or Springs |
| Element N is in two Parts | A surface or volume is in two groups used in Parts: remove it from one |
| Part ... has no elements / Group ... has no nodes | Mesh again: the group changed after meshing |
| Node N of ... belongs to rigid body ... | Use the group of the rigid body, or leave its nodes out of the group |
| All the nodes are in rigid bodies | Leave at least one deformable part |
| Curve ... | Write pairs separated by `;`, with times that start at 0 and increase |
| Node N only joins springs | Mesh each line of springs with 1 division, or give that node a mass |
| The direction of the height is zero or parallel to element N | Choose another direction in Beam parts |
| The energy balance is off by N% | Do not trust the results. Usual causes: parts that overlap at the start, elements too distorted or too large |
| The mesh is quadratic | Choose **Mesh > Quadratic type > Normal** and mesh again |
| The Starter reported errors | See `<case>_0000.out`, where the solver gives the reason |
| The Engine did not finish properly | See `<case>_0001.out` |
