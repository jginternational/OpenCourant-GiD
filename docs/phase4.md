# Phase 4: look of the interface

Version 0.4. The data tree, the menu and a new toolbar have icons, and the user guide has the colours of OpenCourant.
No calculation data changes: the `.rad` files are the same as in 0.3.

## What it adds
- An icon for every branch of the data tree and for the groups assigned to it (`icon` and `groups_icon` in the `.spd`).
- **OpenCourant bar** (`scripts/gui.tcl`): data tree; Materials, Properties, Shell parts, Solid parts, Constraints and
  loads, Contacts; mesh, calculate, output of the calculation; user guide.
- Icons in the OpenCourant menu, and the icon of the problemtype in **Data > Problem type**.
- `tools/build_icons.py` draws all of them in `opencourant.gid/images/`. `tests/test_icons.py` checks them without GiD.
- The guide (`help/guide.html`) has a header and the same colours, in light and dark. Its screenshot is new.

## Colours
From the [OpenCourant branding](https://github.com/OpenCourant/branding) (CC BY-SA 4.0):

| Colour | Value | Use |
|---|---|---|
| Green | `#10B981` | the part or the thing the icon is about |
| Navy | `#1E2A36` | only as the background of the problemtype icon and the text of the guide: it does not read on the dark theme |
| Slate | `#7B8A9B` | the navy, lightened until it reads on both themes: structure and secondary lines |
| Amber | `#F59E0B` | ours, not from the branding: what moves or pushes (velocity, force) |

## Checked (31 December 2026)
On Windows 11, GiD 18.2.0-IR:
- `tests/test_icons.py`, `tests/test_problemtype_windows.py` and the rest of the tests in [development.md](development.md).
- Looked at, in a normal GiD session with the user's preferences: tree, toolbar and example with the light theme
  (GiD_white_vectorial). Tree and toolbar with the dark theme (GiD_black), with GiD started by the tests.
- A model saved with version 0.3 opens in 0.4 with the icons and the same data.
- The guide in a browser, light.

Not checked: the open menu with its icons (only that GiD loads them at its size), the icon in the problemtype browser,
the guide in a dark browser, themes at sizes other than the default, Linux.

## Decisions
- **Our own drawings, in the colours of OpenCourant.** No file of the branding repository is included: its logo is
  CC BY-SA 4.0, and that licence does not cover the trademark. Including the official mark needs an explicit decision.
- **One set of icons for both themes**, in mid tones, instead of a light set and a dark set: the tree reads the icons by
  name from a single folder.
- **Simple SVG.** GiD draws them with tksvg: paths, circles and rectangles, plain colours and `fill-opacity`. It ignores
  CSS, text and `#RRGGBBAA` colours without any message.
- **Version raised to 0.4** although no field changes: saved models keep their own copy of the tree, and GiD only
  adds the icons to it when the version changes.
- **The buttons select their branch from our code.** In GiD 18.2, `open_conditions menu -select_xpath` opens a first-level
  branch but selects its last child.
- When GiD starts minimised (`-n2`, as the tests do) with the light theme, the toolbar exists but is not laid out. In a
  normal session it is.
