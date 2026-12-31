"""Runs a Tcl script in GiD without its interface. GID variable = GiD installation folder.

On Windows it sets up the same environment as gid_offscreen.vbs; on Linux the gid and gid_offscreen launchers do it.
The user's preferences are not touched (-c2).
"""
import os, subprocess, sys, tempfile
from pathlib import Path


def run_tcl(script, timeout=60, images=True, windows=False):
    """images=False uses gid -n: needed to run calculations (gid_offscreen hangs when it launches the .bat).
    windows=True also loads Tk with the window minimised (-n2)."""
    gid = Path(os.environ.get("GID") or sys.exit("set GID to the GiD installation folder"))
    env = dict(os.environ)
    if sys.platform == "win32":
        offscreen, normal = gid / "gid_Mesa/gid_offscreen.exe", gid / "gid.exe"
        env.update(GIDDEFAULT=str(gid), TCL_LIBRARY=str(gid / "scripts/tcl"), TK_LIBRARY=str(gid / "scripts/tk"),
                   TCLLIBPATH="{" + (gid / "scripts/tcl").as_posix() + "}", PATH=str(gid) + os.pathsep + os.environ["PATH"])
    else:
        offscreen, normal = gid / "gid_offscreen", gid / "gid"
    with tempfile.TemporaryDirectory() as d:
        tcl, log = Path(d, "script.tcl"), Path(d, "log.txt")
        tcl.write_text(f'set log [open {{{log.as_posix()}}} w]\nfconfigure $log -encoding utf-8 -buffering line\n'
                       f'if {{[catch {{\n{script}\n}} err]}} {{ puts $log "ERROR $err" }}\nclose $log\nexit\n',
                       encoding="utf-8")
        # without this, GiD with windows opens its first-run configuration dialog and waits for the user
        Path(d, "gid.ini").write_text("OpenGL(Configured) 1\nTheme_configured 1\nLanguage en\n")
        program = ([offscreen, "-offscreen", "1200x900", "-noredirect"] if images
                   else [normal, "-n2" if windows else "-n"])
        # own console on Windows: when tests run at the same time, one GiD can send Ctrl-C to the solver of another
        console = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
        try:
            subprocess.run(program + ["-c2", Path(d, "gid.ini"), "-t", f"source -encoding utf-8 {{{tcl.as_posix()}}}"],
                           cwd=gid, env=env, timeout=timeout, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **console)
        except subprocess.TimeoutExpired:
            sys.exit(f"ERROR GiD did not finish in {timeout} s. Log:\n" + (log.read_text(encoding="utf-8") if log.exists() else "(empty)"))
        lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else ["ERROR GiD did not write the log"]
    errors = [l for l in lines if l.startswith("ERROR")]
    if errors:
        sys.exit("\n".join(errors))
    return [l.split("|") for l in lines]
