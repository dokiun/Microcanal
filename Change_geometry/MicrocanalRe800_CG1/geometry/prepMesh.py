#!/usr/bin/env python3
"""A partir de geometry/*.stl (el SÓLIDO, cerrado) prepara todo el mallado:
   - STL en metros                       -> constant/triSurface/Microcanal_m.stl
   - caja = bounding box del STL         -> system/blockMeshDict (malla base uniforme)
   - punto interior y parámetros de capas -> system/meshParams
El FLUIDO es lo que queda dentro de la caja y fuera del STL.
Después: snappyHexMesh marca el sólido, splitMeshRegions separa regiones y
snappyHexMesh (solo capas) refina el fluido perpendicular a la interfaz con el sólido.
"""
import struct, re, sys
from pathlib import Path
import numpy as np

GEOM_DIR = Path(__file__).resolve().parent
CASE_DIR = GEOM_DIR.parent

def resolve_stl_path():
    candidates = [
        GEOM_DIR / "Microcanal_m.stl",
        GEOM_DIR / "Microcanal.stl",
        CASE_DIR / "geometry" / "Microcanal_m.stl",
        CASE_DIR / "geometry" / "Microcanal.stl",
        Path("Microcanal_m.stl"),
        Path("Microcanal.stl"),
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError(
        "No se encontró el STL del microcanal en la geometría. "
        f"Busqué: {[str(p) for p in candidates]}"
    )

# ============================== PARÁMETROS ==============================
STL_IN        = resolve_stl_path()
STL_OUT       = CASE_DIR / "constant" / "triSurface" / "Microcanal_m.stl"
SCALE         = 1e-3        # unidades del STL -> metros (mm -> m)
TARGET_CELLS  = 600_000     # nº aproximado de celdas de la malla base (si CELL_XY = None)
CELL_XY       = None        # tamaño de celda base en x,y (m); None = calcularlo con TARGET_CELLS
Z_STRETCH     = 5.0         # dz = Z_STRETCH * dx (celdas alargadas en la dirección del flujo, z)
PAD           = 0.0         # margen (m) de la caja alrededor del STL (0 = la caja es la del STL)
# Capas en el FLUIDO, pegadas a la interfaz con el sólido (refinan en la dirección perpendicular)
N_LAYERS      = 5           # número de capas
FIRST_LAYER   = 0.20        # espesor de la 1.ª capa, RELATIVO al tamaño de celda base
EXPANSION     = 1.3         # razón de crecimiento
# Tipo de cada cara exterior de la caja (el flujo va en z: inlet en z mín., outlet en z máx.)
OUTER = {"outerBottom": "wall", "outerRight": "symmetryPlane",
         "outerTop": "wall", "outerLeft": "symmetryPlane"}
# =========================================================================

def read_stl(path):
    d = open(path, "rb").read()
    if d[:5] == b"solid" and b"facet" in d[:2000]:                       # ASCII
        v = re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", d)
        return np.array(v, dtype=float).reshape(-1, 3, 3)
    n = struct.unpack("<I", d[80:84])[0]                                 # binario
    t = np.frombuffer(d[84:84 + 50*n], dtype=np.dtype([("n","<3f4"),("v","<9f4"),("a","<u2")]))
    return t["v"].astype(float).reshape(-1, 3, 3)

tri = read_stl(STL_IN) * SCALE
pts = tri.reshape(-1, 3)
lo, hi = np.round(pts.min(0), 12), np.round(pts.max(0), 12)
L = hi - lo
print(f"STL: {len(tri)} triángulos | caja {L[0]*1e3:.4g} x {L[1]*1e3:.4g} x {L[2]*1e3:.4g} mm (x,y,z)")

# ---------- avisos sobre el STL ----------
if L[2] < max(L[0], L[1]):
    print("AVISO: la dirección más larga NO es z. El flujo se asume en z (inlet z mín., outlet z máx.).")
key = np.round(tri/1e-9).astype(np.int64)                                # soldar vértices a 1 nm
edges = {}
for t in key:
    for a, b in ((0,1),(1,2),(2,0)):
        e = tuple(sorted((tuple(t[a]), tuple(t[b]))))
        edges[e] = edges.get(e, 0) + 1
bad = sum(1 for c in edges.values() if c != 2)
if bad:
    print(f"AVISO: el STL no parece cerrado ({bad} aristas sin exactamente 2 triángulos). "
          "El sólido debe ser un volumen cerrado; revisa logs/log.surfaceCheck.")

# ---------- tamaño de celda base ----------
if CELL_XY is None:
    s = (L[0]*L[1]*L[2] / (TARGET_CELLS * Z_STRETCH)) ** (1/3)
else:
    s = CELL_XY
cell = np.array([s, s, Z_STRETCH*s])
box_lo, box_hi = lo - PAD, hi + PAD
n = [max(1, int(round((box_hi[i]-box_lo[i])/cell[i]))) for i in range(3)]

def align(ax):
    """Ajusta el nº de celdas (±15 %) para que los rasgos del STL caigan sobre nodos de la malla."""
    ext = box_hi[ax] - box_lo[ax]
    u = np.unique(np.round(pts[:, ax] - box_lo[ax], 10))
    u = u[(u > 1e-9) & (u < ext - 1e-9)]
    if len(u) == 0:
        return n[ax], 0.0
    best = None
    for m in range(max(1, int(n[ax]*0.85)), int(n[ax]*1.15) + 2):
        h = ext / m
        err = float(np.max(np.abs(u/h - np.round(u/h))))
        score = (round(err, 2), abs(m - n[ax]))
        if best is None or score < best[0]:
            best = (score, m)
    return best[1], best[0][0]

for ax, name in ((0, "x"), (1, "y")):
    n[ax], err = align(ax)
    if err > 0.10:
        print(f"AVISO: en {name} los rasgos del STL no caen en nodos (desajuste {err:.2f} celda); "
              "la malla se ajustará por snapping. Prueba otro TARGET_CELLS.")
d = (box_hi - box_lo) / n

for ax, name in ((0,"x"),(1,"y")):                                       # espesor mínimo de rasgos
    u = np.unique(np.round(pts[:, ax], 10)); g = np.diff(u); g = g[g > 1e-9]
    if len(g):
        print(f"Rasgo mínimo en {name}: {g.min()*1e6:.3g} um = {g.min()/d[ax]:.1f} celdas base"
              + ("   <-- AVISO: pocas celdas; sube TARGET_CELLS" if g.min()/d[ax] < 3 else ""))

# ---------- STL en metros (ASCII) ----------
STL_OUT.parent.mkdir(parents=True, exist_ok=True)
with open(STL_OUT, "w") as f:
    f.write("solid Microcanal\n")
    for t in tri:
        nrm = np.cross(t[1]-t[0], t[2]-t[0]); nn = np.linalg.norm(nrm)
        nrm = nrm/nn if nn > 0 else nrm
        f.write(f" facet normal {nrm[0]:.9g} {nrm[1]:.9g} {nrm[2]:.9g}\n  outer loop\n")
        for p in t: f.write(f"   vertex {p[0]:.12g} {p[1]:.12g} {p[2]:.12g}\n")
        f.write("  endloop\n endfacet\n")
    f.write("endsolid Microcanal\n")

# ---------- blockMeshDict ----------
block_mesh_path = CASE_DIR / "system" / "blockMeshDict"
mesh_params_path = CASE_DIR / "system" / "meshParams"
x0,y0,z0 = box_lo; x1,y1,z1 = box_hi
outer_faces = {"outerBottom": "(0 1 5 4)", "outerRight": "(1 2 6 5)",
               "outerTop": "(2 3 7 6)", "outerLeft": "(3 0 4 7)"}
bpatches = "".join(f"    {k:<12}{{ type {OUTER[k]}; faces ({outer_faces[k]}); }}\n" for k in OUTER)
bm = f"""FoamFile {{ version 2.0; format ascii; class dictionary; object blockMeshDict; }}
// GENERADO por prepMesh.py a partir del STL. No editar a mano.
convertToMeters 1;
vertices
(
    ({x0:.12g} {y0:.12g} {z0:.12g}) ({x1:.12g} {y0:.12g} {z0:.12g}) ({x1:.12g} {y1:.12g} {z0:.12g}) ({x0:.12g} {y1:.12g} {z0:.12g})
    ({x0:.12g} {y0:.12g} {z1:.12g}) ({x1:.12g} {y0:.12g} {z1:.12g}) ({x1:.12g} {y1:.12g} {z1:.12g}) ({x0:.12g} {y1:.12g} {z1:.12g})
);
blocks ( hex (0 1 2 3 4 5 6 7) ({n[0]} {n[1]} {n[2]}) simpleGrading (1 1 1) );
edges ();
boundary
(
    inlet       {{ type patch; faces ((0 3 2 1)); }}
    outlet      {{ type patch; faces ((4 5 6 7)); }}
{bpatches});
mergePatchPairs ();
"""
block_mesh_path.write_text(bm)

# ---------- meshParams ----------
loc = (box_lo+box_hi)/2 + d*np.array([0.137, 0.211, 0.317])              # dentro de una celda, fuera de caras
mp = f"""FoamFile {{ version 2.0; format ascii; class dictionary; object meshParams; }}
// GENERADO por prepMesh.py
locationInMesh ({loc[0]:.9g} {loc[1]:.9g} {loc[2]:.9g});
nLayers      {N_LAYERS};
firstLayer   {FIRST_LAYER};
expansion    {EXPANSION};
"""
mesh_params_path.write_text(mp)
print(f"Malla base uniforme: {n[0]} x {n[1]} x {n[2]} = {n[0]*n[1]*n[2]} celdas "
      f"(celda {d[0]*1e6:.2f} x {d[1]*1e6:.2f} x {d[2]*1e6:.2f} um)")
print(f"Capas en el fluido: {N_LAYERS}, 1.ª capa {FIRST_LAYER*d[0]*1e6:.2f} um (relativa {FIRST_LAYER}), razón {EXPANSION}")
