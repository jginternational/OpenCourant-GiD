# GiD problemtype for OpenCourant

Prepares shell and solid models in [GiD](https://www.gidsimulation.com), runs them with
[OpenCourant](https://github.com/OpenCourant/OpenCourant) (explicit FEM, a community fork of OpenRadioss) and opens the
results in the GiD postprocessor.

![Square tube against a rigid wall: plastic strain at 10 ms](docs/img/tube.png)

**Version 0.5, in development.** New here? Start with the [examples](examples/README.md): seven models ready to open and run, each with its chapter.

## What it includes
- Shells with 3 and 4 nodes, tetrahedra, hexahedra and beams, all linear, organised in Parts (group + property + material). Springs.
- Johnson-Cook material, with strain rate and failure and without temperature effects, and elastic material.
- Fixed supports, gravity, and imposed velocities, forces and pressures that follow a curve in time.
- Contact between parts and self-contact, with friction. Rigid bodies.
- Initial velocity, added mass (total or per node) and flat rigid walls.
- Input in any GiD unit; the model is always written in kg, mm and ms.
- Seven examples and the user guide, in the OpenCourant menu. A toolbar for the usual steps, and icons in the data tree.
- Results: displacement, velocity, von Mises stress, plastic strain and contact forces.
- Curves over time: energies, forces on walls, contacts, springs and supports, displacement and velocity of any group.

## Requirements
- GiD 18.2 or later (tested with 18.2.0-IR).
- OpenCourant for your system, from its [releases page](https://github.com/OpenCourant/OpenCourant/releases)
  (tested with `latest-20261005` and `latest-20261011`). It is not distributed here.

You do not need to install Python: the one bundled with GiD is used (on Linux, the system `python3` if GiD's is not found).

## Installation
1. Unzip OpenCourant wherever you like.
2. Download this repository and copy the `opencourant.gid` folder into one of these folders. If the folder does not exist,
   create it.
   - Only for you, without administrator rights: `%APPDATA%\GiD\18.2.0-IR\problemtypes` on Windows,
     `~/.gid/18.2.0-IR/problemtypes` on Linux, with the number of your GiD version.
   - For everyone: the `problemtypes` folder of the GiD installation, on Windows or Linux.
3. In GiD, choose the problem type in **Data > Problem type > opencourant**.
4. Try it: **OpenCourant > Examples > Tube against a wall**, save the model and choose **Calculate > Calculate**. The first
   time, GiD asks for the OpenCourant folder, the one that contains `exec` and `hm_cfg_files`, and remembers it.

The [user guide](docs/guide.md) explains the data tree and builds the tube in the picture step by step.

## What has been tested
| | Windows 11 | Linux (Ubuntu 24.04) |
|---|---|---|
| Calculation and conversion of results | yes | yes |
| Building, writing, running and reading results in GiD, without windows | yes | yes |
| Using the GiD windows | yes | yes, except the folder dialog |

## Documentation
- [Examples](examples/README.md): the user manual by use case.
- [User guide](docs/guide.md): data tree, example, files and common problems.
- [Development and tests](docs/development.md): how it works and how to run the tests.
- [Design and phases](docs/design.md), [verified .rad format](docs/rad_format.md).
- Reports: [phase 0, calculation chain](docs/phase0_windows.md); [phase 1, shell problemtype](docs/phase1.md);
  [phase 2, solids, loads and contact](docs/phase2.md); [phase 3, examples, help and installation](docs/phase3.md);
  [phase 4, look of the interface](docs/phase4.md); [phase 5, curves, more loads, beams and examples](docs/phase5.md).

## Licence
[MIT](LICENSE): free to use, change and distribute, without any warranty. OpenCourant is a separate program, licensed under AGPL v3.
