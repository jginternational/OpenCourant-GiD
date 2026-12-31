"""Caso minimo: tubo cuadrado de acero contra pared rigida (unidades kg-mm-ms, GPa).

Sin autocontacto (/INTER/TYPE7): los pliegues pueden atravesarse.
"""
i = lambda *v: "".join(f"{x:>10}" for x in v)
f = lambda *v: "".join(f"{x:>20}" for x in v)
side, length, h, nside = 80.0, 240.0, 8.0, 10
nz = int(length / h)
ring = []
for k in range(nside): ring.append((k*h, 0.0))
for k in range(nside): ring.append((side, k*h))
for k in range(nside): ring.append((side-k*h, side))
for k in range(nside): ring.append((0.0, side-k*h))
nr = len(ring)
nodes = [(r + j*nr + 1, x, y, 1.0 + j*h) for j in range(nz+1) for r,(x,y) in enumerate(ring)]
shells = []
for j in range(nz):
    for r in range(nr):
        a, b = j*nr + r + 1, j*nr + (r+1) % nr + 1
        shells.append((len(shells)+1, a, b, b+nr, a+nr))
ids = [n[0] for n in nodes]
top = ids[-nr:]
def group(gid, title, members):
    return [f"/GRNOD/NODE/{gid}", title] + [i(*members[k:k+10]) for k in range(0, len(members), 10)]
L = ["#RADIOSS STARTER", "/BEGIN", "TUBE", i(2026, 0), f("kg","mm","ms"), f("kg","mm","ms"),
 "/TITLE", "Tubo contra pared rigida",
 "/MAT/PLAS_JOHNS/1", "acero", f("7.8e-6", 0), f(210.0, 0.3, 0), f(0.25, 0.35, 0.5, 0, 0), f(0,0,0,0,0), f(0,0,0,0),
 "/PROP/SHELL/1", "chapa", i(24,0,0,0) , f(0,0,0,0,0), i(5) + " "*10 + f(1.5, 0) + " "*10 + i(0,1),
 "/PART/1", "tubo", i(1,1,0),
 "/NODE"] + [i(n) + f(x,y,z) for n,x,y,z in nodes] + ["/SHELL/1"] + [i(*s) for s in shells]
L += group(1, "todos", ids) + group(2, "extremo_superior", top)
L += ["/INIVEL/TRA/1", "velocidad", f(0,0,-10.0) + i(1,0), f(0) + i(0),
      "/ADMAS/0/1", "masa_impactor", f(100.0/len(top)) + i(2),
      "/RWALL/PLANE/1", "suelo", i(0,0,1,0), f(2.0, 0, 0, 0) + i(0), f(0,0,0), f(0,0,1)]
L += ["/TH/RWALL/1", "pared", f"{'DEF':<10}", i(1), "/END"]
open("TUBE_0000.rad","w").write("\n".join(L)+"\n")
open("TUBE_0001.rad","w").write("\n".join(["/RUN/TUBE/1","10.0","/VERS/2026","/ANIM/DT","0.0 1.0","/ANIM/VECT/DISP","/ANIM/VECT/VEL","/ANIM/ELEM/VONM","/ANIM/ELEM/EPSP","/TFILE/4","0.1","/PRINT/-1000"])+"\n")
print(len(nodes), "nodos", len(shells), "shells")
