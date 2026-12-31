#!/usr/bin/env python3
"""Packs the problemtype in output/opencourant-VERSION.zip, ready to unzip in a GiD problemtypes folder, and the examples,
with their manual, in output/opencourant-examples-VERSION.zip.

Usage: python tools/make_release.py

It only packs the files that git tracks, and the licence, so nothing local gets in.
It stops if the versions, the help or the icons do not match.
"""
import re, subprocess, sys, zipfile
from pathlib import Path

import build_help, build_icons

ROOT = Path(__file__).resolve().parents[1]
PT = ROOT / "opencourant.gid"


def tracked(folder):
    names = subprocess.run(["git", "ls-files", folder], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    return list(filter(None, names))


def pack_examples(version):
    target = ROOT / "output" / f"opencourant-examples-{version}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name in tracked("examples"):
            data = (ROOT / name).read_bytes()
            if name.endswith(".md"):
                # links to files outside the zip go to the repository
                up = "../" * name.count("/")
                data = data.replace(f"]({up}".encode(), f"]({build_help.REPOSITORY.removesuffix('docs/')}".encode())
            z.writestr(name.replace("examples/", "opencourant-examples/", 1), data)
        z.write(ROOT / "LICENSE", "opencourant-examples/LICENSE")
    print(f"{target}: {target.stat().st_size // 1024} KB")


def main():
    version = re.search(r"<Version>(.+?)</Version>", (PT / "opencourant.xml").read_text(encoding="utf-8"))[1]
    tree = re.search(r'<opencourant_data version="(.+?)"', (PT / "opencourant.spd").read_text(encoding="utf-8"))[1]
    if version != tree:
        sys.exit(f"opencourant.xml has version {version} and opencourant.spd {tree}")
    for builder in (build_help, build_icons):
        if subprocess.run([sys.executable, builder.__file__, "--check"]).returncode:
            sys.exit(1)
    names = tracked("opencourant.gid")
    target = ROOT / "output" / f"opencourant-{version}.zip"
    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name in names:
            info = zipfile.ZipInfo.from_file(ROOT / name, name)
            # Linux needs the .bat to be executable, also when the zip is made on Windows
            info.external_attr = (0o100755 if name.endswith(".unix.bat") else 0o100644) << 16
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            data = (ROOT / name).read_bytes()
            if name.endswith(".unix.bat"):
                data = data.replace(b"\r\n", b"\n")
            z.writestr(info, data)
        z.write(ROOT / "LICENSE", "opencourant.gid/LICENSE")
    print(f"{target}: {len(names)} files, {target.stat().st_size // 1024} KB")
    pack_examples(version)


if __name__ == "__main__":
    main()
