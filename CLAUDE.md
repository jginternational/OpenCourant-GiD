# GiD problemtype for OpenCourant

Answer the user in Spanish. Everything in the repository is in English: code, comments, messages, documentation, commits.

## Goal
CustomLib problemtype (`.spd`) that takes a GiD model to OpenCourant (community fork of OpenRadioss, explicit FEM), runs
the calculation and loads the results in the GiD postprocessor.
Usage: `README.md` and `docs/guide.md`. Tests: `docs/development.md`. Scope and phases: `docs/design.md`. Verified input
format: `docs/rad_format.md`.

## Status (31 December 2026)
- `reference/make_tube.py` writes a case that runs with 0 errors and 0 warnings (Linux and Windows).
- `opencourant.gid/` is the problemtype: shells (phase 1), solids, loads, contact and rigid bodies (phase 2), examples, help
  and installation (phase 3), icons, toolbar and OpenCourant colours (phase 4), curves over time, gravity,
  pressure, failure, beams and springs (phase 5). See `docs/phase1.md` to `docs/phase5.md` for what
  has and has not been checked.
- `examples/` is the user manual by use case. `tools/build_examples.py` makes its models and pictures: run it after changing the tree,
  the icons or `scripts/examples.tcl`. `tests/test_example_models.py` checks them.
- `opencourant.gid/tools/th2grf.py` makes the curves over time. The solver saves forces as impulses: see `docs/rad_format.md`.
- After changing `docs/guide.md`, run `python tools/build_help.py`. `tools/make_release.py` makes the zip.
- The icons are drawn by `tools/build_icons.py` (never edit the `.svg` files); `tests/test_icons.py` checks them without GiD.
  Menu and toolbar: `opencourant.gid/scripts/gui.tcl`.
- `opencourant.gid/tools/run_case.py` chains Starter, Engine, anim_to_vtk and `vtk2gid.py` (Windows and Linux).
  `tools/run_case.sh` does the same on Linux and is what `tests/test_tube.py` uses there.
- `tests/test_launcher.py` tests `run_case.py` and the `.unix.bat` without GiD.
- `tests/test_tube.py` is the regression test, with per-platform references. Run it before and after changing anything.
  The perfect tube is very sensitive to element order and connectivity: see `docs/phase0_windows.md`.
- `tests/test_gid_post.py` and `tests/test_gid_mixed.py` open the `.post.*` files in GiD without windows (18.2.0-IR).
- `tests/test_problemtype_{tube,data,windows,solids,contact,loads}.py` and `tests/test_examples.py` test the problemtype in GiD. `tube` is the exit criterion of
  phase 1. To run a calculation from a script, use `gid.exe -n`: `gid_offscreen` hangs when it launches the `.bat`.
- `tests/test_cards.py`, `tests/test_cards_solid.py` and `tests/test_cards_loads.py` check each card without GiD.

## Environment
- OpenCourant: download from https://github.com/OpenCourant/OpenCourant/releases
  (tested: tag `latest-20261005`, `OpenCourant_linux64.zip`). `OC` variable = extracted folder.
- Solver source (optional): commit 540a60c72eb413598d2d21d13a218571688a958c.
- Windows: `OpenCourant_win64.zip`, tag `latest-20261011`. Development GiD: 18.2.0-IR; `GID` variable = its folder.
- `OC=/path/OpenCourant python3 tests/test_tube.py [FOLDER]`, and then
  `GID=/path/GiD python tests/test_gid_post.py FOLDER`

## Rules
- Before writing a new card, read its definition in `$OC/hm_cfg_files/config/CFG/radiossNNNN/`
  (the FORMAT block of the latest version applies) and add a case that runs without warnings.
- Fixed-width fields: integers 10 columns, reals 20.
- Do not copy models from `qa-tests/` into the problemtype: their headers say CC BY-NC 4.0 (Siemens).
- Do not include OpenCourant binaries or files (AGPL v3) without an explicit decision.

## References
- GiD customization manual (GCM space at gidsimulation.atlassian.net):
  "Writing the input file for calculation", "XML declaration file", "Transform file".
- "Writing the calculation files" (user manual, GUM space, page 2385552636).
- Minimal CustomLib example: https://github.com/jginternational/cmas2d-customlib (from 2017, no licence:
  reference only).
