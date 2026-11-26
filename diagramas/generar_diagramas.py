"""Genera los diagramas principales de TutorMatch en formato PNG.

Uso:
    python diagramas/generar_diagramas.py

Genera 4 diagramas en sus carpetas correspondientes:
  - Despliegue/diagrama_despliegue.png
  - Diagrama de clases/diagrama_clases.png
  - Entidad-Relacion/diagrama_entidad_relacion.png
  - Flujo de datos/flujo_de_datos.png

Refleja el estado actual: PWA React, API FastAPI, modelo PyTorch
CNN+BiLSTM, PostgreSQL 15 y Docker Compose.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, FancyArrowPatch, Polygon, Rectangle
import matplotlib.patheffects as pe

ROOT = Path(__file__).resolve().parent

# ── Paleta de colores ───────────────────────────────────────────
NAVY     = "#1e3a5f"
BLUE     = "#2563eb"
CYAN     = "#0891b2"
GREEN    = "#16a34a"
ORANGE   = "#ea580c"
PURPLE   = "#7c3aed"
RED      = "#dc2626"
GRAY     = "#64748b"
DARK     = "#0f172a"
LIGHT_BG = "#f8fafc"
WHITE    = "#ffffff"

# ── Ayudantes reutilizables ─────────────────────────────────────

def canvas(title, w=18, h=11):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    fig.patch.set_facecolor(WHITE)
    ax.set_facecolor(WHITE)
    ax.set_title(
        title, fontsize=18, fontweight="bold", color=DARK,
        pad=20, fontfamily="sans-serif",
    )
    return fig, ax


def box(ax, x, y, w, h, text, color=BLUE, fill="#eff6ff", fs=10,
        bold=False, border=2, radius=0.06, alpha=1.0):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.02,rounding_size={radius}",
        linewidth=border, edgecolor=color, facecolor=fill, alpha=alpha,
    )
    ax.add_patch(patch)
    weight = "bold" if bold else "normal"
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center", fontsize=fs, color=DARK,
        fontweight=weight, linespacing=1.4,
    )
    return patch


def header_box(ax, x, y, w, h, header, body, hcolor, hfill, bfill=WHITE,
               hfs=10, bfs=9, header_h=0.5):
    """Caja con encabezado coloreado y cuerpo blanco."""
    # cuerpo
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.06",
        linewidth=1.8, edgecolor=hcolor, facecolor=bfill,
    ))
    # header
    ax.add_patch(FancyBboxPatch(
        (x, y + h - header_h), w, header_h,
        boxstyle="round,pad=0.02,rounding_size=0.06",
        linewidth=0, facecolor=hfill,
    ))
    ax.text(
        x + w / 2, y + h - header_h / 2, header,
        ha="center", va="center", fontsize=hfs, fontweight="bold",
        color=WHITE,
    )
    ax.text(
        x + 0.15, y + h - header_h - 0.15, body,
        ha="left", va="top", fontsize=bfs, color=DARK, linespacing=1.5,
    )


def arrow(ax, start, end, label=None, color=GRAY, style="-|>",
          curve=0, lw=1.5, lfs=8.5, offset=0.18, label_pos=None):
    patch = FancyArrowPatch(
        start, end, arrowstyle=style, mutation_scale=14,
        linewidth=lw, color=color,
        connectionstyle=f"arc3,rad={curve}",
    )
    ax.add_patch(patch)
    if label:
        mx, my = label_pos or (
            (start[0] + end[0]) / 2,
            (start[1] + end[1]) / 2 + offset,
        )
        ax.text(
            mx, my, label, ha="center", va="center",
            fontsize=lfs, color=color,
            bbox={"fc": WHITE, "ec": "none", "pad": 1.5, "alpha": 0.9},
        )


def routed_arrow(ax, points, label=None, color=GRAY, lw=1.5, lfs=8.5,
                 label_pos=None):
    """Dibuja una conexión por segmentos para evitar atravesar otros nodos."""
    for start, end in zip(points[:-2], points[1:-1]):
        ax.plot(
            [start[0], end[0]], [start[1], end[1]],
            color=color, linewidth=lw, zorder=1,
        )
    arrow(
        ax, points[-2], points[-1], color=color, lw=lw, lfs=lfs,
        label=label, label_pos=label_pos,
    )


def save(fig, folder_name, filename):
    """Guarda en diagramas/<folder_name>/<filename>."""
    dest = ROOT / folder_name
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / filename
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    print(f"  - {path.relative_to(ROOT)}")


# ── Estereotipo UML (<<texto>>) ─────────────────────────────────

def stereo(ax, x, y, text, color=GRAY, fs=8):
    ax.text(
        x, y, f"«{text}»", ha="center", va="center",
        fontsize=fs, fontstyle="italic", color=color,
    )


# ================================================================
#  1. DIAGRAMA DE DESPLIEGUE
# ================================================================

def diagrama_despliegue():
    fig, ax = canvas("TutorMatch — Diagrama de Despliegue", 18, 12)
    ax.set_ylim(0, 12)

    # ── Nodo: Dispositivo del usuario ───────────────────────────
    box(ax, 0.3, 7.6, 4.0, 3.8, "", BLUE, "#eef4ff", border=2.5)
    stereo(ax, 2.3, 11.1, "device", BLUE, 8)
    ax.text(2.3, 10.7, "Dispositivo del Usuario", ha="center", fontsize=10,
            fontweight="bold", color=DARK)
    ax.text(2.3, 10.3, "(PC / Móvil)", ha="center", fontsize=8.5, color=GRAY)

    box(ax, 0.6, 9.0, 3.4, 1.0, "Navegador Web\n(Chrome, Firefox, Edge)", BLUE, "#dbeafe", fs=9)
    box(ax, 0.6, 7.8, 3.4, 1.0, "Service Worker + IndexedDB\n(caché offline / estado local)", CYAN, "#ecfeff", fs=8.5)

    # ── Nodo: Hosting Frontend ──────────────────────────────────
    box(ax, 5.5, 7.6, 3.6, 3.8, "", CYAN, "#f0fdfa", border=2.5)
    stereo(ax, 7.3, 11.1, "web server", CYAN, 8)
    ax.text(7.3, 10.7, "Servidor Frontend", ha="center", fontsize=10,
            fontweight="bold", color=DARK)
    ax.text(7.3, 10.3, "(npm run dev / build)", ha="center", fontsize=8.5, color=GRAY)

    box(ax, 5.8, 9.2, 3.0, 0.8, "Vite Dev Server / Build", CYAN, "#ccfbf1", fs=9)
    box(ax, 5.8, 8.2, 3.0, 0.8, "React 18 + Tailwind CSS\n+ Three.js + Recharts", CYAN, WHITE, fs=8.5)

    # ── Nodo: Docker Host ───────────────────────────────────────
    box(ax, 0.3, 0.6, 17.0, 6.6, "", NAVY, "#f1f5f9", border=2.5, alpha=0.15)
    ax.add_patch(FancyBboxPatch(
        (0.3, 0.6), 17.0, 6.6,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=2.5, edgecolor=NAVY, facecolor="none",
    ))
    stereo(ax, 8.8, 7.0, "Docker Compose", NAVY, 9)
    ax.text(8.8, 6.6, "Host Docker — docker compose up --build",
            ha="center", fontsize=10, fontweight="bold", color=NAVY)

    # Contenedor API
    box(ax, 0.8, 1.2, 5.0, 4.8, "", GREEN, "#f0fdf4", border=2)
    stereo(ax, 3.3, 5.7, "container", GREEN, 8)
    ax.text(3.3, 5.35, "tutormatch_api", ha="center", fontsize=10,
            fontweight="bold", color=DARK)
    ax.text(3.3, 5.0, "Puerto: 8000", ha="center", fontsize=8, color=GREEN)

    box(ax, 1.1, 4.0, 4.4, 0.8, "FastAPI + Uvicorn\n(Python 3.11)", GREEN, "#dcfce7", fs=9)
    box(ax, 1.1, 3.0, 4.4, 0.8, "Servicios: Usuarios, Proyectos,\nSeguridad (JWT), Recomendador", GREEN, WHITE, fs=8.5)
    box(ax, 1.1, 2.0, 4.4, 0.8, "Psycopg2\n(driver PostgreSQL)", GREEN, WHITE, fs=8.5)
    box(ax, 1.1, 1.3, 4.4, 0.5, "uploads_propuestas/ (PDFs)", GRAY, "#f1f5f9", fs=8)

    # Contenedor Modelo IA
    box(ax, 6.4, 1.2, 5.0, 4.8, "", PURPLE, "#faf5ff", border=2)
    stereo(ax, 8.9, 5.7, "container", PURPLE, 8)
    ax.text(8.9, 5.35, "tutormatch_modelo", ha="center", fontsize=10,
            fontweight="bold", color=DARK)
    ax.text(8.9, 5.0, "Puerto: 8001 → 8000", ha="center", fontsize=8, color=PURPLE)

    box(ax, 6.7, 4.0, 4.4, 0.8, "FastAPI (API REST)\nPOST /recomendar", PURPLE, "#ede9fe", fs=9)
    box(ax, 6.7, 3.0, 4.4, 0.8, "PyTorch — CNN + BiLSTM\nEmbedding(64) → clasificador", PURPLE, WHITE, fs=8.5)
    box(ax, 6.7, 2.0, 4.4, 0.8, "NLP en español puro\n(normalización + stopwords + tokens)", PURPLE, WHITE, fs=8.5)
    box(ax, 6.7, 1.3, 4.4, 0.5, "artefactos/ + datos/ (volumen)", GRAY, "#f1f5f9", fs=8)

    # Contenedor PostgreSQL
    box(ax, 12.0, 1.2, 4.8, 4.8, "", ORANGE, "#fff7ed", border=2)
    stereo(ax, 14.4, 5.7, "container", ORANGE, 8)
    ax.text(14.4, 5.35, "tutormatch_postgres", ha="center", fontsize=10,
            fontweight="bold", color=DARK)
    ax.text(14.4, 5.0, "Puerto: 5432", ha="center", fontsize=8, color=ORANGE)

    box(ax, 12.3, 4.0, 4.2, 0.8, "PostgreSQL 15 Alpine", ORANGE, "#fed7aa", fs=9)
    box(ax, 12.3, 3.0, 4.2, 0.8, "Tablas: usuarios,\ndocente_perfiles,\nproyectos_grado", ORANGE, WHITE, fs=8.5)
    box(ax, 12.3, 2.0, 4.2, 0.8, "proyecto_revisores,\nnotificaciones", ORANGE, WHITE, fs=8.5)
    box(ax, 12.3, 1.3, 4.2, 0.5, "postgres_data (volumen)", GRAY, "#f1f5f9", fs=8)

    # ── Flechas de comunicación ─────────────────────────────────
    arrow(ax, (4.0, 9.5), (5.8, 9.6), "HTTPS", BLUE, lw=2)
    arrow(ax, (8.8, 9.5), (10.5, 8.5), "", CYAN, style="-", lw=1, curve=0)

    # Navegador → API
    arrow(ax, (7.3, 7.6), (3.3, 6.0), "REST / JSON\n(HTTP :8000)", GREEN, lw=2, curve=0.1, label_pos=(5.0, 7.65))

    # API → Modelo
    arrow(ax, (5.5, 4.4), (6.7, 4.4), "HTTP\ninterno", PURPLE, lw=1.8, offset=0.3)

    # API → PostgreSQL
    routed_arrow(
        ax, [(5.5, 2.4), (5.9, 0.95), (11.9, 0.95), (12.3, 2.4)],
        "SQL (Psycopg2)", ORANGE, lw=1.8, label_pos=(8.9, 0.78),
    )

    # Modelo → (inferencia interna)
    # API ← Modelo
    arrow(ax, (6.7, 3.4), (5.5, 3.4), "ranking JSON", PURPLE, lw=1.2, offset=-0.25)

    # ── Nodo externo: Futuro ────────────────────────────────────
    box(ax, 10.5, 8.0, 3.2, 1.6, "", GRAY, "#f1f5f9", border=1.5)
    stereo(ax, 12.1, 9.3, "futuro", GRAY, 7.5)
    ax.text(12.1, 8.95, "Producción", ha="center", fontsize=9,
            fontweight="bold", color=GRAY)
    ax.text(12.1, 8.4, "Hosting cloud\ndominio + TLS\npush / correo", ha="center",
            fontsize=8, color=GRAY)

    # ── Leyenda ─────────────────────────────────────────────────
    box(ax, 14.2, 8.0, 3.2, 3.4, "", DARK, "#f8fafc", border=1)
    ax.text(15.8, 11.1, "Leyenda", ha="center", fontsize=9, fontweight="bold", color=DARK)
    for i, (clr, lbl) in enumerate([
        (BLUE, "Dispositivo usuario"),
        (CYAN, "Servidor frontend"),
        (GREEN, "API backend"),
        (PURPLE, "Modelo IA"),
        (ORANGE, "Base de datos"),
        (GRAY, "Almacenamiento"),
    ]):
        yy = 10.6 - i * 0.42
        ax.add_patch(Rectangle((14.5, yy - 0.1), 0.4, 0.25, fc=clr, ec="none", alpha=0.7))
        ax.text(15.1, yy + 0.03, lbl, fontsize=8, color=DARK, va="center")

    save(fig, "Despliegue", "diagrama_despliegue.png")


# ================================================================
#  2. DIAGRAMA DE CLASES
# ================================================================

def diagrama_clases():
    fig, ax = canvas("TutorMatch — Diagrama de Clases", 24.5, 17)
    ax.set_ylim(0, 17)

    def clase(x, y, w, nombre, attrs, methods, color, abstract=False):
        header_h = 0.58
        line_h = 0.26
        attr_gap = 0.14 if attrs and methods else 0
        h = header_h + 0.18 + len(attrs) * line_h + attr_gap + len(methods) * line_h + 0.2
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.02,rounding_size=0.06",
            linewidth=1.8, edgecolor=color, facecolor=WHITE, zorder=2,
        ))
        ax.add_patch(FancyBboxPatch(
            (x, y + h - header_h), w, header_h,
            boxstyle="round,pad=0.02,rounding_size=0.06",
            linewidth=0, facecolor=color, zorder=3,
        ))
        ax.text(
            x + w / 2, y + h - header_h / 2, nombre,
            ha="center", va="center", fontsize=10, fontweight="bold",
            fontstyle="italic" if abstract else "normal", color=WHITE, zorder=4,
        )
        cy = y + h - header_h - 0.2
        for attr in attrs:
            ax.text(x + 0.16, cy, attr, fontsize=8.2, color=DARK,
                    fontfamily="monospace", va="center", zorder=4)
            cy -= line_h
        if attrs and methods:
            ax.plot([x + 0.1, x + w - 0.1], [cy + 0.08, cy + 0.08],
                    color=color, lw=0.8, alpha=0.55, zorder=3)
            cy -= attr_gap
        for method in methods:
            ax.text(x + 0.16, cy, method, fontsize=8.2, color=BLUE,
                    fontfamily="monospace", va="center", zorder=4)
            cy -= line_h
        return x, y, w, h

    def asociacion(puntos, nombre=None, etiqueta=None, multiplicidad_a=None,
                   multiplicidad_b=None, pos_etiqueta=None, pos_a=None, pos_b=None):
        ax.plot(
            [p[0] for p in puntos], [p[1] for p in puntos],
            color=GRAY, linewidth=1.5, zorder=1,
        )
        if etiqueta and pos_etiqueta:
            ax.text(
                pos_etiqueta[0], pos_etiqueta[1], etiqueta,
                ha="center", va="center", fontsize=8, color=DARK, zorder=5,
                bbox={"fc": WHITE, "ec": "none", "pad": 1.5, "alpha": 0.95},
            )
        if multiplicidad_a and pos_a:
            ax.text(pos_a[0], pos_a[1], multiplicidad_a, fontsize=8,
                    color=DARK, ha="center", va="center", zorder=5,
                    bbox={"fc": WHITE, "ec": "none", "pad": 1, "alpha": 0.95})
        if multiplicidad_b and pos_b:
            ax.text(pos_b[0], pos_b[1], multiplicidad_b, fontsize=8,
                    color=DARK, ha="center", va="center", zorder=5,
                    bbox={"fc": WHITE, "ec": "none", "pad": 1, "alpha": 0.95})

    usuario = clase(9.5, 13.0, 5.0, "Usuario", [
        "- id: int",
        "- nombre: str",
        "- email: str",
        "- codigoSaga: str",
        "- passwordHash: str",
    ], [
        "+ iniciarSesion()",
        "+ actualizarPerfil()",
    ], NAVY, abstract=True)

    estudiante = clase(0.7, 8.2, 5.0, "Estudiante", [
        "- carrera: str",
        "- semestre: int",
    ], [
        "+ enviarPropuesta()",
        "+ consultarProyectos()",
    ], BLUE)

    docente = clase(9.4, 8.2, 5.3, "Docente", [], [
        "+ responderPropuesta()",
        "+ consultarBuzon()",
    ], GREEN)

    der = clase(18.4, 8.2, 5.0, "DER", [], [
        "+ administrarUsuarios()",
        "+ confirmarRevisor()",
    ], ORANGE)

    proyecto = clase(0.7, 2.5, 6.4, "ProyectoGrado", [
        "- id: int",
        "- tituloTentativo: str",
        "- palabrasClave: str",
        "- pdfDocumentoUrl: str",
        "- grupoPropuestaId: UUID",
        "- estado: EstadoProyecto",
        "- fechaEnvio: datetime",
        "- fechaLimite72h: datetime",
        "- fechaRespuesta: datetime",
    ], [
        "+ aceptar()",
        "+ rechazar()",
    ], PURPLE)

    perfil = clase(9.4, 4.0, 5.3, "PerfilDocente", [
        "- cursosDictados: str",
        "- especialidades: str",
        "- pupilosAsignados: int",
        "- cupoMaximo: int",
        "- activoComoTutor: bool",
        "- activoComoRevisor: bool",
    ], [
        "+ tieneCupoTutor()",
        "+ tieneCupoRevisor()",
    ], CYAN)

    proyecto_revisor = clase(17.2, 3.0, 6.2, "ProyectoRevisor", [
        "- afinidadScore: decimal",
        "- estado: EstadoRevision",
        "- origen: str",
        "- asignadoEn: datetime",
    ], [
        "+ confirmar()",
        "+ descartar()",
    ], ORANGE)

    notificacion = clase(9.4, 0.45, 5.3, "Notificacion", [
        "- asunto: str",
        "- mensaje: str",
        "- enviadoAEmail: str",
        "- leido: bool",
        "- creadoEn: datetime",
    ], [
        "+ marcarLeida()",
    ], RED)

    # Generalización: Estudiante, Docente y DER especializan Usuario.
    padre_x = usuario[0] + usuario[2] / 2
    bus_y = usuario[1] - 0.3
    centros_hijos = [
        estudiante[0] + estudiante[2] / 2,
        docente[0] + docente[2] / 2,
        der[0] + der[2] / 2,
    ]
    for hijo in (estudiante, docente, der):
        x_centro = hijo[0] + hijo[2] / 2
        ax.plot([x_centro, x_centro], [hijo[1] + hijo[3], bus_y],
                color=NAVY, linewidth=1.5, zorder=1)
    ax.plot([centros_hijos[0], centros_hijos[-1]], [bus_y, bus_y],
            color=NAVY, linewidth=1.5, zorder=1)
    ax.plot([padre_x, padre_x], [bus_y, usuario[1]],
            color=NAVY, linewidth=1.5, zorder=1)
    ax.add_patch(Polygon(
        [
            (padre_x, usuario[1] - 0.02),
            (padre_x - 0.22, bus_y + 0.03),
            (padre_x + 0.22, bus_y + 0.03),
        ],
        closed=True, facecolor=WHITE, edgecolor=NAVY, linewidth=1.5, zorder=2,
    ))

    # Un estudiante conserva su historial de proyectos.
    asociacion(
        [(3.2, estudiante[1]), (3.2, proyecto[1] + proyecto[3])],
        etiqueta="registra", multiplicidad_a="1", multiplicidad_b="0..*",
        pos_etiqueta=(3.65, 7.2), pos_a=(3.45, 8.0), pos_b=(3.45, 6.7),
    )

    # El docente puede ser tutor y tener un perfil con cupos separados.
    asociacion(
        [(9.7, docente[1]), (8.3, 7.15), (7.1, 6.2)],
        etiqueta="tutor asignado", multiplicidad_a="0..*",
        multiplicidad_b="0..1", pos_etiqueta=(8.35, 7.65),
        pos_a=(9.2, 8.35), pos_b=(7.3, 6.35),
    )
    asociacion(
        [(12.05, docente[1]), (12.05, perfil[1] + perfil[3])],
        etiqueta="perfil", multiplicidad_a="1", multiplicidad_b="1",
        pos_etiqueta=(12.8, 7.7), pos_a=(12.3, 8.4), pos_b=(12.3, 7.35),
    )

    # ProyectoRevisor es la clase de asociación entre proyectos y docentes.
    asociacion(
        [(7.1, 4.35), (7.7, 3.65), (16.7, 3.65), (17.2, 4.1)],
        etiqueta="revisores del proyecto", multiplicidad_a="1",
        multiplicidad_b="0..*", pos_etiqueta=(12.1, 3.88),
        pos_a=(7.25, 4.55), pos_b=(16.95, 4.4),
    )
    asociacion(
        [(14.7, 9.0), (17.5, 7.7), (20.3, proyecto_revisor[1] + proyecto_revisor[3])],
        etiqueta="actúa como revisor", multiplicidad_a="1",
        multiplicidad_b="0..*", pos_etiqueta=(17.45, 8.35),
        pos_a=(14.9, 9.2), pos_b=(16.75, 6.05),
    )

    # Las notificaciones pertenecen a un usuario y pueden referir un proyecto.
    asociacion(
        [(7.1, 2.9), (9.4, 2.9)],
        etiqueta="genera", multiplicidad_a="0..1", multiplicidad_b="0..*",
        pos_etiqueta=(8.25, 3.15), pos_a=(7.3, 3.1), pos_b=(9.2, 3.1),
    )
    asociacion(
        [(14.7, 1.8), (24.0, 1.8), (24.0, 14.2), (14.5, 14.2)],
        etiqueta="destinatario", multiplicidad_a="0..*",
        multiplicidad_b="1", pos_etiqueta=(19.3, 2.05),
        pos_a=(14.95, 1.95), pos_b=(14.85, 14.2),
    )

    ax.text(
        0.7, 0.12,
        "UML de dominio: Estudiante, Docente y DER comparten usuarios en la BD. "
        "Las dos propuestas de tutor se agrupan con grupoPropuestaId.",
        fontsize=8, color=GRAY, va="bottom",
    )

    save(fig, "Diagrama de clases", "diagrama_clases.png")


# ================================================================
#  3. DIAGRAMA ENTIDAD-RELACIÓN
# ================================================================

def diagrama_entidad_relacion():
    fig, ax = canvas("TutorMatch - Diagrama Entidad-Relacion", 23.5, 17)
    ax.set_ylim(0, 17)

    def tabla(x, y, w, nombre, campos, color, fill):
        header_h = 0.48
        line_h = 0.285
        h = header_h + 0.18 + len(campos) * line_h + 0.16
        ax.add_patch(Rectangle(
            (x, y), w, h, facecolor=fill, edgecolor=color,
            linewidth=1.6, zorder=2,
        ))
        ax.add_patch(Rectangle(
            (x, y + h - header_h), w, header_h,
            facecolor=color, edgecolor=color, linewidth=1.2, zorder=3,
        ))
        ax.plot(
            [x + 0.62, x + 0.62], [y, y + h - header_h],
            color=color, linewidth=1.1, zorder=3,
        )
        ax.text(
            x + w / 2, y + h - header_h / 2, nombre,
            ha="center", va="center", fontsize=9.5,
            fontweight="bold", color=DARK, zorder=4,
        )
        cy = y + h - header_h - 0.18
        for marker, field in campos:
            ax.text(
                x + 0.31, cy, marker, ha="center", va="center",
                fontsize=7.5, fontweight="bold", color=color, zorder=4,
            )
            ax.text(
                x + 0.74, cy, field, ha="left", va="center",
                fontsize=7.5, color=DARK, fontfamily="monospace", zorder=4,
            )
            cy -= line_h
        return x, y, w, h

    def relacion(puntos, nombre, card_a, card_b, label_pos,
                 card_a_pos, card_b_pos, crowfoot=True, optional_a=False):
        ax.plot(
            [point[0] for point in puntos],
            [point[1] for point in puntos],
            color=GRAY, linewidth=1.35, zorder=1,
        )

        dx = puntos[1][0] - puntos[0][0]
        dy = puntos[1][1] - puntos[0][1]
        length = max((dx ** 2 + dy ** 2) ** 0.5, 0.001)
        dx, dy = dx / length, dy / length
        perpendicular = (-dy, dx)
        if optional_a:
            ax.add_patch(Circle(
                (puntos[0][0] + dx * 0.12, puntos[0][1] + dy * 0.12),
                radius=0.055, facecolor=WHITE, edgecolor=GRAY,
                linewidth=1.1, zorder=4,
            ))
            mark_x = puntos[0][0] + dx * 0.3
            mark_y = puntos[0][1] + dy * 0.3
        else:
            mark_x = puntos[0][0] + dx * 0.16
            mark_y = puntos[0][1] + dy * 0.16
        ax.plot(
            [mark_x - perpendicular[0] * 0.11, mark_x + perpendicular[0] * 0.11],
            [mark_y - perpendicular[1] * 0.11, mark_y + perpendicular[1] * 0.11],
            color=GRAY, linewidth=1.15, zorder=4,
        )

        end = puntos[-1]
        previous = puntos[-2]
        dx = end[0] - previous[0]
        dy = end[1] - previous[1]
        length = max((dx ** 2 + dy ** 2) ** 0.5, 0.001)
        dx, dy = dx / length, dy / length
        perpendicular = (-dy, dx)
        if crowfoot:
            root = (end[0] - dx * 0.24, end[1] - dy * 0.24)
            for spread in (-0.14, 0, 0.14):
                tip = (
                    end[0] - dx * 0.04 + perpendicular[0] * spread,
                    end[1] - dy * 0.04 + perpendicular[1] * spread,
                )
                ax.plot(
                    [root[0], tip[0]], [root[1], tip[1]],
                    color=GRAY, linewidth=1.15, zorder=4,
                )
        else:
            mark_x = end[0] - dx * 0.16
            mark_y = end[1] - dy * 0.16
            ax.plot(
                [mark_x - perpendicular[0] * 0.11, mark_x + perpendicular[0] * 0.11],
                [mark_y - perpendicular[1] * 0.11, mark_y + perpendicular[1] * 0.11],
                color=GRAY, linewidth=1.15, zorder=4,
            )

        ax.text(
            label_pos[0], label_pos[1], nombre,
            ha="center", va="center", fontsize=7.5, color=DARK, zorder=5,
            bbox={"fc": WHITE, "ec": "none", "pad": 1.3, "alpha": 0.95},
        )
        for text, pos in ((card_a, card_a_pos), (card_b, card_b_pos)):
            ax.text(
                pos[0], pos[1], text, ha="center", va="center",
                fontsize=7.5, color=DARK, zorder=5,
                bbox={"fc": WHITE, "ec": "none", "pad": 1, "alpha": 0.95},
            )

    tabla(0.7, 7.1, 4.8, "USUARIOS", [
        ("PK", "id SERIAL"),
        ("", "nombre VARCHAR(150)"),
        ("", "email VARCHAR(120) UNIQUE"),
        ("", "codigo_saga VARCHAR(50)"),
        ("", "password_hash VARCHAR(255)"),
        ("", "rol VARCHAR(30)"),
        ("", "carrera VARCHAR(100)"),
        ("", "semestre INT"),
        ("", "creado_en TIMESTAMP"),
    ], BLUE, "#e0f2fe")

    tabla(7.7, 10.5, 5.5, "DOCENTE_PERFILES", [
        ("PK", "id SERIAL"),
        ("FK", "docente_id INT UNIQUE"),
        ("", "cursos_dictados TEXT"),
        ("", "especialidades TEXT"),
        ("", "pupilos_asignados INT"),
        ("", "cupo_maximo INT"),
        ("", "experiencia_anios INT"),
        ("", "activo_como_tutor BOOLEAN"),
        ("", "activo_como_revisor BOOLEAN"),
    ], GREEN, "#ecfdf5")

    tabla(7.7, 3.4, 5.8, "PROYECTOS_GRADO", [
        ("PK", "id SERIAL"),
        ("FK", "estudiante_id INT"),
        ("", "titulo_tentativo TEXT"),
        ("", "palabras_clave TEXT"),
        ("", "pdf_documento_url VARCHAR(255)"),
        ("", "grupo_propuesta_id UUID"),
        ("FK", "docente_tutor_id INT NULL"),
        ("", "afinidad_score NUMERIC(5,2)"),
        ("", "estado VARCHAR(30)"),
        ("", "fecha_envio TIMESTAMP"),
        ("", "fecha_limite_72h TIMESTAMP"),
        ("", "fecha_respuesta TIMESTAMP"),
        ("", "observacion_tutor TEXT"),
        ("", "creado_en TIMESTAMP"),
    ], PURPLE, "#f5f3ff")

    tabla(16.4, 9.0, 6.0, "PROYECTO_REVISORES", [
        ("PK", "id SERIAL"),
        ("FK", "proyecto_id INT"),
        ("FK", "revisor_id INT"),
        ("", "afinidad_score NUMERIC(5,2)"),
        ("", "estado VARCHAR(30)"),
        ("", "origen VARCHAR(30)"),
        ("", "asignado_en TIMESTAMP"),
        ("UQ", "proyecto_id, revisor_id"),
    ], ORANGE, "#fff7ed")

    tabla(16.4, 3.0, 6.0, "NOTIFICACIONES", [
        ("PK", "id SERIAL"),
        ("FK", "usuario_id INT"),
        ("FK", "proyecto_id INT NULL"),
        ("", "asunto VARCHAR(200)"),
        ("", "mensaje TEXT"),
        ("", "enviado_a_email VARCHAR(120)"),
        ("", "leido BOOLEAN"),
        ("", "creado_en TIMESTAMP"),
    ], RED, "#fef2f2")

    # Relaciones dibujadas como claves foraneas del esquema actual.
    relacion(
        [(5.5, 10.0), (7.7, 11.6)], "docente_id",
        "0..1", "1", (6.6, 11.1), (5.85, 10.25), (7.35, 11.8),
        crowfoot=False, optional_a=True,
    )
    relacion(
        [(5.5, 8.8), (7.7, 7.4)], "estudiante_id",
        "0..*", "1", (6.55, 8.55), (5.85, 9.0), (7.35, 7.25),
    )
    relacion(
        [(5.5, 7.8), (7.7, 5.2)], "docente_tutor_id",
        "0..1", "0..*", (6.55, 6.55), (5.85, 7.8), (7.35, 5.1),
        optional_a=True,
    )
    relacion(
        [(5.5, 10.35), (6.0, 15.2), (16.0, 15.2), (16.4, 10.5)],
        "revisor_id", "0..*", "1", (10.8, 15.45),
        (5.8, 10.8), (16.15, 11.55),
    )
    relacion(
        [(13.5, 7.3), (16.4, 9.7)], "proyecto_id",
        "0..*", "1", (14.95, 8.65), (13.8, 7.4), (16.15, 9.9),
    )
    relacion(
        [(5.5, 7.35), (6.0, 2.2), (16.0, 2.2), (16.4, 5.8)],
        "usuario_id", "0..*", "1", (10.9, 2.45),
        (5.8, 7.2), (16.15, 6.0),
    )
    relacion(
        [(13.5, 4.35), (16.4, 4.2)], "proyecto_id",
        "0..*", "0..1", (14.95, 5.0), (13.8, 4.4), (16.15, 4.4),
        optional_a=True,
    )

    ax.text(
        0.7, 0.65, "PK: clave primaria    FK: clave foranea    UQ: valor unico",
        fontsize=8, color=DARK,
    )
    ax.text(
        0.7, 0.25,
        "Estudiante, docente y DER son roles de USUARIOS. Las propuestas a dos docentes "
        "se agrupan mediante grupo_propuesta_id.",
        fontsize=7.5, color=GRAY,
    )

    save(fig, "Entidad-Relacion", "diagrama_entidad_relacion.png")

# ================================================================
#  4. DIAGRAMA DE FLUJO DE DATOS
# ================================================================

def diagrama_flujo_datos():
    fig, ax = canvas("TutorMatch — Diagrama de Flujo de Datos (DFD Nivel 1)", 22.2, 16)
    ax.set_ylim(0, 16)

    # ── Entidades externas (rectángulos con doble borde) ────────
    def entity(x, y, w, h, name, color=NAVY):
        box(ax, x, y, w, h, "", color, "#e2e8f0", bold=True, border=2.5)
        ax.text(x + w / 2, y + h / 2, name, ha="center", va="center",
                fontsize=11, fontweight="bold", color=DARK)

    entity(0.5, 12.1, 3.2, 1.2, "ESTUDIANTE")
    entity(0.5, 7.3, 3.2, 1.2, "DOCENTE\n(Tutor / Revisor)")
    entity(0.5, 2.0, 3.2, 1.2, "DER\n(Administrador)")

    # ── Procesos (círculos/cajas redondeadas) ───────────────────
    def proceso(x, y, w, h, num, name, color):
        box(ax, x, y, w, h, "", color, "#ffffff", border=2, radius=0.15)
        # número
        ax.add_patch(FancyBboxPatch(
            (x, y + h - 0.4), 0.6, 0.4,
            boxstyle="round,pad=0.02,rounding_size=0.04",
            linewidth=0, facecolor=color,
        ))
        ax.text(x + 0.3, y + h - 0.2, str(num), ha="center", va="center",
                fontsize=9, fontweight="bold", color=WHITE)
        ax.text(x + w / 2, y + h / 2 - 0.1, name, ha="center", va="center",
                fontsize=9, fontweight="bold", color=DARK, linespacing=1.4)

    proceso(6.2, 12.0, 3.6, 1.5, 1, "Autenticación\nInstitucional", BLUE)
    proceso(6.2, 9.0, 3.6, 1.5, 2, "Motor de\nRecomendación IA", PURPLE)
    proceso(6.2, 6.0, 3.6, 1.5, 3, "Gestión de\nPropuestas", GREEN)
    proceso(6.2, 3.0, 3.6, 1.5, 4, "Asignación de\nRevisores", ORANGE)
    proceso(6.2, 0.3, 3.6, 1.5, 5, "Administración\ny Reportes", RED)

    proceso(10.8, 9.6, 3.6, 1.5, 6, "Servicio PyTorch\nCNN + BiLSTM", PURPLE)
    proceso(10.8, 6.0, 3.6, 1.5, 7, "Sistema de\nNotificaciones", CYAN)

    # ── Almacenes de datos ──────────────────────────────────────
    def almacen(x, y, w, h, code, name, color):
        ax.add_patch(Rectangle((x, y), w, h, fc="#f8fafc", ec=color, lw=1.8))
        ax.plot([x + 0.5, x + 0.5], [y, y + h], color=color, lw=1.5)
        ax.text(x + 0.25, y + h / 2, code, ha="center", va="center",
                fontsize=8, fontweight="bold", color=color)
        ax.text(x + 0.5 + (w - 0.5) / 2, y + h / 2, name, ha="center",
                va="center", fontsize=8.5, color=DARK)

    almacen(15.7, 14.2, 4.7, 0.65, "D1", "usuarios (PostgreSQL)", BLUE)
    almacen(15.7, 13.2, 4.7, 0.65, "D2", "docente_perfiles (PostgreSQL)", GREEN)
    almacen(15.7, 12.2, 4.7, 0.65, "D3", "proyectos_grado (PostgreSQL)", PURPLE)
    almacen(15.7, 11.2, 4.7, 0.65, "D4", "proyecto_revisores (PostgreSQL)", ORANGE)
    almacen(15.7, 10.2, 4.7, 0.65, "D5", "notificaciones (PostgreSQL)", RED)
    almacen(15.7, 9.2, 4.7, 0.65, "D6", "artefactos modelo (archivos)", PURPLE)
    almacen(15.7, 8.2, 4.7, 0.65, "D7", "uploads PDFs (filesystem)", GRAY)

    # ── Flujos de datos (flechas etiquetadas) ───────────────────

    # Estudiante → P1 (login)
    arrow(ax, (3.7, 12.9), (6.2, 13.0), "email + código SAGA", BLUE, lw=1.8, label_pos=(4.95, 13.45))

    # P1 → D1
    arrow(ax, (9.8, 13.2), (15.7, 14.52), "verificar credenciales", BLUE, lw=1.2, label_pos=(12.75, 13.9))

    # P1 → retorno
    arrow(ax, (6.2, 12.3), (3.7, 12.3), "token + sesión", BLUE, lw=1.2, label_pos=(4.95, 11.95))

    # Estudiante → P2 (tema)
    arrow(ax, (3.7, 12.2), (6.2, 9.7), "título tentativo", PURPLE, lw=1.8, label_pos=(4.95, 11.0))

    # P2 → P6 (modelo)
    arrow(ax, (9.8, 10.0), (10.8, 10.5), "POST /recomendar", PURPLE, lw=1.5, label_pos=(10.3, 10.8))

    # P6 → D6 (artefactos)
    arrow(ax, (14.4, 10.0), (15.7, 9.52), "pesos + vocab", PURPLE, lw=1.2, label_pos=(15.05, 10.25))

    # P6 → retorno
    arrow(ax, (10.8, 9.9), (9.8, 9.6), "ranking + afinidad %", PURPLE, lw=1.2, label_pos=(10.3, 9.2))

    # P2 → D2
    routed_arrow(
        ax, [(9.8, 10.1), (10.0, 11.8), (15.3, 11.8), (15.7, 13.52)],
        "consulta especialidades", GREEN, lw=1.2, label_pos=(12.65, 12.0),
    )

    # P2 → retorno estudiante
    arrow(ax, (6.2, 9.4), (3.7, 12.4), "docentes recomendados", PURPLE, lw=1.2, label_pos=(4.95, 10.1))

    # Estudiante → P3 (propuesta)
    arrow(ax, (3.7, 12.2), (6.2, 6.8), "2 docentes + PDF", GREEN, lw=1.8, label_pos=(4.95, 8.9))

    # P3 → D3
    routed_arrow(
        ax, [(9.8, 6.8), (10.0, 8.0), (15.3, 8.0), (15.7, 12.52)],
        "INSERT propuestas", PURPLE, lw=1.2, label_pos=(12.65, 8.25),
    )

    # P3 → D7 (PDF)
    routed_arrow(
        ax, [(9.8, 6.5), (10.0, 5.2), (15.3, 5.2), (15.7, 8.52)],
        "guardar PDF", GRAY, lw=1.2, label_pos=(12.65, 5.45),
    )

    # P3 → P7 (notificaciones)
    arrow(ax, (9.8, 6.5), (10.8, 6.5), "notificar docentes", CYAN, lw=1.5, label_pos=(10.3, 7.0))

    # P7 → D5
    arrow(ax, (14.4, 6.8), (15.7, 10.52), "INSERT notificaciones", RED, lw=1.2, label_pos=(15.05, 8.9))

    # Docente → P3 (responder)
    arrow(ax, (3.7, 8.0), (6.2, 7.2), "aceptar / rechazar", GREEN, lw=1.8, label_pos=(4.95, 8.35))

    # P3 → Docente (resultado)
    arrow(ax, (6.2, 6.8), (3.7, 7.7), "actualización estado", GREEN, lw=1.2, label_pos=(4.95, 6.45))

    # DER → P4 (asignar revisor)
    arrow(ax, (3.7, 2.7), (6.2, 3.8), "confirmar revisor", ORANGE, lw=1.8, label_pos=(4.95, 4.05))

    # P4 → D4
    arrow(ax, (9.8, 3.8), (15.7, 11.52), "asignar/descartar", ORANGE, lw=1.2, label_pos=(12.75, 7.9))

    # DER → P5 (admin)
    arrow(ax, (3.7, 2.4), (6.2, 1.1), "crear/eliminar usuarios\nconsultar reportes", RED, lw=1.8, label_pos=(4.95, 1.8))

    # P5 → D1
    routed_arrow(
        ax, [(9.8, 1.0), (10.2, 0.2), (21.0, 0.2), (21.0, 14.52), (20.4, 14.52)],
        "CRUD usuarios", BLUE, lw=1.2, label_pos=(15.0, 0.48),
    )

    # ── Leyenda ─────────────────────────────────────────────────
    box(ax, 15.7, 3.2, 4.7, 3.5, "", DARK, "#f8fafc", border=1)
    ax.text(18.05, 6.35, "Leyenda DFD", ha="center", fontsize=9.5, fontweight="bold", color=DARK)
    items = [
        ("□ doble borde", "Entidad externa (actor)"),
        ("○ redondeado", "Proceso (transformación)"),
        ("═ línea abierta", "Almacén de datos"),
        ("→ flecha", "Flujo de datos"),
    ]
    for i, (sym, desc) in enumerate(items):
        yy = 5.9 - i * 0.48
        ax.text(16.0, yy, sym, fontsize=8.5, fontweight="bold", color=NAVY)
        ax.text(17.5, yy, desc, fontsize=8, color=DARK)

    ax.text(18.05, 3.55, "5 tablas PostgreSQL\n2 almacenes locales\n7 procesos principales",
            ha="center", fontsize=8, color=GRAY)

    save(fig, "Flujo de datos", "flujo_de_datos.png")


# ================================================================
#  MAIN
# ================================================================

def main():
    print("Generando diagramas de TutorMatch...\n")
    diagrama_despliegue()
    diagrama_clases()
    diagrama_entidad_relacion()
    diagrama_flujo_datos()
    print("\nTodos los diagramas generados exitosamente.")


if __name__ == "__main__":
    main()
