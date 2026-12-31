# User guide

## Workflow
1. Draw or import the parts: mid-surfaces for shells, volumes for solids.
2. Create one group per part, plus any you need for supports, loads, contacts, velocities, masses and walls.
3. Fill in the data tree.
4. Mesh with linear triangles or quadrilaterals (shells), tetrahedra or hexahedra (solids). If you change the groups after meshing, mesh again.
5. Save the model and choose **Calculate > Calculate** (F5).
6. When it finishes, choose **Files > Postprocess**.

## Data tree
| Section | What you enter | Notes |
|---|---|---|
| Units | geometry unit | starts as mm. Check it before running |
| Analysis | end time, threads | |
| Materials | behaviour, density, E, Poisson, a, b, n | Johnson-Cook: stress = a + b · (plastic strain)^n. Duplicate "Steel" to create another. Elastic: only density, E and Poisson |
| Properties | shell: thickness, integration points; solid: type of hexahedron | duplicate "Shell" for another thickness |
| Shell parts, Solid parts | group, property, material | every element must be in exactly one Part |
| Curves | pairs of time (ms) and factor | `0 0; 2 1` rises from 0 to 1 in 2 ms and stays at 1 |
| Constraints and loads > Fixed | displacements and rotations to fix | solids have no rotations |
| Constraints and loads > Imposed velocity | direction, value, curve | velocity = value x curve |
| Constraints and loads > Force | total or per node, direction, value, curve | the total is shared equally between the nodes |
| Contacts > Contact surface | nodes that touch it, friction, gap | see below |
| Rigid bodies > Rigid body | group, added mass | see below |
| Initial conditions > Velocity | Vx, Vy, Vz of the group | |
| Masses > Added mass | total mass of the group, or mass of each node | the total is shared equally between the nodes |
| Rigid walls > Rigid plane | point, normal, search distance | infinite, fixed, frictionless plane |
| Output | intervals and fields | displacement is always saved |

For a rigid wall, the group holds the nodes that may touch it, and the normal points towards the part. Nodes closer than
the search distance are also included.

**Contact.** The group is a surface: shells, or faces of solids. In "Nodes that touch it", choose the group on the other
side, or leave "(itself)" for the folds of one part. With gap 0, OpenCourant computes the distance at which contact starts.

**Rigid bodies.** All the nodes of the group move together. To fix, push or move the body, use **the same group** in
Constraints and loads. A rigid body cannot touch a rigid wall, and the model needs at least one deformable part.

## Example: tube against a wall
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
Linux, 73.3 mm, 0.95 and 0.54 GPa. `tests/test_problemtype_guide.py` runs this same example without windows.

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
| `<case>T01` | wall time histories, in the solver's format; GiD does not read them |
| `<case>A001`, `A001.vtk`... | one result step each; they can be deleted after the run |
| `<model>.post.msh`, `<model>.post.res` | results for GiD |
| `<model>.log`, `.err`, `.warn` | output, errors and warnings of the run |

## Common problems
| Message | What to do |
|---|---|
| OpenCourant was not found | Select its folder in **Calculate > OpenCourant folder...** |
| N mesh elements are not in any Part | Add their surfaces or volumes to a group used in Shell parts or Solid parts |
| Element N is in two Parts | A surface or volume is in two groups used in Parts: remove it from one |
| Part ... has no elements / Group ... has no nodes | Mesh again: the group changed after meshing |
| Node N of ... belongs to rigid body ... | Use the group of the rigid body, or leave its nodes out of the group |
| All the nodes are in rigid bodies | Leave at least one deformable part |
| Curve ... | Write pairs separated by `;`, with times that start at 0 and increase |
| The mesh is quadratic | Choose **Mesh > Quadratic type > Normal** and mesh again |
| The Starter reported errors | See `<case>_0000.out`, where the solver gives the reason |
| The Engine did not finish properly | See `<case>_0001.out` |
