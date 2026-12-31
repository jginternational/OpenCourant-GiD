# Phase 3: examples, help and installation

Version 0.3. The problemtype can be installed from a zip, has its own menu with three examples and the user guide, and
asks for the OpenCourant folder the first time it is needed.

## What it adds
- **OpenCourant** menu: Examples, OpenCourant folder... and User guide. The folder option is no longer in Calculate.
- Three examples (`scripts/examples.tcl`): tube against a wall, steel bar in tension, ball against a plate.
- `help/guide.html`, built from [guide.md](guide.md) with `tools/build_help.py`.
- `tools/make_release.py` makes the zip for installation.
- The first calculation asks for the OpenCourant folder and then goes on.

## Contact with gap 0
`/INTER/TYPE7` is now written with `Igap` = 1 when the gap is 0. With the solver's default, contact on a face of a solid
ignored the thickness of the shells: the ball reached the mid-surface of the plate instead of its face. Now it stops at
half the thickness (0.998 mm in a plate of 2 mm). A gap given by the user is written as before.

Defining the same contact in both directions doubles the distance (2 mm in the ball example): one contact is enough.

## Checked (31 December 2026)
On Windows 11 (OpenCourant `latest-20261011`) and Linux (WSL2, Ubuntu 24.04, `latest-20261005`), GiD 18.2.0-IR:
- All the tests in [development.md](development.md). Each example runs with 0 errors and 0 warnings.

| Example | Quantity | Result | Reference |
|---|---|---|---|
| Bar | von Mises (GPa) | 0.3221 to 0.3222 | 0.32215, exact |
| Bar | plastic strain | 0.0425 | 0.04249, exact |
| Ball | distance to the mid-surface of the plate | 0.998 mm | 1 mm, half the thickness |
| Tube | shortening | 73.9 mm (Windows) | none: only that it does not change |

- With windows, on Windows: menu, ball example, folder dialog in the first calculation, calculation from the menu and
  the guide in a browser. In version 0.2: every form of the tree and the results in the postprocessor.
- With windows, on Linux: tree, menu, ball and bar examples, question about unsaved changes, calculation and results.
  There a script answered the folder dialog: its look has not been checked.
- The zip in the user's `problemtypes` folder, on Windows and Linux: GiD finds the problemtype and loads it by its name.
- A model saved with version 0.2 opens in 0.3 and writes the same `.rad` (the tube, which has no contact).

Not checked: other GiD versions, Calculate remote, a native Linux desktop.

## Decisions
- **Where the folder is asked.** In `GiD_Event_BeforeRunCalculation`. `GiD_Event_SelectGIDBatFile` looks like an equivalent
  place, but GiD also raises it when the Calculate menu opens. Its arguments are fixed before
  the folder is known, so the folder goes to `run_case.py` in the variable `OPENCOURANT_FOLDER`.
- **No `.transform` file.** No field has changed its name, so GiD updates the saved models by itself.
- **Examples as scripts, not as saved models.** They are always written for the current version of the tree.
- **MIT licence**, chosen after version 0.3 was finished. The zip includes it.

## Pending
- Publishing the zip as a release.
