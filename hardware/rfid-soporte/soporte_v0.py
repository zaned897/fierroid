"""Soporte regulable de la antena RFID, v0 (#215, E1-M4).

Genera desde una sola tabla de medidas:

- ``soporte-v0.step``: STEP AP214 en mm. Cada pieza es un sólido prismático
  (envolvente); los tubos se modelan con sus cuatro paredes.
- ``soporte-v0.pdf``: vistas frontal, lateral y superior acotadas en mm, con
  la antena en la posición más baja y más alta.

Uso:  python3 soporte_v0.py   (sólo requiere matplotlib)

Ejes en mm. Origen: piso de la báscula, en la cara del poste de la manga.
X = a lo largo de la manga (paso del animal), Y = altura desde el piso,
Z = desde la cara del poste hacia el animal.

El rango de alturas es un SUPUESTO hasta tener el relevamiento de la manga
(#213). Al tenerlo, cambiar ``ALTURA_MIN`` y ``ALTURA_MAX`` y volver a correr.
"""
from __future__ import annotations

import unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent

# --- Rango de alturas del centro de la antena (= altura de la oreja). SUPUESTO.
ALTURA_MIN = 900.0  # becerro al destete (altura a la cruz ~1,000 mm); medir en #213
ALTURA_MAX = 1500.0  # vaca o toro adulto; medir en #213
PASO = 50.0  # pasos de 5 cm (criterio del issue)
ALTURA_MODELO = 1200.0  # posición en la que se exporta el STEP

# --- Antena: modelo comprado pendiente (#130). Envolvente de referencia:
# panel 400 × 600 del lector FDX-B RS485 de referencia; espesor supuesto.
ANT_W, ANT_H, ANT_T = 400.0, 600.0, 50.0

# --- Perfiles (medidas comerciales en México).
MAST_B, MAST_E, MAST_L = 50.0, 2.0, 1200.0  # PTR 50×50 cal. 14 (2 mm), galvanizado
MAST_Y0 = ALTURA_MIN - ANT_H / 2  # el mástil arranca donde termina la antena abajo
CARRO_B, CARRO_E, CARRO_L = 60.0, 3.0, 150.0  # PTR 60×60×3 (holgura 2 mm por lado)
PLACA_FIJ = (120.0, 100.0, 6.0)  # placa de fijación al poste (acero), ancho × alto × esp.
FIJ_Y = (MAST_Y0 + 50.0, MAST_Y0 + MAST_L - 50.0)  # centros de las 2 placas
PORTA = (460.0, 200.0, 12.0)  # placa porta-antena de HDPE (no metálica)
SILENT = (25.0, 25.0, 20.0)  # amortiguador de hule (silentblock) M8 Ø25 × 20
SEPAR = 20.0  # separadores de la defensa (envolvente 20 × 20)
DEF = (460.0, 660.0, 10.0)  # defensa de UHMW-PE 10 mm
HUECO_DEF = 25.0  # aire entre la antena y la defensa

# Pila en Z (desde la cara del poste).
Z_MAST = PLACA_FIJ[2]  # el mástil va pegado a las placas de fijación
Z_CARRO = Z_MAST + (MAST_B - CARRO_B) / 2  # el carro abraza al mástil
Z_PORTA = Z_CARRO + CARRO_B
Z_ANT = Z_PORTA + PORTA[2] + SILENT[2]
Z_DEF = Z_ANT + ANT_T + HUECO_DEF


def alturas() -> list[float]:
    n = int(round((ALTURA_MAX - ALTURA_MIN) / PASO))
    return [ALTURA_MIN + i * PASO for i in range(n + 1)]


def tubo(nombre, cx, y0, cz, b, e, largo):
    """Tubo cuadrado vertical como 4 paredes (centro cx, cz; de y0 a y0+largo)."""
    x0, x1, z0, z1, y1 = cx - b / 2, cx + b / 2, cz - b / 2, cz + b / 2, y0 + largo
    return [
        (f"{nombre} - pared trasera", (x0, y0, z0, x1, y1, z0 + e)),
        (f"{nombre} - pared frontal", (x0, y0, z1 - e, x1, y1, z1)),
        (f"{nombre} - pared izquierda", (x0, y0, z0 + e, x0 + e, y1, z1 - e)),
        (f"{nombre} - pared derecha", (x1 - e, y0, z0 + e, x1, y1, z1 - e)),
    ]


