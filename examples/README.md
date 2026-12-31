# Examples: the user manual by use case

Seven small models, ready to open and run. Each chapter teaches one use of the program, from the simplest to the most
complete. They take between 2 and 20 seconds to run.

| Chapter | You learn to | Checked against |
|---|---|---|
| [1. Bar in tension](01-bar/README.md) | make a first solid model: part, material, supports, imposed velocity, reaction force | exact solution |
| [2. Frame of beams](02-frame/README.md) | use beams, sections, and a force applied slowly | exact solution |
| [3. Block on springs](03-springs/README.md) | use springs, damping and gravity | exact solution |
| [4. Tube against a wall](04-tube/README.md) | make a crash: shells, initial velocity, added mass, rigid wall, energies | momentum balance |
| [5. Pressure pulse on a plate](05-pulse/README.md) | apply a pressure that changes in time, with strain rate effects | momentum balance |
| [6. Ball against a plate](06-ball/README.md) | use contact and rigid bodies | momentum balance |
| [7. Ball through a plate](07-break/README.md) | make a material that breaks | momentum balance |

## Open and run an example
You need the problem type and OpenCourant installed ([how](../README.md#installation)).

1. Copy the `.gid` folder of the example wherever you like: the results are saved inside it.
2. In GiD, choose **Files > Open** and select that folder, for example `bar.gid`. It opens with its data and its mesh.
3. Choose **Calculate > Calculate** (F5). The first time, GiD asks for the OpenCourant folder.
4. When it finishes, press **Postprocess**.

The same models are in the menu **OpenCourant > Examples**, which draws them from scratch.

## See the results
- **On the model.** Choose the result in **View results > Contour fill**, and the step in **View results > Default
  analysis/step**. To see the model deformed, use **Window > View results**. To animate it, **Window > Animate**.
- **Curves over time.** Choose **Window > View graphs** (Ctrl-g). The list at the top left of that window has one entry per
  kind of curve: Energies, Displacements, Reaction forces...

| Curves | When they exist |
|---|---|
| Energies, Energy error | always |
| Wall forces, Contact forces, Spring forces, Spring elongations | when the model has walls, contacts or springs |
| Displacements, Velocities, Reaction forces | for the groups in **Output > Curves of a group** |

**Look at the energies first.** The total energy must equal what the model had at the start plus the work of the loads.
"Energy error" is the difference, in %. In these examples it is below 0.5 %. Above 10 % the program warns you when the run
ends: do not trust those results.

## Build your own
Each chapter lists the groups, the data and the mesh, so you can build the model again by hand. To make a variant, open the
example, save it with another name, change it, and mesh again if you changed the geometry, the groups or the mesh size.
The [user guide](../docs/guide.md) explains every section of the data tree.
