"""Ejecuta un script Tcl en gid_offscreen (Windows). Variable GID = carpeta de instalacion de GiD.

El entorno es el mismo que prepara gid_offscreen.vbs; las preferencias del usuario no se tocan (-c2).
"""
import os, subprocess, sys, tempfile
from pathlib import Path


def run_tcl(script, timeout=60, imagenes=True, ventanas=False):
    """imagenes=False usa gid.exe -n: hace falta para calcular (gid_offscreen se bloquea al lanzar el .bat).
    ventanas=True, ademas, carga Tk con la ventana minimizada (-n2)."""
    gid = Path(os.environ.get("GID") or sys.exit("define GID con la carpeta de instalacion de GiD"))
    env = dict(os.environ, GIDDEFAULT=str(gid), TCL_LIBRARY=str(gid / "scripts/tcl"),
               TK_LIBRARY=str(gid / "scripts/tk"), TCLLIBPATH="{" + (gid / "scripts/tcl").as_posix() + "}",
               PATH=str(gid) + os.pathsep + os.environ["PATH"])
    with tempfile.TemporaryDirectory() as d:
        tcl, log = Path(d, "script.tcl"), Path(d, "log.txt")
        tcl.write_text(f'set log [open {{{log.as_posix()}}} w]\nfconfigure $log -encoding utf-8 -buffering line\n'
                       f'if {{[catch {{\n{script}\n}} err]}} {{ puts $log "ERROR $err" }}\nclose $log\nexit\n',
                       encoding="utf-8")
        program = ([gid / "gid_Mesa/gid_offscreen.exe", "-offscreen", "1200x900", "-noredirect"] if imagenes
                   else [gid / "gid.exe", "-n2" if ventanas else "-n"])
        try:
            subprocess.run(program + ["-c2", Path(d, "gid.ini"), "-t", f"source -encoding utf-8 {{{tcl.as_posix()}}}"],
                           cwd=gid, env=env, timeout=timeout, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            sys.exit(f"ERROR GiD no ha terminado en {timeout} s. Registro:\n" + (log.read_text(encoding="utf-8") if log.exists() else "(vacio)"))
        lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else ["ERROR GiD no ha escrito el registro"]
    errors = [l for l in lines if l.startswith("ERROR")]
    if errors:
        sys.exit("\n".join(errors))
    return [l.split("|") for l in lines]