def caja(nombre, cx, cy, z0, w, h, t):
    return (nombre, (cx - w / 2, cy - h / 2, z0, cx + w / 2, cy + h / 2, z0 + t))


def solidos(h: float = ALTURA_MODELO) -> list[tuple[str, tuple[float, ...]]]:
    s = []
    for i, y in enumerate(FIJ_Y, 1):
        s.append(caja(f"Placa de fijacion {i} (acero 6 mm)", 0, y, 0, *PLACA_FIJ))
    s += tubo("Mastil PTR 50x50x2", 0, MAST_Y0, Z_MAST + MAST_B / 2, MAST_B, MAST_E, MAST_L)
    s += tubo("Carro PTR 60x60x3", 0, h - CARRO_L / 2, Z_CARRO + CARRO_B / 2, CARRO_B, CARRO_E, CARRO_L)
    s.append(caja("Placa porta-antena (HDPE 12 mm)", 0, h, Z_PORTA, *PORTA))
    for i, (dx, dy) in enumerate([(-150, -60), (150, -60), (-150, 60), (150, 60)], 1):
        s.append(caja(f"Silentblock M8 {i}", dx, h + dy, Z_PORTA + PORTA[2], *SILENT))
    s.append(caja("Antena RFID (envolvente de referencia)", 0, h, Z_ANT, ANT_W, ANT_H, ANT_T))
    largo_sep = Z_DEF - (Z_PORTA + PORTA[2])
    for i, (dx, dy) in enumerate([(-215, -80), (215, -80), (-215, 80), (215, 80)], 1):
        s.append(caja(f"Separador de defensa {i}", dx, h + dy, Z_PORTA + PORTA[2], SEPAR, SEPAR, largo_sep))
    s.append(caja("Defensa UHMW 10 mm", 0, h, Z_DEF, *DEF))
    return s


def _traslapan(a, b) -> bool:
    return all(a[i] < b[i + 3] - 1e-6 and b[i] < a[i + 3] - 1e-6 for i in range(3))


def revisar() -> dict:
    """Falla ruidosa si dos piezas chocan en cualquier altura del rango, o si el
    rango no cumple con los pasos de 5 cm."""
    hs = alturas()
    assert hs[0] == ALTURA_MIN and hs[-1] == ALTURA_MAX, "el rango no cae en pasos de 5 cm"
    for h in hs:
        cuerpos = solidos(h)
        for i, (na, a) in enumerate(cuerpos):
            for nb, b in cuerpos[i + 1:]:
                assert not _traslapan(a, b), f"a {h:g} mm chocan {na} y {nb}"
        carro_y0, carro_y1 = h - CARRO_L / 2, h + CARRO_L / 2
        for y in FIJ_Y:  # el carro no debe pasar por encima de las placas de fijación
            assert carro_y1 <= y - PLACA_FIJ[1] / 2 or carro_y0 >= y + PLACA_FIJ[1] / 2, (
                f"a {h:g} mm el carro llega a la placa de fijación"
            )
        assert MAST_Y0 <= carro_y0 and carro_y1 <= MAST_Y0 + MAST_L, f"a {h:g} mm el carro sale del mástil"
    return {
        "posiciones": len(hs),
        "saliente": Z_DEF + DEF[2],
        "largo_sep": Z_DEF - (Z_PORTA + PORTA[2]),
    }


