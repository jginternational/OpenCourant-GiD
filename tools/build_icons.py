#!/usr/bin/env python3
"""Draws the icons of the problemtype: opencourant.gid/images/*.svg (tree, 18 px) and images/toolbar/*.svg (toolbar and
menu, 24 px: GiD scales them to the size of its theme).

Usage: python tools/build_icons.py [--check]      --check only says whether the icons are up to date

The colours come from the OpenCourant branding (https://github.com/OpenCourant/branding): its green, and a slate that is
its navy lightened until it reads on both the light and the dark theme of GiD. Amber marks what moves or pushes.
The drawings are ours: no file of the branding is copied.

GiD draws the icons with tksvg: only paths, circles and rectangles, plain colours and fill-opacity (no CSS, no text,
no #RRGGBBAA). GiD caches the tree icons until it restarts.
"""
import sys
from pathlib import Path

IMAGES = Path(__file__).resolve().parents[1] / "opencourant.gid" / "images"
GREEN, NAVY, SLATE, AMBER, WHITE = "#10B981", "#1E2A36", "#7B8A9B", "#F59E0B", "#FFFFFF"


def path(d, color=SLATE, width=2.0, fill=None, opacity=0.28):
    """Stroked line; with fill, the inside is tinted with that colour"""
    inside = f'fill="{fill}" fill-opacity="{opacity}"' if fill else 'fill="none"'
    return (f'<path d="{d}" {inside} stroke="{color}" stroke-width="{width}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def shape(d, color, opacity=1.0):
    """Filled shape with its edge rounded by a stroke of the same colour"""
    return (f'<path d="{d}" fill="{color}" fill-opacity="{opacity}" stroke="{color}" stroke-width="1.2" '
            'stroke-linejoin="round"/>')


def circle(x, y, r, color=SLATE, width=2.0, fill=None, opacity=0.28):
    inside = f'fill="{fill}" fill-opacity="{opacity}"' if fill else 'fill="none"'
    return f'<circle cx="{x}" cy="{y}" r="{r}" {inside} stroke="{color}" stroke-width="{width}"/>'


def dot(x, y, r, color=GREEN):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'


CUBE = "M12 3 L20 7.5 V16.5 L12 21 L4 16.5 V7.5 Z"
CUBE_EDGES = "M4 7.5 L12 12 L20 7.5 M12 12 V21"
CUBE_TOP = "M12 3 L20 7.5 L12 12 L4 7.5 Z"
PLANE = "M3 19 L8 12 H21 L16 19 Z"
FOLDER = "M3 6.5 H9.5 L11.5 9 H21 V19 H3 Z"
WEIGHT = "M7.5 9.5 H16.5 L20 20 H4 Z"
DOWN = "M12 3 V13.5 M8 9.5 L12 13.5 L16 9.5"       # arrow pointing down
HATCH = "M7.5 15.5 L5.5 19.5 M12 15.5 L10 19.5 M16.5 15.5 L14.5 19.5"

ICONS = {
    # --- data tree ---
    "units": path("M2.5 8 H21.5 V16 H2.5 Z", SLATE, 2, SLATE, 0.18)
             + path("M6.5 8 V11 M10.2 8 V12.5 M13.8 8 V11 M17.5 8 V12.5", GREEN, 1.8),
    "analysis": circle(12, 13.5, 7.5) + path("M10 3 H14 M12 3 V6 M18.2 6.8 L19.6 5.4")
                + path("M12 13.5 L15.2 10.3", GREEN, 2.2) + dot(12, 13.5, 1.5),
    "materials": path("M12 3 L21 7.5 L12 12 L3 7.5 Z", GREEN, 2, GREEN) + path("M3 12 L12 16.5 L21 12")
                 + path("M3 16.5 L12 21 L21 16.5"),
    "material": path("M12 5.5 L21 10 L12 14.5 L3 10 Z", GREEN, 2, GREEN) + path("M3 14.5 L12 19 L21 14.5"),
    "properties": path("M3 6 H21 M3 12 H21 M3 18 H21") + dot(8.5, 6, 2.7) + dot(15.5, 12, 2.7) + dot(10.5, 18, 2.7),
    "shell-property": path("M3 12 L8 7 H21 L16 12 Z", SLATE, 2, SLATE, 0.18) + path("M3 12 V16 H16 V12 M16 16 L21 11 V7")
                      + path("M6.5 14 H12.5", GREEN, 2.2),
    "solid-property": path(CUBE) + path(CUBE_EDGES, GREEN, 2),
    "shell": path("M3.5 18 L8 6 H20.5 L16 18 Z", GREEN, 2, GREEN)
             + path("M5.8 12 H18.2 M9.7 18 L14.2 6", GREEN, 1.5),
    "solid": path(CUBE_TOP, GREEN, 2, GREEN, 0.4) + path("M4 7.5 V16.5 L12 21 L20 16.5 V7.5 M12 12 V21", GREEN),
    "beam": path("M4 19 L20 5", GREEN, 4) + dot(4.5, 18.5, 2.6, SLATE) + dot(19.5, 5.5, 2.6, SLATE),
    "beam-property": path("M5 4.5 H19 M5 19.5 H19", SLATE, 3) + path("M12 4.5 V19.5", GREEN, 3),
    "spring": path("M12 2.5 V5.5 L17 7.5 L7 11 L17 14.5 L7 18 L12 19.5 V21.5", GREEN, 2.1),
    "spring-property": path("M4 3.5 H20 M4 20.5 H20") + path("M12 3.5 V6 L16.5 8 L7.5 11 L16.5 14 L7.5 17 L12 18.5 V20.5", GREEN),
    "curves": path("M4 3.5 V20 H20.5") + path("M7 17 C12 17 11.5 7.5 19.5 6.5", GREEN, 2.2),
    "curve": path("M3.5 18.5 L9 9.5 L14 13.5 L20.5 5", GREEN, 2.2) + dot(9, 9.5, 2.3, SLATE) + dot(14, 13.5, 2.3, SLATE),
    "loads": path("M3 12 H21", GREEN, 2.4) + path("M6.5 13.5 L10 19.5 H3 Z", SLATE, 1.8, SLATE)
             + path("M17 2.5 V9 M14 6.3 L17 9.3 L20 6.3", AMBER, 2.2),
    "fixed": path("M12 5.5 L17.5 15.5 H6.5 Z", SLATE, 2, SLATE) + path("M4 15.5 H20") + path(HATCH, SLATE, 1.6)
             + dot(12, 5.5, 2.6),
    "impvel": dot(5.5, 12, 2.8) + path("M10.5 12 H21 M17 8 L21 12 L17 16", AMBER, 2.2)
              + path("M9 6.5 H14 M9 17.5 H14", SLATE, 1.8),
    "force": path(DOWN, AMBER, 2.3) + path("M4 18.5 H20", GREEN, 2.6) + dot(12, 18.5, 2.6),
    "pressure": path("M5 4 V13 M2.8 10.5 L5 13 L7.2 10.5 M12 4 V13 M9.8 10.5 L12 13 L14.2 10.5 M19 4 V13 M16.8 10.5 L19 13 L21.2 10.5",
                     AMBER, 1.9) + path("M3 18.5 H21", GREEN, 2.8),
    "gravity": circle(12, 7, 4.2, GREEN, 2, GREEN) + path("M12 14 V21 M8.5 17.8 L12 21.2 L15.5 17.8", AMBER, 2.2),
    "contacts": circle(12, 8.5, 5.5, SLATE, 2, SLATE, 0.18) + path("M3 17 H21", GREEN, 2.6)
                + path("M8.5 20.5 H15.5", GREEN, 1.6),
    "contact": path(PLANE, GREEN, 2, GREEN) + dot(6.5, 7.5, 2.2, SLATE) + dot(12, 5, 2.2, SLATE) + dot(17.5, 7.5, 2.2, SLATE),
    "rigid": path(CUBE, SLATE, 2, SLATE, 0.4) + path(CUBE_EDGES, SLATE, 1.6) + dot(12, 12, 2.9),
    "initial": path("M5.5 21 V3.5") + path("M5.5 4.5 H19 L15.5 8.75 L19 13 H5.5", GREEN, 2, GREEN),
    "velocity": dot(6, 18, 3, SLATE) + path("M9.5 14.5 L19.5 4.5 M12.5 4.5 H19.5 V11.5", AMBER, 2.3),
    "masses": path(WEIGHT, SLATE, 2, SLATE, 0.4) + circle(12, 6, 2.6),
    "mass": path(WEIGHT, GREEN, 2, GREEN) + circle(12, 6, 2.6, GREEN),
    "walls": path("M7.5 3 V21") + path("M7.5 6.5 L3.5 9.5 M7.5 11.5 L3.5 14.5 M7.5 16.5 L3.5 19.5", SLATE, 1.6)
             + path("M21 12 H11.5 M15 8.5 L11.5 12 L15 15.5", AMBER, 2.2),
    "wall": path(PLANE, SLATE, 2, SLATE) + path("M12 15.5 V4 M8.8 7.2 L12 4 L15.2 7.2", GREEN, 2.2),
    "output": path("M3 20.5 H21") + shape("M5 13 H8 V17.5 H5 Z", GREEN, 0.55) + shape("M10.5 8.5 H13.5 V17.5 H10.5 Z", GREEN, 0.8)
              + shape("M16 4.5 H19 V17.5 H16 Z", GREEN),
    "history": path("M3.5 3.5 V20.5 H21") + path("M6.5 15 C9 4 11.5 4 13.5 11 C15 16 17.5 15 20 9", GREEN, 2.1),
    "group": path("M4 7.5 H9.5 L11.5 10 H20 V18.5 H4 Z", SLATE, 1.8, SLATE, 0.22),
    # --- menu and toolbar ---
    "tree": path("M6 5 V18 H11 M6 11.5 H11") + shape("M3.5 3 H10.5 V6.5 H3.5 Z", GREEN)
            + shape("M12.5 9.8 H20 V13.2 H12.5 Z", SLATE) + shape("M12.5 16.3 H20 V19.7 H12.5 Z", SLATE),
    "mesh": shape("M9.33 9.33 H14.67 V14.67 H9.33 Z", GREEN, 0.9)
            + path("M4 4 H20 V20 H4 Z M4 9.33 H20 M4 14.67 H20 M9.33 4 V20 M14.67 4 V20", SLATE, 1.7),
    "calculate": shape("M7 4.5 L19.5 12 L7 19.5 Z", GREEN),
    "log": path("M5.5 3 H14.5 L18.5 7 V21 H5.5 Z M14.5 3 V7 H18.5", SLATE, 1.8)
           + path("M8.5 11.5 H15.5 M8.5 14.5 H15.5 M8.5 17.5 H12.5", GREEN, 1.8),
    "guide": path("M12 6.5 C9.5 4.5 6 4.5 3 5.5 V19 C6 18 9.5 18 12 20 C14.5 18 18 18 21 19 V5.5 C18 4.5 14.5 4.5 12 6.5 Z",
                  SLATE, 1.9, SLATE, 0.15) + path("M12 6.5 V20", GREEN, 2.2),
    "folder": path(FOLDER, SLATE, 1.9, SLATE, 0.2) + path("M9 14 H15", GREEN, 2.2),
    "examples": path("M8.5 4 H20 V15.5", GREEN) + path("M4 8.5 H15.5 V20 H4 Z", SLATE, 2, SLATE, 0.2),
    "example-tube": path("M6 21 V8 L10 4.5 H18.5 V17.5 L14.5 21 Z M6 8 H14.5 V21 M14.5 8 L18.5 4.5", GREEN, 1.8, GREEN, 0.2)
                    + path("M2.5 21.5 H21.5"),
    "example-bar": path("M8.5 8.5 H15.5 V21 H8.5 Z", GREEN, 2, GREEN) + path("M12 7.5 V2.5 M9.3 5 L12 2.3 L14.7 5", AMBER, 2.1),
    "example-ball": circle(12, 8.5, 5.5, SLATE, 2, SLATE, 0.4) + path("M3 17.5 H21", GREEN, 2.6),
    "example-frame": path("M5 20.5 L7.5 5.5 H20.5 L18 20.5", GREEN, 2.4) + path("M2.5 21 H7.5 M15.5 21 H20.5"),
    "example-springs": path("M4 3 H20") + path("M8 3 V5 L10.5 6.5 L5.5 8.5 L10.5 10.5 L8 12 V13 M16 3 V5 L18.5 6.5 L13.5 8.5 L18.5 10.5 L16 12 V13", GREEN, 1.7)
                       + path("M5 13.5 H19 V21 H5 Z", SLATE, 2, SLATE, 0.4),
    "example-pulse": path("M6 2.5 V9.5 M3.8 7.2 L6 9.6 L8.2 7.2 M12 2.5 V11.5 M9.8 9.2 L12 11.6 L14.2 9.2 M18 2.5 V9.5 M15.8 7.2 L18 9.6 L20.2 7.2",
                          AMBER, 1.8) + path("M3 15 C8 15 9 19 12 19 C15 19 16 15 21 15", GREEN, 2.6),
    "example-break": path("M2.5 8.5 H7 L8.5 11.5 M21.5 8.5 H17 L15.5 11.5", GREEN, 2.6) + circle(12, 16, 4.6, SLATE, 2, SLATE, 0.4)
                     + path("M12 2.5 V7", AMBER, 2.1),
    # --- problemtype in the GiD browser: a ball denting a plate ---
    "ico": (f'<rect x="1" y="1" width="22" height="22" rx="5.5" fill="{NAVY}"/>'
            + circle(12, 9.5, 4.6, WHITE, 2.2)
            + path("M4.5 16 H7 C9.5 16 9.5 19 12 19 C14.5 19 14.5 16 17 16 H19.5", GREEN, 2.4)),
}
# the ones that the toolbar and the menu use (scripts/gui.tcl)
TOOLBAR = ["tree", "materials", "properties", "shell", "solid", "loads", "contacts", "mesh", "calculate", "log", "guide",
           "folder", "examples", "example-tube", "example-bar", "example-ball",
           "example-frame", "example-springs", "example-pulse", "example-break"]
# the ones that nothing uses at 18 px
ONLY_TOOLBAR = ["tree", "mesh", "calculate", "log", "guide", "folder", "examples", "example-tube", "example-bar", "example-ball",
                "example-frame", "example-springs", "example-pulse", "example-break"]


def build():
    """relative name -> contents of each file of the images folder"""
    def svg(size, body):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24">'
                f"{body}</svg>\n").encode()
    files = {f"{name}.svg": svg(18, body) for name, body in ICONS.items() if name not in ONLY_TOOLBAR}
    files.update({f"toolbar/{name}.svg": svg(24, ICONS[name]) for name in TOOLBAR})
    return files


if __name__ == "__main__":
    files = build()
    # git may check the icons out with Windows line ends
    current = {p.relative_to(IMAGES).as_posix(): p.read_bytes().replace(b"\r\n", b"\n") for p in IMAGES.rglob("*.svg")}
    if "--check" in sys.argv:
        same = current == files
        print("ok  the icons are up to date" if same else "BAD the icons are out of date: run tools/build_icons.py")
        sys.exit(0 if same else 1)
    for name in current.keys() - files.keys():
        (IMAGES / name).unlink()
    for name, data in files.items():
        (IMAGES / name).parent.mkdir(parents=True, exist_ok=True)
        (IMAGES / name).write_bytes(data)
    print(f"{len(files)} files of {len(ICONS)} icons")
