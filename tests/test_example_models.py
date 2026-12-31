#!/usr/bin/env python3
"""The models of examples/, opened as a user does. Usage: GID=... python tests/test_example_models.py

The problemtype is installed in the problemtypes folder of a temporary user, and GiD finds it by its name.
Each model must write the same input files as its example of the menu, which test_examples.py runs. If not: tools/build_examples.py
GiD numbers the nodes in another order on Linux, so there only what does not depend on the numbers is compared.
"""
import os, re, shutil, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
from build_examples import CHAPTERS, EXAMPLES, KEEP
from gid_offscreen import run_tcl

bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print("ok " if ok else "BAD", name, "" if ok else detail)


def data(rad):
    """the cards without mesh or numbers of nodes"""
    if sys.platform == "win32":
        return rad
    blocks = re.split(r"^(?=/)", rad.decode("cp1252"), flags=re.M)
    return [b for b in blocks if not re.match(r"/(NODE|SHELL|SH3N|BRICK|TETRA4|BEAM|SPRING|GRNOD|SURF|TH|RBODY)/?", b)]


text = (EXAMPLES / "README.md").read_text(encoding="utf-8")
for chapter in CHAPTERS:
    folder = EXAMPLES / chapter
    readme = (folder / "README.md").read_text(encoding="utf-8")
    linked = {t.split("#")[0] for t in re.findall(r"\]\((?!https?:|#)([^)]+)\)", readme)}
    missing = [t for t in linked if not (folder / t).exists()]
    unused = [p.name for p in folder.glob("*.png") if p.name not in linked]
    check(f"{chapter}: in the index, with its pictures", f"({chapter}/README.md)" in text and not missing and not unused, (missing, unused))
    model = folder / f"{chapter.split('-')[1]}.gid"
    left = [p.name for p in model.iterdir() if p.suffix[1:] in KEEP
            and re.search(rb"[A-Za-z]:[/\\]\w|/home/|/Users/|/mnt/", p.read_bytes())]
    check(f"{chapter}: no paths of a computer", not left, left)

with tempfile.TemporaryDirectory() as d:
    d = Path(d).resolve()
    # GiD only uses the profile if these folders exist (Windows)
    (d / "AppData/Roaming").mkdir(parents=True)
    os.environ.update(USERPROFILE=str(d), HOME=str(d))
    installed = Path(run_tcl('puts $log "folder|[gid_filesystem::get_folder_user_settings problemtypes]"', images=False)[0][1])
    if d not in installed.resolve().parents:
        sys.exit(f"GiD does not use the temporary user: {installed}")
    shutil.copytree(root / "opencourant.gid", installed / "opencourant.gid")
    script = ""
    for chapter, (example, *_) in CHAPTERS.items():
        name = chapter.split("-")[1]
        shutil.copytree(EXAMPLES / chapter / f"{name}.gid", d / f"{name}.gid")
        for way in ("saved", "menu"):
            (d / way / name).mkdir(parents=True)
        script += f"""
GiD_Process Mescape Files New No escape
GiD_Process Mescape Files Read {{{(d / name).as_posix()}.gid}} escape
puts $log "{chapter}|[GiD_Info Project ProblemType]|$::OpenCourant::dir|[GiD_Info Mesh NumElements]|[GiD_Info Project AreChanges]"
OpenCourant::Write {{{(d / "saved" / name / name).as_posix()}.dat}}
OpenCourant::Examples::Open {example}
OpenCourant::Write {{{(d / "menu" / name / name).as_posix()}.dat}}
"""
    for chapter, problemtype, folder, elements, _ in run_tcl(script, timeout=100, images=False):
        name = chapter.split("-")[1]
        check(f"{chapter}: it opens with the installed problemtype, {elements} elements",
              problemtype == "opencourant" and d in Path(folder).resolve().parents and int(elements) > 0, (problemtype, folder))
        saved, menu = ([data(p.read_bytes()) for p in sorted((d / way / name).glob("*.rad"))] for way in ("saved", "menu"))
        check(f"{chapter}: it writes the same files as the menu", len(saved) == 2 and len(saved[0]) > 5 and saved == menu)
sys.exit(1 if bad else 0)