# ----------------------------------------------------------------------- STEP
def _ascii(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().replace("'", "")


def _caja_brep(lineas: list[str], nombre: str, c: tuple[float, ...]) -> str:
    def add(t: str) -> str:
        lineas.append(t)
        return f"#{len(lineas)}"

    x0, y0, z0, x1, y1, z1 = c
    v = {}
    for ix, x in enumerate((x0, x1)):
        for iy, y in enumerate((y0, y1)):
            for iz, z in enumerate((z0, z1)):
                p = add(f"CARTESIAN_POINT('',({x:.4f},{y:.4f},{z:.4f}))")
                v[(ix, iy, iz)] = (add(f"VERTEX_POINT('',{p})"), (x, y, z))
    aristas = {}

    def arista(a, b):
        clave = tuple(sorted((a, b)))
        if clave not in aristas:
            (va, pa), (vb, pb) = v[clave[0]], v[clave[1]]
            d = [pb[k] - pa[k] for k in range(3)]
            largo = max(abs(t) for t in d)
            u = [t / largo for t in d]
            dr = add(f"DIRECTION('',({u[0]:.1f},{u[1]:.1f},{u[2]:.1f}))")
            vec = add(f"VECTOR('',{dr},{largo:.4f})")
            p0 = add(f"CARTESIAN_POINT('',({pa[0]:.4f},{pa[1]:.4f},{pa[2]:.4f}))")
            aristas[clave] = add(f"EDGE_CURVE('',{va},{vb},{add(f'LINE({chr(39)}{chr(39)},{p0},{vec})')},.T.)")
        return aristas[clave], (a, b) == clave

    caras = [
        ((-1, 0, 0), [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)]),
        ((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
        ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
        ((0, 1, 0), [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)]),
        ((0, 0, -1), [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]),
        ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
    ]
    refs = []
    for n, ciclo in caras:
        oes = []
        for k in range(4):
            ec, mismo = arista(ciclo[k], ciclo[(k + 1) % 4])
            oes.append(add(f"ORIENTED_EDGE('',*,*,{ec},{'.T.' if mismo else '.F.'})"))
        borde = add(f"FACE_OUTER_BOUND('',{add(f'EDGE_LOOP({chr(39)}{chr(39)},({chr(44).join(oes)}))')},.T.)")
        o = v[ciclo[0]][1]
        po = add(f"CARTESIAN_POINT('',({o[0]:.4f},{o[1]:.4f},{o[2]:.4f}))")
        dn = add(f"DIRECTION('',({n[0]:.1f},{n[1]:.1f},{n[2]:.1f}))")
        ref = (0, 0, 1) if n[0] != 0 else (1, 0, 0)
        dr = add(f"DIRECTION('',({ref[0]:.1f},{ref[1]:.1f},{ref[2]:.1f}))")
        pl = add(f"PLANE('',{add(f'AXIS2_PLACEMENT_3D({chr(39)}{chr(39)},{po},{dn},{dr})')})")
        refs.append(add(f"ADVANCED_FACE('',({borde}),{pl},.T.)"))
    shell = add(f"CLOSED_SHELL('',({','.join(refs)}))")
    return add(f"MANIFOLD_SOLID_BREP('{_ascii(nombre)}',{shell})")


def escribir_step(ruta: Path) -> int:
    L: list[str] = []

    def add(t: str) -> str:
        L.append(t)
        return f"#{len(L)}"

    app = add("APPLICATION_CONTEXT('automotive design')")
    add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{app})")
    pc = add(f"PRODUCT_CONTEXT('',{app},'mechanical')")
    prod = add(f"PRODUCT('soporte-v0','Fierro - soporte antena RFID v0 (#215)','',({pc}))")
    pdf_ = add(f"PRODUCT_DEFINITION_FORMATION('','',{prod})")
    pdc = add(f"PRODUCT_DEFINITION_CONTEXT('part definition',{app},'design')")
    pd = add(f"PRODUCT_DEFINITION('design','',{pdf_},{pdc})")
    pds = add(f"PRODUCT_DEFINITION_SHAPE('','',{pd})")
    mm = add("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    rad = add("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    sr = add("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
    unc = add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-04),{mm},'distance_accuracy_value','')")
    ctx = add(
        "(GEOMETRIC_REPRESENTATION_CONTEXT(3)"
        f"GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({unc}))"
        f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{sr}))"
        "REPRESENTATION_CONTEXT('',''))"
    )
    cuerpos = [_caja_brep(L, n, c) for n, c in solidos()]
    o = add("CARTESIAN_POINT('',(0.,0.,0.))")
    eje = add(f"AXIS2_PLACEMENT_3D('',{o},{add(chr(68) + 'IRECTION(' + chr(39) * 2 + ',(0.,0.,1.))')},"
              f"{add(chr(68) + 'IRECTION(' + chr(39) * 2 + ',(1.,0.,0.))')})")
    rep = add(f"ADVANCED_BREP_SHAPE_REPRESENTATION('soporte-v0',({eje},{','.join(cuerpos)}),{ctx})")
    add(f"SHAPE_DEFINITION_REPRESENTATION({pds},{rep})")
    ruta.write_text(
        "ISO-10303-21;\nHEADER;\n"
        "FILE_DESCRIPTION(('Fierro soporte antena RFID v0 (#215)'),'2;1');\n"
        "FILE_NAME('soporte-v0.step','2026-12-02T00:00:00',('Arturo Rdz'),('Fierro'),"
        "'soporte_v0.py','soporte_v0.py','');\n"
        "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\n"
        "ENDSEC;\nDATA;\n" + "\n".join(f"#{i}={t};" for i, t in enumerate(L, 1)) + "\nENDSEC;\nEND-ISO-10303-21;\n",
        encoding="ascii",
    )
    return len(cuerpos)


