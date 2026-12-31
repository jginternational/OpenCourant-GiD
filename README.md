# GiD problemtype for OpenCourant

Prepares shell and solid models in [GiD](https://www.gidsimulation.com), runs them with
[OpenCourant](https://github.com/OpenCourant/OpenCourant) (explicit FEM, a community fork of OpenRadioss) and opens the
results in the GiD postprocessor.

![Square tube against a rigid wall: plastic strain at 10 ms](docs/img/tube.png)

**Version 0.2, in development.**

## What it includes
- Shells with 3 and 4 nodes, tetrahedra and hexahedra, all linear, organised in Parts (group + property + material).
- Johnson-Cook material, without strain rate or temperature effects, and elastic material.
- Fixed supports, imposed velocities and forces that follow a curve in time.
- Contact between parts and self-contact, with friction. Rigid bodies.
- Initial velocity, added mass (total or per node) and flat rigid walls.
- Input in any GiD unit; the model is always written in kg, mm and ms.
- Results: displacement, velocity, von Mises stress, plastic strain and contact forces.

## Requirements
- GiD 18.2 or later (tested with 18.2.0-IR).
- OpenCourant for your system, from its [releases page](https://github.com/OpenCourant/OpenCourant/releases)
  (tested with `latest-20261005` and `latest-20261011`). It is not distributed here.

You do not need to install Python: the one bundled with GiD is used (on Linux, the system `python3` if GiD's is not found).

## Installation
1. Unzip OpenCourant wherever you like.
2. Download this repository and copy the `opencourant.gid` folder into GiD's `problemtypes` folder.
3. In GiD, choose the problem type in **Data > Problem type > opencourant**.
4. In **Calculate > OpenCourant folder...**, select the folder that contains `exec` and
   `hm_cfg_files`. It is remembered for later sessions.

The [user guide](docs/guide.md) explains the data tree and builds the tube in the picture step by step.

## What has been tested
| | Windows 11 | Linux (Ubuntu 24.04) |
|---|---|---|
| Calculation and conversion of results | yes | yes |
| Building, writing, running and reading results in GiD, without windows | yes | yes |
| Using the GiD windows | no | no |

## Documentation
- [User guide](docs/guide.md): data tree, example, files and common problems.
- [Development and tests](docs/development.md): how it works and how to run the tests.
- [Design and phases](docs/design.md), [verified .rad format](docs/rad_format.md).
- Reports: [phase 0, calculation chain](docs/phase0_windows.md); [phase 1, shell problemtype](docs/phase1.md);
  [phase 2, solids, loads and contact](docs/phase2.md).

## Licence
This repository does not declare a licence yet. OpenCourant is a separate program, licensed under AGPL v3.
