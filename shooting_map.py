"""Mapa de tiro de 13 posiciones, rutinas de lanzamiento y registro diario por posición."""

from __future__ import annotations

import os
from typing import Any

import matplotlib.patches as patches
import matplotlib.pyplot as plt
import pandas as pd

# 13 posiciones basadas en el mapa de media cancha (coordenadas en metros, aro en (0, 1.575))
# Ancho de cancha: -7.5 a +7.5 m | Largo media cancha: 0 (línea de fondo) a 14.0 m
SHOOTING_SPOTS: list[dict[str, Any]] = [
    {"id": 1, "name": "Zona corta izquierda", "zone": "Pintura", "x": -2.2, "y": 2.4},
    {"id": 2, "name": "Tiro libre / Centro pintura", "zone": "Pintura", "x": 0.0, "y": 5.2},
    {"id": 3, "name": "Zona corta derecha", "zone": "Pintura", "x": 2.2, "y": 2.4},
    {"id": 4, "name": "Media distancia esquina izq.", "zone": "Media Distancia", "x": -4.6, "y": 2.2},
    {"id": 5, "name": "Media distancia 45° izq.", "zone": "Media Distancia", "x": -3.6, "y": 5.6},
    {"id": 6, "name": "Media distancia frontal", "zone": "Media Distancia", "x": 0.0, "y": 6.8},
    {"id": 7, "name": "Media distancia 45° der.", "zone": "Media Distancia", "x": 3.6, "y": 5.6},
    {"id": 8, "name": "Media distancia esquina der.", "zone": "Media Distancia", "x": 4.6, "y": 2.2},
    {"id": 9, "name": "Triple esquina izquierda", "zone": "Triple", "x": -6.9, "y": 1.8},
    {"id": 10, "name": "Triple 45° izquierda", "zone": "Triple", "x": -5.6, "y": 6.4},
    {"id": 11, "name": "Triple frontal", "zone": "Triple", "x": 0.0, "y": 9.1},
    {"id": 12, "name": "Triple 45° derecha", "zone": "Triple", "x": 5.6, "y": 6.4},
    {"id": 13, "name": "Triple esquina derecha", "zone": "Triple", "x": 6.9, "y": 1.8},
]

SHOOTING_ROUTINES: dict[str, dict[str, Any]] = {
    "Circuito Completo (13 posiciones)": {
        "spot_ids": list(range(1, 14)),
        "default_attempts": 10,
        "description": "Recorrido completo por pintura, media distancia y línea de 3 puntos.",
    },
    "Pintura y Corta Distancia (1 a 3)": {
        "spot_ids": [1, 2, 3],
        "default_attempts": 15,
        "description": "Enfoque en definición cercana, flotadoras y tiro libre.",
    },
    "Media Distancia (4 a 8)": {
        "spot_ids": [4, 5, 6, 7, 8],
        "default_attempts": 10,
        "description": "Tiros de 2 puntos tras recepción o 1 bote desde los 5 ángulos.",
    },
    "Perímetro / Triples (9 a 13)": {
        "spot_ids": [9, 10, 11, 12, 13],
        "default_attempts": 10,
        "description": "Lanzamientos de 3 puntos desde esquinas, 45° y eje central.",
    },
}


def _spot_color(pct: float | None) -> tuple[str, str]:
    """Devuelve (color_fondo, color_texto) según efectividad."""
    if pct is None:
        return ("#FFFFFF", "#0F172A")
    if pct >= 70.0:
        return ("#16A34A", "#FFFFFF")  # Verde alto
    if pct >= 45.0:
        return ("#F59E0B", "#0F172A")  # Ámbar medio
    return ("#DC2626", "#FFFFFF")      # Rojo a mejorar


