# Development and tests

## How it works
1. GiD calls `OpenCourant::OnWrite` (`scripts/writing.tcl`), which checks the data and writes the two `.rad` files.
   If something is wrong, it shows a message and cancels the run.
2. `scripts/execution.tcl` passes GiD's Python, the OpenCourant folder, the number of threads and the case name to the
   `.bat`.
3. The `.bat` runs `tools/run_case.py`: Starter, Engine, `anim_to_vtk` for each step, and `tools/vtk2gid.py`.
   Then `th_to_csv` and `tools/th2grf.py`, which writes the curves. If they fail, the results stay and the user gets a warning.
4. When GiD opens the results, `OpenCourant::LoadCurves` (`scripts/execution.tcl`) loads `<model>.grf` and sets its colours.

On Windows, `.win.bat` is interpreted by GiD, not by `cmd`. It supports few constructs (not `%~1`, for example).

The card format is in [rad_format.md](rad_format.md), and the decisions are in [design.md](design.md) and
[phase1.md](phase1.md).

## Tests
Variables: `OC` = OpenCourant folder; `GID` = GiD folder. Python 3 is enough, with no extra packages (tested with 3.11 and
3.12). If you give a `FOLDER`, the calculation files are kept there.

| Test | Needs | Checks |
|---|---|---|
| `tests/test_tube.py [FOLDER]` | OC | the whole chain with the tube in `reference/`, within 2% of each platform's values |
| `tests/test_cards.py` | OC | `/SH3N` and `/ADMAS/1` |
| `tests/test_cards_solid.py [FOLDER]` | OC | the phase 2 cards, with known solutions |
| `tests/test_cards_loads.py [FOLDER]` | OC | the phase 5 cards and their curves, with known solutions |
| `tests/test_launcher.py` | OC | `run_case.py` and, on Linux, `opencourant.unix.bat` with the data GiD passes |
| `tests/test_gid_post.py FOLDER [CASE]` | GID | that GiD reads the results of `test_tube.py` exactly as they are in the VTK files |
| `tests/test_gid_mixed.py` | GID | meshes with several element types |
| `tests/test_problemtype_tube.py [FOLDER]` | GID, OC | the tube built in GiD gives the values of `test_tube.py` |
| `tests/test_examples.py [NAMES] [--keep FOLDER]` | GID, OC | the examples of the menu (`Tube`, `Bar`, `Ball`, `Frame`, `Springs`, `Pulse`, `Break`), their results and their curves; `Tube` is the one in [guide.md](guide.md) |
| `tests/test_example_models.py` | GID | the models of `examples/` open with the installed problemtype and match the menu |
| `tests/test_problemtype_loads.py [FOLDER]` | GID, OC | pressure, gravity, beams, springs, their curves and their messages, with known solutions |
| `tests/test_release.py` | GID | the two zips of `tools/make_release.py` |
| `tests/test_problemtype_data.py` | GID, OC | units, several Parts, error messages, saving and reopening |
| `tests/test_problemtype_solids.py [FOLDER]` | GID, OC | solids, supports, loads, contact and rigid bodies, with known solutions |
| `tests/test_problemtype_contact.py` | GID, OC | self-contact of shells and a rigid body in the tube |
| `tests/test_problemtype_windows.py` | GID | menu, toolbar, tree, icons and unloading of the problemtype, with GiD minimised |
| `tests/test_icons.py` | | the icons: up to date, all found, none left over, and only what GiD can draw |

In PowerShell:
```powershell
$env:OC = "C:\path\OpenCourant"; $env:GID = "C:\path\GiD"
python tests/test_problemtype_tube.py
```
On Linux:
```bash
OC=/path/OpenCourant GID=/path/gid python3 tests/test_problemtype_tube.py
```

The tests start GiD with temporary preferences marked as already configured; otherwise GiD opens its first-run dialog and
waits for the user.

## Examples and help
- The examples are Tcl procs in `opencourant.gid/scripts/examples.tcl`. To add one, write its proc, add it to `models` and
  add its checks to `tests/test_examples.py`. Then add its chapter to `tools/build_examples.py` and write its `README.md`.
- `examples/` is made by `python tools/build_examples.py` (GID and OC): models without results and pictures. Run it after changing
  an example, the tree or its icons: each model keeps its own copy of the tree. It removes the paths of your computer from the models.
- `opencourant.gid/help/` is built from `docs/guide.md`. After changing the guide, run `python tools/build_help.py`.

## Icons, menu and toolbar
- `tools/build_icons.py` draws every icon in `opencourant.gid/images/`: 18 px for the tree, and 24 px in `toolbar/` for
  the toolbar and the menu. Do not edit the `.svg` files: change the script and run it. Colours and limits of the
  drawings are in [phase4.md](phase4.md).
- The tree takes them by name (`icon="name"` in the `.spd`); the menu and the toolbar are in `scripts/gui.tcl`.
- GiD caches the icons of the tree until it restarts. Look at the result with the light and the dark theme.

## Making a release
1. Raise the version in `opencourant.xml` and `opencourant.spd` (both the same) and add a `NewsInVersion`.
2. Run `python tools/make_release.py`. It leaves `output/opencourant-VERSION.zip` and `output/opencourant-examples-VERSION.zip`, only with files that git tracks, and
   stops if the versions differ or the help or the icons are out of date.
3. Run the tests on Windows and Linux.

## Rules
- Before writing a new card, read its definition in OpenCourant's `hm_cfg_files/config/CFG/` and add a case that runs with
  0 errors and 0 warnings.
- Do not copy models from OpenCourant's `qa-tests/` (CC BY-NC 4.0) or include its binaries (AGPL v3).
