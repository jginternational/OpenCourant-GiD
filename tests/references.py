"""Reference values of the tube at t = 10 ms, and how they are computed.

They are per platform: the way the perfect tube buckles depends on rounding, so each build gives its own value.
linux: latest-20261005. win32: identical with latest-20261005 and latest-20261011. See docs/phase0_windows.md
"""
import sys

TUBE_REF = {
    "linux": {"max |dz| (mm)": 70.33, "max plastic strain": 0.873, "max von Mises (GPa)": 0.475},
    "win32": {"max |dz| (mm)": 72.44, "max plastic strain": 0.8941, "max von Mises (GPa)": 0.506},
}[sys.platform]


def tube_values(vtk):
    ids, disp = vtk["scalars"]["NODE_ID"][1], vtk["vectors"]["Displacement"][1]
    return {
        "max |dz| (mm)": max(abs(disp[3*p+2]) for p in range(len(ids)) if ids[p] > 0),
        "max plastic strain": max(vtk["scalars"]["2DELEM_Plastic_Strain"][1]),
        "max von Mises (GPa)": max(vtk["scalars"]["2DELEM_Von_Mises"][1]),
    }
