"""Valores de referencia del tubo en t = 10 ms y como se calculan.

Van por plataforma: el tubo perfecto pandea segun el redondeo y cada compilacion da su valor.
linux: latest-20261005. win32: identico con latest-20261005 y latest-20261011. Ver docs/fase0_windows.md
"""
import sys

TUBO = {
    "linux": {"max |dz| (mm)": 70.33, "max def. plastica": 0.873, "max von Mises (GPa)": 0.475},
    "win32": {"max |dz| (mm)": 72.44, "max def. plastica": 0.8941, "max von Mises (GPa)": 0.506},
}[sys.platform]


def valores_tubo(vtk):
    ids, disp = vtk["scalars"]["NODE_ID"][1], vtk["vectors"]["Displacement"][1]
    return {
        "max |dz| (mm)": max(abs(disp[3*p+2]) for p in range(len(ids)) if ids[p] > 0),
        "max def. plastica": max(vtk["scalars"]["2DELEM_Plastic_Strain"][1]),
        "max von Mises (GPa)": max(vtk["scalars"]["2DELEM_Von_Mises"][1]),
    }
