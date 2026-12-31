#!/usr/bin/env python3
"""Builds the models and the pictures of examples/ from the examples of the menu (opencourant.gid/scripts/examples.tcl).

Usage: GID=<GiD> OC=<OpenCourant> python tools/build_examples.py [CHAPTERS] [--work FOLDER]

For each chapter: draws, assigns and meshes the model in GiD, runs it, saves the pictures of its README.md, and copies the
model without results. The copies do not keep the paths of this computer: they ask GiD for "opencourant" by its name.
"""
import argparse, os, re, shutil, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from build_tube import HELPERS
from gid_offscreen import run_tcl

EXAMPLES = ROOT / "examples"
# folder: (example of the menu, pictures of results, graph sets). A picture: file, result, step, deformation factor, view
CHAPTERS = {
    "01-bar": ("Bar", [("result", "Displacement", 1, 1, "20 25")], ["Reaction forces"]),
    "02-frame": ("Frame", [("result", "Displacement", 1, 30, "270 0")], ["Displacements"]),
    "03-springs": ("Springs", [("result", "Displacement", 0.5, 1, "20 25")], ["Displacements"]),
    "04-tube": ("Tube", [("result", "2DELEM_Plastic_Strain", 1, 1, "20 25")], ["Energies", "Wall forces"]),
    "05-pulse": ("Pulse", [("result", "2DELEM_Plastic_Strain", 1, 1, "20 25")], ["Displacements"]),
    "06-ball": ("Ball", [("result", "2DELEM_Plastic_Strain", 0.35, 1, "20 15")], ["Contact forces"]),
    "07-break": ("Break", [("result", "2DELEM_Plastic_Strain", 0.4, 1, "20 25")], ["Velocities"]),
}
KEEP = ("geo", "msh", "spd", "prj", "tree", "vv")   # what GiD needs to open the model, and its view. The rest are results, or can be made again


def clean(data, extension):
    """the same file without the paths of this computer"""
    if extension == "geo":
        # binary: text "RAMSAN-gid-v7.6", length and name of the problemtype
        start = data.index(b"\0", 4) + 1
        size = int.from_bytes(data[start:start + 4], "little")
        old = data[start + 4:start + 4 + size]
        if not old.endswith(b"opencourant\0"):
            sys.exit(f"unexpected .geo: {old[:80]}")
        new = b"opencourant\0"
        data = data[:start] + len(new).to_bytes(4, "little") + new + data[start + 4 + size:]
    if extension == "spd":
        data = re.sub(rb'(<value n="spd_file" v=")[^"]*', rb"\1", data)
    if re.search(rb"[A-Za-z]:[/\\]\w|/home/|/Users/|/mnt/", data):
        sys.exit(f"the .{extension} file still has a path of this computer")
    return data


def build(chapter, work, pictures_only=False):
    example, pictures, graphs = CHAPTERS[chapter]
    name = chapter.split("-")[1]
    model = Path(work, f"{name}.gid")
    if not pictures_only:
        shutil.rmtree(model, ignore_errors=True)
        run_tcl(HELPERS + f"""
OpenCourant::Examples::Open {example}
GiD_Process Mescape Meshing MeshView 'Rotate Angle {"290 20" if example == "Frame" else "20 25"} escape 'Zoom Frame escape
GiD_Process Mescape Files SaveAs {{{model.as_posix()}}} escape
""")
        target = EXAMPLES / chapter / f"{name}.gid"
        shutil.rmtree(target, ignore_errors=True)
        target.mkdir(parents=True)
        for e in KEEP:
            (target / f"{name}.{e}").write_bytes(clean((model / f"{name}.{e}").read_bytes(), e))
        run_tcl(f"""
GiD_Process Mescape Files Read {{{model.as_posix()}}} escape
GiD_Process Mescape Utilities Calculate escape
set pid [lindex $::RunProcInfo 0 2]
while {{ [gidproc isalive $pid] }} {{ after 200 }}
""", timeout=110, images=False)
    folder = EXAMPLES / chapter
    for old in folder.glob("*.png"):
        old.unlink()   # GiD does not overwrite them
    script = f"""
::msgcat::mclocale en
GiD_Process Mescape Files Read {{{model.as_posix()}}} escape
GiD_Process Mescape Postprocess escape
set steps [GiD_Info postprocess get all_steps OpenCourant]
OpenCourant::ColourCurves
"""
    for file, result, when, factor, view in pictures:
        component = f"|{result}|" if result == "Displacement" else result
        script += f"""
GiD_Process Mescape 'Rotate Angle {view} escape
GiD_Process Mescape Results AnalysisSel OpenCourant [lindex $steps [expr {{round({when}*([llength $steps]-1))}}]] escape escape
GiD_Process Mescape Results Geometry Deformation Displacement {factor} escape
GiD_Process Mescape Results ContourFill {result} {component} escape
GiD_Process 'Zoom Frame escape
GiD_Process 'Hardcopy PNG {{{(folder / file).as_posix()}.png}} escape
"""
    for k, graph in enumerate(graphs):
        script += f"""
GiD_GraphSet current {{{graph}}}
GiD_Graph show
GiD_Process 'Hardcopy PNG {{{(folder / f"curves{k + 1 if k else ''}").as_posix()}.png}} escape
"""
    run_tcl(script, timeout=100)
    print(f"{chapter}: {sum(p.stat().st_size for p in folder.rglob('*') if p.is_file()) // 1024} KB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("chapters", nargs="*", help="by default, all of them")
    parser.add_argument("--pictures", action="store_true", help="only the pictures, from the models of --work")
    parser.add_argument("--work", metavar="FOLDER", help="keep the models with results there")
    a = parser.parse_args()
    if not os.environ.get("OC"):
        sys.exit("set OC to the OpenCourant folder")
    with tempfile.TemporaryDirectory() as tmp:
        for chapter in a.chapters or CHAPTERS:
            build(chapter, Path(a.work or tmp).resolve(), a.pictures)
