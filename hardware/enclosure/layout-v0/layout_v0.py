"""Layout v0 de la bandeja interna de la estación (#214, E0-M3).

Genera, desde una sola tabla de medidas, los dos entregables del issue:

- ``layout-v0.step``: modelo neutro (STEP AP214). Cada pieza es un sólido
  prismático con la envolvente de la pieza (no su forma detallada). Se abre en
  SolidWorks, Fusion 360, FreeCAD u Onshape.
- ``layout-v0.pdf``: vistas frontal, superior y lateral acotadas en mm.

Uso:  python3 layout_v0.py   (sólo requiere matplotlib)

Ejes, en mm, con origen en la esquina inferior izquierda trasera del gabinete:
X = ancho (izquierda → derecha), Y = alto (abajo → arriba),
Z = profundidad (fondo → puerta). Vista frontal = mirando desde la puerta.

Todas las medidas salen de ``hardware/enclosure/gabinetes.md`` (#212/#223) o
son supuestos marcados con ``supuesto=True``. Al medir las piezas reales se
cambian aquí y se vuelve a correr el script.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

AQUI = Path(__file__).resolve().parent

# --- Gabinete: Precision PST-3040-20P (poliéster, IP65), opción 1 de #212/#223.
GAB_W, GAB_H, GAB_D = 300.0, 400.0, 200.0  # exterior (ficha del fabricante)
PARED = 3.0  # supuesto: espesor de pared, el fabricante no lo publica
# Placa de montaje de poliéster: 286 × 310 mm según #223 (Intercompras). Medir.
PLACA_W, PLACA_H, PLACA_T = 286.0, 310.0, 3.0  # espesor: supuesto
PLACA_X = (GAB_W - PLACA_W) / 2  # centrada en ancho
PLACA_Y = (GAB_H - PLACA_H) / 2  # centrada en alto (supuesto)
PLACA_Z = PARED  # apoyada en el fondo (supuesto)
Z0 = PLACA_Z + PLACA_T  # cara frontal de la placa
RIEL_H = 7.5  # riel DIN TS-35 × 7.5 (norma EN 60715)


@dataclass(frozen=True)
class Pieza:
    nombre: str
    x: float  # sobre la placa, desde su borde izquierdo
    y: float  # sobre la placa, desde su borde inferior
    w: float  # ancho (X)
    h: float  # alto (Y)
    d: float  # profundidad (Z), desde su base
    z: float = 0.0  # base sobre la cara frontal de la placa
    fuente: str = ""
    supuesto: bool = False

    def caja(self) -> tuple[float, float, float, float, float, float]:
        x0, y0, z0 = PLACA_X + self.x, PLACA_Y + self.y, Z0 + self.z
        return x0, y0, z0, x0 + self.w, y0 + self.h, z0 + self.d


# Ubicación sobre la placa (mm). Los cables entran por la compuerta inferior.
PIEZAS = [
    Pieza("Riel DIN TS-35", 10, 37.5, 266, 35, RIEL_H,
          fuente="EN 60715 (35 × 7.5 mm); largo propuesto"),
    Pieza("Fuente 12 V (ref. Mean Well HDR-60-12)", 10, 10, 52.5, 90, 55, z=RIEL_H,
          fuente="hoja de datos (gabinetes.md §2)"),
    Pieza("Borneras + fusible", 75, 30, 100, 50, 45, z=RIEL_H,
          fuente="reserva de diseño (#223 §3)", supuesto=True),
    Pieza("Raspberry Pi 4 + carcasa", 75, 95, 96, 67, 30,
          fuente="placa 85.6 × 56.5 + 5 mm por lado; alto supuesto", supuesto=True),
    Pieza("Router Tenda 4G (ref. 4G03)", 10, 174, 185, 126, 60,
          fuente="ficha 4G03 (gabinetes.md §2)"),
    Pieza("Adaptador RS485 báscula (ref. Waveshare B)", 204.4, 210.5, 71.6, 86.5, 27.4,
          fuente="ficha del distribuidor (#223 §2)"),
    Pieza("Adaptador RS485 lector FDX-B (ref. Waveshare B)", 204.4, 112, 71.6, 86.5, 27.4,
          fuente="ficha del distribuidor (#223 §2)"),
]


def gabinete() -> list[tuple[str, tuple[float, ...]]]:
    """Paredes del gabinete (sin puerta) y la placa, como cajas."""
    W, H, D, t = GAB_W, GAB_H, GAB_D, PARED
    return [
        ("Gabinete - fondo", (0, 0, 0, W, H, t)),
        ("Gabinete - pared izquierda", (0, 0, t, t, H, D)),
        ("Gabinete - pared derecha", (W - t, 0, t, W, H, D)),
        ("Gabinete - pared inferior (compuerta)", (t, 0, t, W - t, t, D)),
        ("Gabinete - pared superior", (t, H - t, t, W - t, H, D)),
        ("Placa de montaje", (PLACA_X, PLACA_Y, PLACA_Z,
                              PLACA_X + PLACA_W, PLACA_Y + PLACA_H, Z0)),
    ]


def solidos() -> list[tuple[str, tuple[float, ...]]]:
    return gabinete() + [(p.nombre, p.caja()) for p in PIEZAS]


# ----------------------------------------------------------------- revisiones
def _traslapan(a, b) -> bool:
    return all(a[i] < b[i + 3] and b[i] < a[i + 3] for i in range(3))


def revisar() -> dict:
    """Falla ruidosa si algo se sale de la placa o choca con otra pieza."""
    for p in PIEZAS:
        x0, y0, z0, x1, y1, z1 = p.caja()
        assert PLACA_X <= x0 and x1 <= PLACA_X + PLACA_W, f"{p.nombre} sale de la placa en X"
        assert PLACA_Y <= y0 and y1 <= PLACA_Y + PLACA_H, f"{p.nombre} sale de la placa en Y"
        assert z1 <= GAB_D, f"{p.nombre} no cabe en la profundidad"
    riel = PIEZAS[0]
    for i, a in enumerate(PIEZAS):
        for b in PIEZAS[i + 1:]:
            if riel in (a, b):
                continue  # la fuente y las borneras van montadas sobre el riel
            assert not _traslapan(a.caja(), b.caja()), f"{a.nombre} choca con {b.nombre}"
    area_placa = PLACA_W * PLACA_H
    # Huella ocupada: unión de rectángulos en la vista frontal (rejilla de 0.5 mm).
    paso = 0.5
    nx, ny = int(PLACA_W / paso), int(PLACA_H / paso)
    ocupado = bytearray(nx * ny)
    for p in PIEZAS:
        for j in range(int(p.y / paso), int((p.y + p.h) / paso)):
            fila = j * nx
            for i in range(int(p.x / paso), int((p.x + p.w) / paso)):
                ocupado[fila + i] = 1
    area_ocupada = sum(ocupado) * paso * paso
    return {
        "area_placa": area_placa,
        "area_ocupada": area_ocupada,
        "libre_pct": 100 * (1 - area_ocupada / area_placa),
        "z_max": max(p.caja()[5] for p in PIEZAS),
    }


# ----------------------------------------------------------------------- STEP
class _Step:
    def __init__(self) -> None:
        self.lineas: list[str] = []

    def add(self, txt: str) -> str:
        self.lineas.append(txt)
        return f"#{len(self.lineas)}"


def _ascii(texto: str) -> str:
    """STEP (ISO 10303-21) sólo admite ASCII en las cadenas: quita acentos."""
    import unicodedata

    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def _caja_brep(s: _Step, nombre: str, c: tuple[float, ...]) -> str:
    nombre = _ascii(nombre).replace("'", "")
    x0, y0, z0, x1, y1, z1 = c
    v = {}
    for ix, x in enumerate((x0, x1)):
        for iy, y in enumerate((y0, y1)):
            for iz, z in enumerate((z0, z1)):
                p = s.add(f"CARTESIAN_POINT('',({x:.4f},{y:.4f},{z:.4f}))")
                v[(ix, iy, iz)] = (s.add(f"VERTEX_POINT('',{p})"), (x, y, z))
    aristas = {}

    def arista(a, b):
        clave = tuple(sorted((a, b)))
        if clave not in aristas:
            (va, pa), (vb, pb) = v[clave[0]], v[clave[1]]
            d = [pb[k] - pa[k] for k in range(3)]
            largo = max(abs(t) for t in d)
            u = [t / largo for t in d]
            dr = s.add(f"DIRECTION('',({u[0]:.1f},{u[1]:.1f},{u[2]:.1f}))")
            vec = s.add(f"VECTOR('',{dr},{largo:.4f})")
            p0 = s.add(f"CARTESIAN_POINT('',({pa[0]:.4f},{pa[1]:.4f},{pa[2]:.4f}))")
            ln = s.add(f"LINE('',{p0},{vec})")
            aristas[clave] = s.add(f"EDGE_CURVE('',{va},{vb},{ln},.T.)")
        return aristas[clave], (a, b) == clave

    # Cada cara: normal hacia afuera y vértices en sentido antihorario vistos desde afuera.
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
            oes.append(s.add(f"ORIENTED_EDGE('',*,*,{ec},{'.T.' if mismo else '.F.'})"))
        lazo = s.add(f"EDGE_LOOP('',({','.join(oes)}))")
        borde = s.add(f"FACE_OUTER_BOUND('',{lazo},.T.)")
        origen = v[ciclo[0]][1]
        po = s.add(f"CARTESIAN_POINT('',({origen[0]:.4f},{origen[1]:.4f},{origen[2]:.4f}))")
        dn = s.add(f"DIRECTION('',({n[0]:.1f},{n[1]:.1f},{n[2]:.1f}))")
        ref = (0, 0, 1) if n[2] == 0 and n[0] != 0 else (1, 0, 0)
        dr = s.add(f"DIRECTION('',({ref[0]:.1f},{ref[1]:.1f},{ref[2]:.1f}))")
        ax = s.add(f"AXIS2_PLACEMENT_3D('',{po},{dn},{dr})")
        pl = s.add(f"PLANE('',{ax})")
        refs.append(s.add(f"ADVANCED_FACE('',({borde}),{pl},.T.)"))
    shell = s.add(f"CLOSED_SHELL('',({','.join(refs)}))")
    return s.add(f"MANIFOLD_SOLID_BREP('{nombre}',{shell})")


def escribir_step(ruta: Path) -> None:
    s = _Step()
    app = s.add("APPLICATION_CONTEXT('automotive design')")
    s.add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{app})")
    pc = s.add(f"PRODUCT_CONTEXT('',{app},'mechanical')")
    prod = s.add(f"PRODUCT('layout-v0','Fierro - layout interno v0 (#214)','',({pc}))")
    pdfw = s.add(f"PRODUCT_DEFINITION_FORMATION('','',{prod})")
    pdc = s.add(f"PRODUCT_DEFINITION_CONTEXT('part definition',{app},'design')")
    pd = s.add(f"PRODUCT_DEFINITION('design','',{pdfw},{pdc})")
    pds = s.add(f"PRODUCT_DEFINITION_SHAPE('','',{pd})")
    mm = s.add("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    rad = s.add("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    sr = s.add("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
    unc = s.add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-04),{mm},'distance_accuracy_value','')")
    ctx = s.add(
        "(GEOMETRIC_REPRESENTATION_CONTEXT(3)"
        f"GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({unc}))"
        f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{sr}))"
        "REPRESENTATION_CONTEXT('',''))"
    )
    cuerpos = [_caja_brep(s, n, c) for n, c in solidos()]
    o = s.add("CARTESIAN_POINT('',(0.,0.,0.))")
    dz = s.add("DIRECTION('',(0.,0.,1.))")
    dx = s.add("DIRECTION('',(1.,0.,0.))")
    eje = s.add(f"AXIS2_PLACEMENT_3D('',{o},{dz},{dx})")
    rep = s.add(f"ADVANCED_BREP_SHAPE_REPRESENTATION('layout-v0',({eje},{','.join(cuerpos)}),{ctx})")
    s.add(f"SHAPE_DEFINITION_REPRESENTATION({pds},{rep})")
    cuerpo = "\n".join(f"#{i}={t};" for i, t in enumerate(s.lineas, 1))
    ruta.write_text(
        "ISO-10303-21;\nHEADER;\n"
        "FILE_DESCRIPTION(('Fierro layout interno v0 (#214)'),'2;1');\n"
        "FILE_NAME('layout-v0.step','2026-12-02T00:00:00',('Arturo Rdz'),('Fierro'),"
        "'layout_v0.py','layout_v0.py','');\n"
        "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\n"
        "ENDSEC;\nDATA;\n" + cuerpo + "\nENDSEC;\nEND-ISO-10303-21;\n",
        encoding="ascii",
    )


# ------------------------------------------------------------------------ PDF
def escribir_pdf(ruta: Path, r: dict) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    colores = ["#9aa5ab", "#e0b44c", "#c9d6a3", "#7fb3d5", "#f0a07a", "#b9a3d6", "#b9a3d6"]
    fig = plt.figure(figsize=(16.54, 11.69))  # A3 horizontal
    fig.suptitle("Fierro · Layout interno v0 de la estación (#214, E0-M3) · cotas en mm",
                 fontsize=14, fontweight="bold", x=0.02, ha="left")

    def cota(ax, p0, p1, off, texto=None, vertical=False):
        (x0, y0), (x1, y1) = p0, p1
        if vertical:
            xs = x0 + off
            ax.annotate("", (xs, y0), (xs, y1), arrowprops=dict(arrowstyle="<->", lw=0.7))
            ax.plot([x0, xs], [y0, y0], lw=0.3, color="k")
            ax.plot([x1, xs], [y1, y1], lw=0.3, color="k")
            ax.text(xs + (3 if off > 0 else -3), (y0 + y1) / 2, texto or f"{abs(y1 - y0):g}",
                    rotation=90, va="center", ha="left" if off > 0 else "right", fontsize=7)
        else:
            ys = y0 + off
            ax.annotate("", (x0, ys), (x1, ys), arrowprops=dict(arrowstyle="<->", lw=0.7))
            ax.plot([x0, x0], [y0, ys], lw=0.3, color="k")
            ax.plot([x1, x1], [y1, ys], lw=0.3, color="k")
            ax.text((x0 + x1) / 2, ys + (2 if off > 0 else -2), texto or f"{abs(x1 - x0):g}",
                    ha="center", va="bottom" if off > 0 else "top", fontsize=7)

    def marco(ax, titulo):
        ax.set_aspect("equal")
        ax.set_title(titulo, fontsize=10, loc="left")
        ax.axis("off")

    # --- Vista frontal (X-Y), mirando desde la puerta.
    ax = fig.add_axes([0.02, 0.07, 0.42, 0.84])
    marco(ax, "Vista frontal (desde la puerta) · X-Y")
    ax.add_patch(Rectangle((0, 0), GAB_W, GAB_H, fill=False, lw=1.4))
    ax.add_patch(Rectangle((PARED, PARED), GAB_W - 2 * PARED, GAB_H - 2 * PARED, fill=False, lw=0.5, ls=":"))
    ax.add_patch(Rectangle((PLACA_X, PLACA_Y), PLACA_W, PLACA_H, fc="#f4f1ea", ec="k", lw=0.8))
    for n, p in enumerate(PIEZAS):
        x0, y0, _, x1, y1, _ = p.caja()
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=colores[n], ec="k", lw=0.8,
                               hatch="//" if p.supuesto else None, alpha=0.95 if n else 0.6))
        etiqueta = p.nombre.split(" (")[0].replace("Adaptador ", "")
        # El riel queda tapado por la fuente y las borneras: su rótulo va en el tramo libre.
        cx = (x0 + x1) / 2 if n else x1 - 45
        ax.text(cx, (y0 + y1) / 2, f"{etiqueta}\n{p.w:g} × {p.h:g}", ha="center",
                va="center", fontsize=6.5)
    # SD de la Raspberry Pi: borde izquierdo de la RPi queda libre.
    rpi = PIEZAS[3].caja()
    ax.annotate("microSD\n(acceso libre)", (rpi[0], (rpi[1] + rpi[4]) / 2),
                (rpi[0] - 55, (rpi[1] + rpi[4]) / 2 + 10), fontsize=6.5,
                arrowprops=dict(arrowstyle="->", lw=0.7))
    ax.annotate("Entrada de cables:\ncompuerta inferior", (GAB_W / 2, 0), (GAB_W / 2, -38),
                ha="center", fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.8))
    cota(ax, (0, GAB_H), (GAB_W, GAB_H), 14)
    cota(ax, (GAB_W, 0), (GAB_W, GAB_H), 26, vertical=True)
    cota(ax, (PLACA_X, PLACA_Y), (PLACA_X + PLACA_W, PLACA_Y), -14, f"placa {PLACA_W:g}")
    cota(ax, (PLACA_X, PLACA_Y), (PLACA_X, PLACA_Y + PLACA_H), -16, f"placa {PLACA_H:g}", vertical=True)
    # Posiciones de cada pieza desde el borde izquierdo e inferior de la placa.
    for n, p in enumerate(PIEZAS[1:], 1):
        x0, y0, *_ = p.caja()
        ax.text(x0 + 1.5, y0 + 1.5, f"({p.x:g}, {p.y:g})", fontsize=6, color="#222")
    ax.set_xlim(-75, GAB_W + 60)
    ax.set_ylim(-60, GAB_H + 30)

    # --- Vista superior (X-Z), mirando desde arriba.
    ax = fig.add_axes([0.47, 0.55, 0.30, 0.36])
    marco(ax, "Vista superior · X-Z (fondo abajo, puerta arriba)")
    ax.add_patch(Rectangle((0, 0), GAB_W, GAB_D, fill=False, lw=1.4))
    ax.add_patch(Rectangle((PLACA_X, PLACA_Z), PLACA_W, PLACA_T, fc="#555", ec="k"))
    for n, p in enumerate(PIEZAS):
        x0, _, z0, x1, _, z1 = p.caja()
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=colores[n], ec="k", lw=0.6, alpha=0.55,
                               hatch="//" if p.supuesto else None))
    cota(ax, (0, GAB_D), (GAB_W, GAB_D), 12)
    cota(ax, (GAB_W, 0), (GAB_W, GAB_D), 14, vertical=True)
    cota(ax, (GAB_W, 0), (GAB_W, r["z_max"]), 40, f"{r['z_max']:g} máx.", vertical=True)
    ax.set_xlim(-10, GAB_W + 70)
    ax.set_ylim(-15, GAB_D + 30)

    # --- Vista lateral (Z-Y), desde la derecha.
    ax = fig.add_axes([0.78, 0.07, 0.21, 0.84])
    marco(ax, "Vista lateral derecha · Z-Y")
    ax.add_patch(Rectangle((0, 0), GAB_D, GAB_H, fill=False, lw=1.4))
    ax.add_patch(Rectangle((PLACA_Z, PLACA_Y), PLACA_T, PLACA_H, fc="#555", ec="k"))
    for n, p in enumerate(PIEZAS):
        _, y0, z0, _, y1, z1 = p.caja()
        ax.add_patch(Rectangle((z0, y0), z1 - z0, y1 - y0, fc=colores[n], ec="k", lw=0.6, alpha=0.55,
                               hatch="//" if p.supuesto else None))
    cota(ax, (0, GAB_H), (GAB_D, GAB_H), 12)
    cota(ax, (GAB_D, 0), (GAB_D, GAB_H), 14, vertical=True)
    libre = GAB_D - r["z_max"]
    cota(ax, (r["z_max"], 30), (GAB_D, 30), 0, f"{libre:g} libre")
    ax.set_xlim(-10, GAB_D + 40)
    ax.set_ylim(-20, GAB_H + 30)

    # --- Cuadro de datos.
    ax = fig.add_axes([0.47, 0.07, 0.30, 0.44])
    ax.axis("off")
    filas = [
        "Gabinete: Precision PST-3040-20P, poliéster IP65, 300 × 400 × 200 (exterior)",
        f"Placa: {PLACA_W:g} × {PLACA_H:g} (#223, medir) · pared {PARED:g} y placa {PLACA_T:g}: supuestos",
        f"Área de placa {r['area_placa']:,.0f} mm² · ocupada {r['area_ocupada']:,.0f} mm²",
        f"Espacio libre en placa: {r['libre_pct']:.1f} % (criterio ≥ 30 %)",
        f"Profundidad: pieza más alta llega a Z = {r['z_max']:g}; libres {GAB_D - r['z_max']:g} hasta la puerta",
        "",
        "Piezas (posición x, y sobre la placa · ancho × alto × prof.):",
    ]
    for p in PIEZAS:
        marca = " [supuesto]" if p.supuesto else ""
        filas.append(f"  · {p.nombre}: ({p.x:g}, {p.y:g}) · {p.w:g} × {p.h:g} × {p.d:g}{marca}")
    filas += [
        "",
        "Rayado = medida supuesta. Todas son envolventes: medir el equipo",
        "real y regenerar con layout_v0.py. Ver README.md (preguntas abiertas).",
        "Arturo Rdz · 2026-12-02 · v0",
    ]
    ax.text(0, 1, "\n".join(filas), va="top", fontsize=7.6, family="DejaVu Sans")

    fig.savefig(ruta)
    plt.close(fig)


if __name__ == "__main__":
    resultado = revisar()
    escribir_step(AQUI / "layout-v0.step")
    escribir_pdf(AQUI / "layout-v0.pdf", resultado)
    print(f"Libre en placa: {resultado['libre_pct']:.1f} %  ·  Z máx: {resultado['z_max']:g} mm")
