#!/usr/bin/env python3
"""The icons of the problemtype, without GiD: up to date, all found, none left over, and drawable by GiD.

Usage: python tests/test_icons.py

GiD draws them with tksvg, which ignores what it does not know without saying anything: see tools/build_icons.py.
"""
import re, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
pt = root / "opencourant.gid"
images = pt / "images"
tree = (pt / "opencourant.spd").read_text(encoding="utf-8") + (pt / "xml/materials.xml").read_text(encoding="utf-8")
gui = (pt / "scripts/gui.tcl").read_text(encoding="utf-8") + (pt / "scripts/examples.tcl").read_text(encoding="utf-8")

small = set(re.findall(r'\b(?:groups_)?icon="([^"]+)"', tree))
small.add(re.search(r"<ImageFileBrowser>images/(.+?)\.svg<", (pt / "opencourant.xml").read_text(encoding="utf-8"))[1])
# toolbar: first word of each row of the list; menu: Icon name, and one per example, named after its proc
block = re.search(r"foreach \{ image command help \} \{\n(.*?)\n    \} \{", gui, re.S)[1]
large = {line.split()[0] for line in block.splitlines()} - {"---"}
large |= set(re.findall(r"\[Icon ([\w-]+)\]", gui)) | {f"example-{n.lower()}" for n in re.findall(r'^\s+"[^"]+" (\w+)$', gui, re.M)}
nodes = re.findall(r"<(container|condition|blockdata) [^>]*>", tree)
files = {p.relative_to(images).as_posix(): p.read_text(encoding="utf-8") for p in images.rglob("*.svg")}
known = re.compile(r'<(svg|path|circle|rect)( [\w:-]+="[^"<>]*")*/?>|</svg>|\s+')

checks = {
    "tools/build_icons.py --check": not subprocess.run([sys.executable, root / "tools/build_icons.py", "--check"],
                                                       capture_output=True).returncode,
    "every branch of the tree has an icon": len(nodes) == len(re.findall(r"<(?:container|condition|blockdata) [^>]*\bicon=", tree)),
    "every condition has an icon for its groups": tree.count("<condition ") == tree.count("groups_icon="),
    "the toolbar and the menu have icons": len(large) > 10,
    "no icon is missing or left over": {f"{n}.svg" for n in small} | {f"toolbar/{n}.svg" for n in large} == set(files),
    "only shapes and attributes that tksvg draws": all(known.sub("", text) == "" and "style=" not in text
                                                      and not re.search(r"#[0-9A-Fa-f]{8}\b", text) for text in files.values()),
}
for name, ok in checks.items():
    print("ok " if ok else "BAD", name)
sys.exit(0 if all(checks.values()) else 1)
