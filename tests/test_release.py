#!/usr/bin/env python3
"""The zip of tools/make_release.py: contents, permissions, and that GiD loads and writes from it.

Usage: GID=<GiD> python tests/test_release.py

The folder has spaces and accents, as many user folders do. Only the files that git tracks go into the zip.
"""
import os, posixpath, re, subprocess, sys, tempfile, zipfile
from pathlib import Path

from gid_offscreen import run_tcl

root = Path(__file__).resolve().parents[1]
r = subprocess.run([sys.executable, root / "tools/make_release.py"], capture_output=True, text=True)
print(r.stdout + r.stderr, end="")
if r.returncode:
    sys.exit("BAD the zip was not made")
target = re.search(r"^(.*\.zip):", r.stdout, re.M)[1]
with tempfile.TemporaryDirectory() as d, zipfile.ZipFile(target) as z:
    folder = Path(d, "Mis programas ñ", "problemtypes")
    z.extractall(folder)
    names = z.namelist()
    checks = {
        "everything is inside opencourant.gid": all(n.startswith("opencourant.gid/") for n in names),
        "it includes the licence": z.read("opencourant.gid/LICENSE") == (root / "LICENSE").read_bytes(),
        "no leftovers": not [n for n in names if "__pycache__" in n or n.endswith((".pyc", ".rad"))],
        "the Linux launcher is executable and has Unix line ends":
            z.getinfo("opencourant.gid/opencourant.unix.bat").external_attr >> 16 & 0o111 == 0o111
            and b"\r" not in z.read("opencourant.gid/opencourant.unix.bat"),
    }
    rows = run_tcl(f"""
GiD_Process Mescape Data Defaults ProblemType {{{(folder / 'opencourant.gid').as_posix()}}} escape
OpenCourant::Examples::Open Bar
puts $log "case|[OpenCourant::Write {{{Path(d).as_posix()}/bar.dat}}]"
puts $log "help|[file exists [file join $::OpenCourant::dir help guide.html]]"
""", images=False)
    checks["GiD loads it, builds an example and writes it"] = rows == [["case", "bar"], ["help", "1"]] and Path(d, "bar_0000.rad").exists()
with zipfile.ZipFile(re.search(r"^(.*examples.*\.zip):", r.stdout, re.M)[1]) as z:
    names = z.namelist()
    text = "".join(z.read(n).decode() for n in names if n.endswith(".md"))
    inside = set(names) | {n.rsplit("/", 1)[0] for n in names}
    checks["the examples have seven models, and a manual whose links work"] = (
        len([n for n in names if n.endswith(".geo")]) == 7 and "](https://github.com/" in text
        and all(posixpath.normpath(posixpath.join(posixpath.dirname(n), t.split("#")[0])) in inside for n in names if n.endswith(".md")
                for t in re.findall(r"\]\((?!https?:|#)([^)]+)\)", z.read(n).decode())))
for name, ok in checks.items():
    print("ok " if ok else "BAD", name)
sys.exit(0 if all(checks.values()) else 1)