# ------------------------------------------------------------------------ PDF
def escribir_pdf(ruta: Path, r: dict) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    color = {"Placa de fijacion": "#9aa5ab", "Mastil": "#b0b7bc", "Carro": "#6f7d86",
             "Placa porta": "#e8e2c8", "Silentblock": "#333333", "Antena": "#7fb3d5",
             "Separador": "#c9a46b", "Defensa": "#f2f2f2"}

    def col(nombre):
        return next((c for k, c in color.items() if nombre.startswith(k)), "#ccc")

    def cota(ax, p0, p1, off, texto=None, vertical=False, fs=7):
        (x0, y0), (x1, y1) = p0, p1
        if vertical:
            xs = x0 + off
            ax.annotate("", (xs, y0), (xs, y1), arrowprops=dict(arrowstyle="<->", lw=0.7))
            ax.plot([x0, xs], [y0, y0], lw=0.3, color="k")
            ax.plot([x1, xs], [y1, y1], lw=0.3, color="k")
            ax.text(xs + (8 if off > 0 else -8), (y0 + y1) / 2, texto or f"{abs(y1 - y0):g}", rotation=90,
                    va="center", ha="left" if off > 0 else "right", fontsize=fs)
        else:
            ys = y0 + off
            ax.annotate("", (x0, ys), (x1, ys), arrowprops=dict(arrowstyle="<->", lw=0.7))
            ax.plot([x0, x0], [y0, ys], lw=0.3, color="k")
            ax.plot([x1, x1], [y1, ys], lw=0.3, color="k")
            ax.text((x0 + x1) / 2, ys + (6 if off > 0 else -6), texto or f"{abs(x1 - x0):g}", ha="center",
                    va="bottom" if off > 0 else "top", fontsize=fs)

    fig = plt.figure(figsize=(16.54, 11.69))  # A3 horizontal
    fig.suptitle("Fierro · Soporte regulable de la antena RFID v0 (#215, E1-M4) · cotas en mm",
                 fontsize=14, fontweight="bold", x=0.02, ha="left")
    hmin, hmax = ALTURA_MIN, ALTURA_MAX

    # --- Vista frontal (X-Y), desde el animal: antena en la posición más baja
    # (sólida) y más alta (punteada); barrenos del mástil.
    ax = fig.add_axes([0.02, 0.05, 0.36, 0.88])
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Vista frontal (desde la manga) · X-Y", fontsize=10, loc="left")
    ax.plot([-400, 400], [0, 0], color="k", lw=1.2)
    ax.text(-395, 15, "piso de la báscula (Y = 0)", fontsize=7)
    for n, c in solidos(hmin):
        if n.startswith(("Defensa", "Separador", "Silentblock")):
            continue
        x0, y0, _, x1, y1, _ = c
        if "pared" in n and not ("trasera" in n or "frontal" in n):
            continue
        if "pared trasera" in n:
            continue
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=col(n), ec="k", lw=0.6,
                               alpha=0.55 if n.startswith("Antena") else 0.9))
    _, a0, _, _, a1, _ = next(c for n, c in solidos(hmax) if n.startswith("Antena"))
    ax.add_patch(Rectangle((-ANT_W / 2, a0), ANT_W, a1 - a0, fill=False, ls="--", lw=0.9, ec="#1f5f8b"))
    ax.text(-ANT_W / 2 + 8, a1 - 25, "antena en posición\nmás alta (punteada)", ha="left", va="top", fontsize=7, color="#1f5f8b")
    ax.text(0, hmin, "antena en posición\nmás baja", ha="center", va="center", fontsize=7)
    for y in alturas():
        ax.add_patch(plt.Circle((0, y), 5.5, fc="white", ec="k", lw=0.5))
    cota(ax, (MAST_B / 2, hmin), (MAST_B / 2, hmax), 230,
         f"{r['posiciones']} barrenos Ø11 a cada {PASO:g} ({hmin:g} a {hmax:g})", vertical=True)
    cota(ax, (-ANT_W / 2, 0), (-ANT_W / 2, hmin), -40, f"{hmin:g} mín. (centro)", vertical=True)
    cota(ax, (-ANT_W / 2 - 60, 0), (-ANT_W / 2 - 60, hmax), -40, f"{hmax:g} máx. (centro)", vertical=True)
    cota(ax, (MAST_B / 2, MAST_Y0), (MAST_B / 2, MAST_Y0 + MAST_L), 330, f"mástil {MAST_L:g}", vertical=True)
    cota(ax, (MAST_B / 2, 0), (MAST_B / 2, MAST_Y0), 330, f"{MAST_Y0:g}", vertical=True)
    cota(ax, (-ANT_W / 2, MAST_Y0 + MAST_L), (ANT_W / 2, MAST_Y0 + MAST_L), 60, f"antena {ANT_W:g}")
    for y in FIJ_Y:
        ax.text(PLACA_FIJ[0] / 2 + 8, y, f"placa de fijación\nY = {y:g}", fontsize=6.5, va="center")
    ax.set_xlim(-520, 560)
    ax.set_ylim(-60, MAST_Y0 + MAST_L + 140)

    # --- Vista lateral (Z-Y), desde un lado de la manga.
    ax = fig.add_axes([0.39, 0.05, 0.25, 0.88])
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Vista lateral · Z-Y (poste a la izquierda, animal a la derecha)", fontsize=10, loc="left")
    ax.plot([-60, 0], [0, 0], color="k", lw=1.2)
    ax.add_patch(Rectangle((-60, 0), 60, MAST_Y0 + MAST_L + 80, fc="#eee", ec="k", lw=0.5, hatch="..."))
    ax.text(-30, MAST_Y0 + MAST_L + 100, "poste de la\nmanga (ref.)", ha="center", fontsize=6.5)
    for n, c in solidos(hmin):
        _, y0, z0, _, y1, z1 = c
        if "pared izquierda" in n or "pared derecha" in n:
            continue
        ax.add_patch(Rectangle((z0, y0), z1 - z0, y1 - y0, fc=col(n), ec="k", lw=0.5, alpha=0.85))
    zs = [0, Z_MAST, Z_PORTA, Z_ANT, Z_DEF, r["saliente"]]
    for a, b in zip(zs, zs[1:]):
        cota(ax, (a, MAST_Y0 + MAST_L), (b, MAST_Y0 + MAST_L), 45, f"{b - a:g}", fs=6)
    cota(ax, (0, MAST_Y0 - 20), (r["saliente"], MAST_Y0 - 20), -40, f"saliente total {r['saliente']:g}")
    ax.set_xlim(-90, 260)
    ax.set_ylim(-60, MAST_Y0 + MAST_L + 160)

    # --- Vista superior (X-Z).
    ax = fig.add_axes([0.66, 0.52, 0.33, 0.40])
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Vista superior · X-Z (corte a la altura de la antena)", fontsize=10, loc="left")
    for n, c in solidos(hmin):
        if n.startswith("Placa de fijacion"):
            continue
        x0, _, z0, x1, _, z1 = c
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=col(n), ec="k", lw=0.5, alpha=0.85))
    ax.add_patch(Rectangle((-PLACA_FIJ[0] / 2, 0), PLACA_FIJ[0], PLACA_FIJ[2], fc="#9aa5ab", ec="k", lw=0.5))
    cota(ax, (-DEF[0] / 2, r["saliente"]), (DEF[0] / 2, r["saliente"]), 20, f"defensa {DEF[0]:g}")
    cota(ax, (-ANT_W / 2, Z_ANT), (ANT_W / 2, Z_ANT), -15, f"antena {ANT_W:g}", fs=6)
    cota(ax, (-CARRO_B / 2, Z_CARRO), (CARRO_B / 2, Z_CARRO), -40, f"carro {CARRO_B:g}", fs=6)
    cota(ax, (-215, Z_PORTA + PORTA[2]), (215, Z_PORTA + PORTA[2]), -62, "separadores a 430", fs=6)
    ax.set_xlim(-260, 260)
    ax.set_ylim(-90, r["saliente"] + 50)

    # --- Datos.
    ax = fig.add_axes([0.66, 0.05, 0.33, 0.44])
    ax.axis("off")
    filas = [
        f"Rango del centro de la antena: {hmin:g} a {hmax:g} mm, pasos de {PASO:g} mm ({r['posiciones']} posiciones)",
        "  → SUPUESTO hasta el relevamiento de la manga (#213): regenerar con soporte_v0.py",
        f"Antena: envolvente de referencia {ANT_W:g} × {ANT_H:g} × {ANT_T:g} (modelo comprado pendiente, #130)",
        "",
        "Piezas:",
        f"  · Mástil PTR {MAST_B:g}×{MAST_B:g}×{MAST_E:g} galvanizado, L = {MAST_L:g}",
        f"  · Carro PTR {CARRO_B:g}×{CARRO_B:g}×{CARRO_E:g}, L = {CARRO_L:g}; pasador Ø10 con seguro",
        f"  · 2 placas de fijación de acero {PLACA_FIJ[0]:g}×{PLACA_FIJ[1]:g}×{PLACA_FIJ[2]:g} + abrazaderas en U M10",
        f"    (tubo) o tornillos carroceros M10 (tabla). Sin soldar.",
        f"  · Placa porta-antena HDPE {PORTA[0]:g}×{PORTA[1]:g}×{PORTA[2]:g} sobre 4 remaches-tuerca M8 del carro",
        f"  · 4 silentblocks M8 Ø25 × 20 entre la placa y la antena",
        f"  · Defensa UHMW-PE {DEF[0]:g}×{DEF[1]:g}×{DEF[2]:g} a {HUECO_DEF:g} de la antena,",
        f"    sobre 4 separadores M8 de {r['largo_sep']:g}",
        "",
        "Nada metálico entre la antena y el animal (el metal le quita alcance).",
        "Ninguna pieza toca ni se fija a la báscula.",
        "Envolventes, no detalle. Ver README.md (materiales y preguntas).",
        "Arturo Rdz · 2026-12-02 · v0",
    ]
    ax.text(0, 1, "\n".join(filas), va="top", fontsize=7.6)
    fig.savefig(ruta)
    plt.close(fig)


if __name__ == "__main__":
    res = revisar()
    n = escribir_step(AQUI / "soporte-v0.step")
    escribir_pdf(AQUI / "soporte-v0.pdf", res)
    print(f"{n} sólidos · {res['posiciones']} posiciones de {ALTURA_MIN:g} a {ALTURA_MAX:g} · "
          f"saliente {res['saliente']:g} mm · separadores {res['largo_sep']:g} mm")