def draw_shooting_map(
    spot_stats: dict[int, tuple[int, int]] | None = None,
    active_ids: list[int] | None = None,
    title: str = "Mapa de Tiro (13 Posiciones)",
) -> plt.Figure:
    """Dibuja la media cancha con las 13 posiciones numeradas y su efectividad."""
    fig, ax = plt.subplots(figsize=(7.2, 5.6), dpi=150)
    ax.set_facecolor("#FEF9C3")  # Amarillo suave tipo tabla de tiro

    # Zona exterior de 3 puntos (fondo dorado/naranja claro)
    court_bg = patches.Rectangle((-7.5, 0), 15.0, 14.0, facecolor="#FDE047", edgecolor="#1E293B", linewidth=2)
    ax.add_patch(court_bg)

    # Semicírculo interior de 3 puntos (crema claro)
    three_arc_fill = patches.Wedge((0, 1.575), 6.75, 0, 180, facecolor="#FEFCE8", edgecolor="none")
    ax.add_patch(three_arc_fill)
    left_corner_fill = patches.Rectangle((-6.75, 0), 13.5, 1.575, facecolor="#FEFCE8", edgecolor="none")
    ax.add_patch(left_corner_fill)

    # Pintura (naranja suave)
    paint = patches.Rectangle((-2.45, 0), 4.9, 5.8, facecolor="#FDBA74", edgecolor="#1E293B", linewidth=1.6)
    ax.add_patch(paint)

    # Círculo de tiro libre
    ft_top = patches.Arc((0, 5.8), 3.6, 3.6, angle=0, theta1=0, theta2=180, edgecolor="#1E293B", linewidth=1.5)
    ft_bot = patches.Arc(
        (0, 5.8), 3.6, 3.6, angle=0, theta1=180, theta2=360, edgecolor="#1E293B", linewidth=1.3, linestyle="--"
    )
    ax.add_patch(ft_top)
    ax.add_patch(ft_bot)

    # Línea de 3 puntos FIBA (esquinas rectas + arco)
    ax.plot([-6.6, -6.6], [0, 2.99], color="#1E293B", linewidth=1.8)
    ax.plot([6.6, 6.6], [0, 2.99], color="#1E293B", linewidth=1.8)
    three_arc = patches.Arc((0, 1.575), 13.5, 13.5, angle=0, theta1=12, theta2=168, edgecolor="#1E293B", linewidth=1.8)
    ax.add_patch(three_arc)

    # Tablero y aro
    ax.plot([-0.9, 0.9], [1.2, 1.2], color="#0F172A", linewidth=2.5)
    hoop = patches.Circle((0, 1.575), 0.23, facecolor="none", edgecolor="#EA580C", linewidth=2.2)
    ax.add_patch(hoop)

    # Borde exterior de la media cancha
    border = patches.Rectangle((-7.5, 0), 15.0, 14.0, facecolor="none", edgecolor="#0F172A", linewidth=2.2)
    ax.add_patch(border)

    # Dibujar las 13 posiciones
    for spot in SHOOTING_SPOTS:
        sid = spot["id"]
        is_active = active_ids is None or sid in active_ids
        made, att = (0, 0)
        if spot_stats and sid in spot_stats:
            made, att = spot_stats[sid]

        pct = (made / att * 100.0) if att > 0 else None
        fill_col, txt_col = _spot_color(pct)
        alpha = 1.0 if is_active else 0.35

        circle = patches.Circle(
            (spot["x"], spot["y"]),
            radius=0.62,
            facecolor=fill_col,
            edgecolor="#0F172A",
            linewidth=1.8,
            alpha=alpha,
            zorder=5,
        )
        ax.add_patch(circle)

        ax.text(
            spot["x"],
            spot["y"],
            str(sid),
            ha="center",
            va="center",
            fontsize=11,
            fontweight="bold",
            color=txt_col,
            alpha=alpha,
            zorder=6,
        )

        if att > 0:
            ax.text(
                spot["x"],
                spot["y"] - 0.88,
                f"{made}/{att} ({pct:.0f}%)",
                ha="center",
                va="top",
                fontsize=7.5,
                fontweight="bold",
                color="#0F172A",
                bbox=dict(boxstyle="round,pad=0.15", facecolor="#FFFFFF", edgecolor="#CBD5E1", alpha=0.9),
                zorder=7,
            )

    ax.set_xlim(-7.8, 7.8)
    ax.set_ylim(-0.4, 12.2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=13, fontweight="bold", color="#0F172A", pad=8)
    fig.tight_layout()
    return fig


def get_log_columns() -> list[str]:
    """Devuelve las columnas estándar del registro diario por posición."""
    cols = ["fecha", "jugador", "categoria", "rutina", "total_convertidos", "total_intentos", "efectividad_pct"]
    for s in SHOOTING_SPOTS:
        sid = s["id"]
        cols.extend([f"p{sid}_conv", f"p{sid}_int"])
    return cols


def load_shooting_log(csv_path: str) -> pd.DataFrame:
    """Carga el registro diario desde CSV o devuelve un DataFrame vacío con esquema."""
    if os.path.exists(csv_path):
        try:
            df = pd.read_csv(csv_path)
            if "fecha" in df.columns:
                return df
        except Exception:
            pass
    return pd.DataFrame(columns=get_log_columns())


def save_shooting_log(df: pd.DataFrame, csv_path: str) -> None:
    """Guarda el registro diario en CSV."""
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    df.to_csv(csv_path, index=False)


def build_daily_record(
    fecha_str: str,
    jugador: str,
    categoria: str,
    rutina: str,
    spot_stats: dict[int, tuple[int, int]],
) -> dict[str, Any]:
    """Construye una fila del registro diario con totales y detalle por posición."""
    total_conv = sum(v[0] for v in spot_stats.values())
    total_int = sum(v[1] for v in spot_stats.values())
    pct = round((total_conv / total_int * 100.0), 1) if total_int > 0 else 0.0

    row: dict[str, Any] = {
        "fecha": fecha_str,
        "jugador": jugador.strip() if jugador.strip() else "Jugador/a",
        "categoria": categoria,
        "rutina": rutina,
        "total_convertidos": total_conv,
        "total_intentos": total_int,
        "efectividad_pct": pct,
    }
    for s in SHOOTING_SPOTS:
        sid = s["id"]
        conv, att = spot_stats.get(sid, (0, 0))
        row[f"p{sid}_conv"] = conv
        row[f"p{sid}_int"] = att
    return row
