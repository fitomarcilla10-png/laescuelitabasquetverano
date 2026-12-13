"""Aplicación Streamlit para armar entrenamientos de básquetbol y registrar lanzamientos."""

from __future__ import annotations

import datetime
import os
import random

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from drills_db import (
    CATEGORIES,
    DRILLS,
    FUNDAMENTALS,
    filter_drills,
    generate_workout,
    map_age_to_category,
)
from shooting_map import (
    SHOOTING_ROUTINES,
    SHOOTING_SPOTS,
    build_daily_record,
    draw_shooting_map,
    load_shooting_log,
    save_shooting_log,
)

LOG_CSV_PATH = os.path.join("data", "shooting_log.csv")

st.set_page_config(
    page_title="BasketLab | Armador de Entrenamientos",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-badge {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        background-color: #FFEDD5;
        color: #C2410C;
        margin-bottom: 0.35rem;
    }
    .cat-box {
        padding: 0.9rem 1.1rem;
        border-radius: 0.6rem;
        background-color: #FFFFFF;
        border-left: 5px solid #EA580C;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
        margin-bottom: 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def build_export_text(
    player_name: str,
    age: int,
    category_label: str,
    fundamentals: list[str],
    total_minutes: int,
    level: str,
    mode: str,
    plan: list[dict],
) -> str:
    """Genera el texto en Markdown descargable con el plan completo."""
    today = datetime.date.today().strftime("%d/%m/%Y")
    name_str = player_name.strip() if player_name.strip() else "Jugador/a"
    lines = [
        f"# Plan de Entrenamiento de Básquetbol - {name_str}",
        f"- **Fecha:** {today}",
        f"- **Edad / Categoría:** {age} años ({category_label})",
        f"- **Fundamentos:** {', '.join(fundamentals) if fundamentals else 'Integral'}",
        f"- **Duración total:** {total_minutes} minutos | **Nivel:** {level} | **Modalidad:** {mode}",
        "",
        "## Resumen de Bloques",
        "| Bloque | Tiempo | Ejercicio | Series / Reps |",
        "| :--- | :---: | :--- | :--- |",
    ]
    for item in plan:
        lines.append(
            f"| {item['block']} | {item['assigned_minutes']} min | {item['name']} | {item['reps']} |"
        )

    lines.append("")
    lines.append("## Detalle de Ejercicios")
    for idx, item in enumerate(plan, start=1):
        lines.extend(
            [
                f"### {idx}. {item['name']} ({item['block']} - {item['assigned_minutes']} min)",
                f"- **Series / Repeticiones:** {item['reps']}",
                f"- **Desarrollo:** {item['description']}",
                f"- **Puntos clave:** {item['coaching_points']}",
                f"- **Variante / Progresión:** {item['progression']}",
                "",
            ]
        )
    return "\n".join(lines)


def init_state() -> None:
    """Inicializa variables de sesión."""
    if "workout_plan" not in st.session_state:
        st.session_state.workout_plan = []
    if "seed" not in st.session_state:
        st.session_state.seed = 42
    if "shooting_log" not in st.session_state:
        st.session_state.shooting_log = load_shooting_log(LOG_CSV_PATH)


init_state()

# --- SIDEBAR: PERFIL DEL JUGADOR Y OBJETIVOS ---
with st.sidebar:
    st.header("🏀 Configurá tu sesión")
    player_name = st.text_input("Tu nombre (opcional)", placeholder="Ej: Facundo")

    age = st.number_input("Tu edad (años)", min_value=6, max_value=60, value=14, step=1)
    auto_cat = map_age_to_category(int(age))

    cat_keys = list(CATEGORIES.keys())
    category_label = st.selectbox(
        "Categoría",
        options=cat_keys,
        index=cat_keys.index(auto_cat),
        help="Se selecciona automáticamente según tu edad, pero podés ajustarla manualmente.",
    )

    fundamentals = st.multiselect(
        "Fundamento(s) a trabajar",
        options=FUNDAMENTALS,
        default=["Tiro y Mecánica", "Bote y Manejo de Balón"],
        help="Elegí uno o más fundamentos para orientar los ejercicios.",
    )

    col_d, col_l = st.columns(2)
    with col_d:
        total_minutes = st.select_slider(
            "Duración (min)", options=[30, 45, 60, 75, 90], value=60
        )
    with col_l:
        level = st.selectbox("Nivel", options=["Inicial", "Intermedio", "Avanzado"], index=1)

    mode = st.radio("¿Cómo entrenás hoy?", options=["Solo", "Con compañero"], horizontal=True)

    equipment = st.multiselect(
        "Materiales disponibles",
        options=["Aro", "Conos", "Pelota de tenis"],
        default=["Aro", "Conos"],
        help="El balón de básquet se asume siempre disponible.",
    )

    generate_clicked = st.button("🚀 Armar nuevo entrenamiento", type="primary", use_container_width=True)

if generate_clicked or not st.session_state.workout_plan:
    if generate_clicked:
        st.session_state.seed = random.randint(1, 100000)
    st.session_state.workout_plan = generate_workout(
        category_label=category_label,
        fundamentals=fundamentals,
        total_minutes=int(total_minutes),
        level=level,
        mode=mode,
        available_equipment=equipment,
        seed=st.session_state.seed,
    )

# --- CONTENIDO PRINCIPAL ---
st.title("🏀 BasketLab — Armador de Entrenamientos")
st.caption("Diseñá tu rutina personalizada según tu edad, tus objetivos técnicos y registrá tu efectividad de tiro.")

cat_meta = CATEGORIES[category_label]
st.markdown(
    f"""
    <div class="cat-box">
        <strong>Enfoque para {category_label}:</strong> {cat_meta['focus']}<br>
        <span style="color:#475569; font-size:0.92rem;">💡 <em>Consejo de entrenador:</em> {cat_meta['tips']}</span>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_plan, tab_shooting, tab_library = st.tabs(
    ["📋 Mi Entrenamiento", "🎯 Mapa de Tiro y Registro Diario", "📚 Biblioteca de Ejercicios"]
)

# ==============================================================================
# TAB 1: PLAN DE ENTRENAMIENTO
# ==============================================================================
with tab_plan:
    plan = st.session_state.workout_plan
    if not plan:
        st.warning("No se encontraron ejercicios con esa combinación exacta. Probá sumar 'Aro' o cambiar el fundamento.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Duración total", f"{sum(d['assigned_minutes'] for d in plan)} min")
        m2.metric("Ejercicios", len(plan))
        m3.metric("Categoría", cat_meta["code"])
        m4.metric("Modalidad", mode)

        completed_count = sum(
            1 for i, drill in enumerate(plan) if st.session_state.get(f"done_{i}_{drill['id']}", False)
        )
        st.progress(
            completed_count / len(plan),
            text=f"Progreso en cancha: {completed_count} de {len(plan)} ejercicios completados",
        )
        st.divider()

        for idx, drill in enumerate(plan):
            with st.container(border=True):
                top_left, top_right = st.columns([4, 1])
                with top_left:
                    st.markdown(
                        f"<span class='block-badge'>{drill['block']} · {drill['assigned_minutes']} min</span>",
                        unsafe_allow_html=True,
                    )
                    st.subheader(f"{idx + 1}. {drill['name']}")
                with top_right:
                    st.checkbox("Hecho", key=f"done_{idx}_{drill['id']}")
                    if st.button("🔄 Cambiar", key=f"swap_{idx}_{drill['id']}", use_container_width=True):
                        current_ids = {d["id"] for d in plan}
                        alts = [
                            d
                            for d in filter_drills(
                                category_label, fundamentals, level, mode, equipment, block=drill["block"]
                            )
                            if d["id"] not in current_ids
                        ]
                        if not alts:
                            alts = [
                                d
                                for d in DRILLS
                                if d["block"] == drill["block"] and d["id"] not in current_ids
                            ]
                        if alts:
                            new_drill = dict(random.choice(alts))
                            new_drill["assigned_minutes"] = drill["assigned_minutes"]
                            new_drill["block_goal"] = drill.get("block_goal", "")
                            st.session_state.workout_plan[idx] = new_drill
                            st.rerun()
                        else:
                            st.toast("No hay más ejercicios alternativos en este bloque con los filtros actuales.")

                st.write(f"**Series / Repeticiones:** {drill['reps']}")
                st.write(drill["description"])

                c1, c2 = st.columns(2)
                with c1:
                    st.info(f"**Puntos clave:** {drill['coaching_points']}")
                with c2:
                    st.success(f"**Variante / Progresión:** {drill['progression']}")

        st.divider()
        export_md = build_export_text(
            player_name=player_name,
            age=int(age),
            category_label=category_label,
            fundamentals=fundamentals,
            total_minutes=int(total_minutes),
            level=level,
            mode=mode,
            plan=plan,
        )
        col_dl1, col_dl2 = st.columns(2)
        with col_dl1:
            st.download_button(
                label="⬇️ Descargar plan (.md)",
                data=export_md,
                file_name=f"entrenamiento_{cat_meta['code'].lower()}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with col_dl2:
            st.download_button(
                label="📄 Descargar plan para imprimir (.txt)",
                data=export_md.replace("# ", "").replace("## ", "").replace("### ", "").replace("**", ""),
                file_name=f"entrenamiento_{cat_meta['code'].lower()}.txt",
                mime="text/plain",
                use_container_width=True,
            )

# ==============================================================================
# TAB 2: MAPA DE TIRO Y REGISTRO DIARIO POR POSICIÓN
# ==============================================================================
with tab_shooting:
    st.subheader("🎯 Rutina de Lanzamiento y Mapa de Tiro (13 Posiciones)")
    st.caption(
        "Elegí tu rutina de tiro, cargá los convertidos en cada espacio numerado de la cancha y guardá tu registro diario."
    )

    col_r1, col_r2, col_r3 = st.columns([2, 1, 1])
    with col_r1:
        routine_name = st.selectbox("Rutina / Rango de tiro", options=list(SHOOTING_ROUTINES.keys()))
    with col_r2:
        shoot_date = st.date_input("Fecha de entrenamiento", value=datetime.date.today())
    with col_r3:
        default_att = SHOOTING_ROUTINES[routine_name]["default_attempts"]
        attempts_per_spot = st.number_input(
            "Tiros por posición", min_value=1, max_value=100, value=default_att, step=1
        )

    routine_info = SHOOTING_ROUTINES[routine_name]
    active_ids: list[int] = routine_info["spot_ids"]
    st.info(f"**Objetivo de la rutina:** {routine_info['description']}")

    # Cargar valores ingresados para cada posición activa
    col_map, col_inputs = st.columns([1.15, 1.25])

    spot_stats: dict[int, tuple[int, int]] = {}
    with col_inputs:
        st.markdown("#### Registro de convertidos por espacio")
        zone_tabs = st.tabs(["Pintura (1–3)", "Media Distancia (4–8)", "Triples (9–13)"])
        zones_order = ["Pintura", "Media Distancia", "Triple"]

        for z_tab, z_name in zip(zone_tabs, zones_order):
            with z_tab:
                z_spots = [s for s in SHOOTING_SPOTS if s["zone"] == z_name]
                for spot in z_spots:
                    sid = spot["id"]
                    is_active = sid in active_ids
                    c_lbl, c_conv, c_int = st.columns([1.8, 1, 1])
                    with c_lbl:
                        prefix = "🟢" if is_active else "⚪"
                        st.markdown(f"**{prefix} Posición {sid}**<br><small>{spot['name']}</small>", unsafe_allow_html=True)
                    with c_int:
                        att = st.number_input(
                            "Intentos",
                            min_value=0,
                            max_value=500,
                            value=int(attempts_per_spot) if is_active else 0,
                            step=1,
                            key=f"att_{sid}_{routine_name}_{attempts_per_spot}",
                        )
                    with c_conv:
                        conv = st.number_input(
                            "Convertidos",
                            min_value=0,
                            max_value=max(0, int(att)),
                            value=0,
                            step=1,
                            key=f"conv_{sid}",
                        )
                    spot_stats[sid] = (int(conv), int(att))

        save_btn = st.button("💾 Guardar registro del día", type="primary", use_container_width=True)
        if save_btn:
            new_row = build_daily_record(
                fecha_str=shoot_date.strftime("%Y-%m-%d"),
                jugador=player_name,
                categoria=cat_meta["code"],
                rutina=routine_name,
                spot_stats=spot_stats,
            )
            df_log = st.session_state.shooting_log
            new_df = pd.concat([df_log, pd.DataFrame([new_row])], ignore_index=True)
            st.session_state.shooting_log = new_df
            save_shooting_log(new_df, LOG_CSV_PATH)
            st.success(
                f"Registro guardado: {new_row['total_convertidos']}/{new_row['total_intentos']} "
                f"({new_row['efectividad_pct']}%) el {new_row['fecha']}."
            )

    with col_map:
        map_mode = st.radio(
            "Vista del mapa",
            options=["Sesión actual", "Promedio histórico acumulado"],
            horizontal=True,
        )
        df_hist = st.session_state.shooting_log

        if map_mode == "Promedio histórico acumulado" and not df_hist.empty:
            hist_stats: dict[int, tuple[int, int]] = {}
            for s in SHOOTING_SPOTS:
                sid = s["id"]
                c_col, i_col = f"p{sid}_conv", f"p{sid}_int"
                if c_col in df_hist.columns and i_col in df_hist.columns:
                    hist_stats[sid] = (int(df_hist[c_col].sum()), int(df_hist[i_col].sum()))
            fig_map = draw_shooting_map(
                spot_stats=hist_stats,
                active_ids=None,
                title="Mapa de Calor Histórico (Acumulado)",
            )
        else:
            fig_map = draw_shooting_map(
                spot_stats=spot_stats,
                active_ids=active_ids,
                title=f"Mapa de Tiro — {shoot_date.strftime('%d/%m/%Y')}",
            )

        st.pyplot(fig_map, use_container_width=True)
        plt.close(fig_map)
        st.caption("Colores: 🟢 ≥ 70% | 🟡 45%–69% | 🔴 < 45% | ⚪ Sin tiros registrados")

    # --- RESUMEN DE LA SESIÓN ACTUAL Y HISTORIAL DIARIO ---
    st.divider()
    cur_conv = sum(v[0] for v in spot_stats.values())
    cur_int = sum(v[1] for v in spot_stats.values())
    cur_pct = (cur_conv / cur_int * 100.0) if cur_int > 0 else 0.0

    best_spot_txt = "—"
    scored_spots = [(sid, c / a * 100.0) for sid, (c, a) in spot_stats.items() if a > 0]
    if scored_spots:
        best_sid, best_pct = max(scored_spots, key=lambda x: x[1])
        best_spot_txt = f"Pos. {best_sid} ({best_pct:.0f}%)"

    sm1, sm2, sm3, sm4 = st.columns(4)
    sm1.metric("Convertidos hoy", cur_conv)
    sm2.metric("Intentos hoy", cur_int)
    sm3.metric("Efectividad hoy", f"{cur_pct:.1f}%")
    sm4.metric("Mejor posición hoy", best_spot_txt)

    st.markdown("#### 📅 Registro Diario por Posición")
    df_log = st.session_state.shooting_log

    col_csv1, col_csv2 = st.columns(2)
    with col_csv1:
        st.download_button(
            label="⬇️ Descargar historial completo (.csv)",
            data=df_log.to_csv(index=False).encode("utf-8"),
            file_name="registro_tiro_diario.csv",
            mime="text/csv",
            use_container_width=True,
            disabled=df_log.empty,
        )
    with col_csv2:
        uploaded_csv = st.file_uploader(
            "📤 Importar historial guardado (.csv)",
            type=["csv"],
            label_visibility="collapsed",
        )
        if uploaded_csv is not None:
            try:
                imported = pd.read_csv(uploaded_csv)
                if "fecha" in imported.columns and "p1_conv" in imported.columns:
                    st.session_state.shooting_log = imported
                    save_shooting_log(imported, LOG_CSV_PATH)
                    st.success("Historial importado correctamente.")
                    st.rerun()
                else:
                    st.error("El archivo CSV no tiene el formato esperado de BasketLab.")
            except Exception as exc:
                st.error(f"No se pudo leer el archivo: {exc}")

    if df_log.empty:
        st.info("Todavía no hay registros guardados. Cargá tus convertidos y presioná 'Guardar registro del día'.")
    else:
        # Tabla resumen legible por posición
        display_df = df_log.copy()
        for s in SHOOTING_SPOTS:
            sid = s["id"]
            c_col, i_col = f"p{sid}_conv", f"p{sid}_int"
            if c_col in display_df.columns and i_col in display_df.columns:
                display_df[f"P{sid}"] = (
                    display_df[c_col].astype(int).astype(str) + "/" + display_df[i_col].astype(int).astype(str)
                )

        summary_cols = ["fecha", "jugador", "categoria", "rutina", "total_convertidos", "total_intentos", "efectividad_pct"] + [
            f"P{s['id']}" for s in SHOOTING_SPOTS
        ]
        st.dataframe(
            display_df[summary_cols].sort_values("fecha", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

        # Gráfico de evolución diaria
        if len(df_log) >= 1:
            st.markdown("##### Evolución diaria de efectividad (%)")
            chart_df = df_log.groupby("fecha", as_index=False)["efectividad_pct"].mean().sort_values("fecha")
            st.line_chart(chart_df.set_index("fecha")["efectividad_pct"], height=220)

# ==============================================================================
# TAB 3: BIBLIOTECA DE EJERCICIOS
# ==============================================================================
with tab_library:
    st.subheader("Explorá todos los ejercicios disponibles")
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        lib_fund = st.selectbox("Filtrar por fundamento", options=["Todos"] + FUNDAMENTALS)
    with col_f2:
        lib_cat = st.selectbox(
            "Filtrar por categoría", options=["Todas"] + [c["code"] for c in CATEGORIES.values()]
        )

    filtered_lib = DRILLS
    if lib_fund != "Todos":
        filtered_lib = [d for d in filtered_lib if lib_fund in d["fundamentals"]]
    if lib_cat != "Todas":
        filtered_lib = [d for d in filtered_lib if lib_cat in d["categories"]]

    st.write(f"Mostrando **{len(filtered_lib)}** ejercicios:")
    for d in filtered_lib:
        with st.expander(f"[{d['block']}] {d['name']} — {', '.join(d['fundamentals'])}"):
            st.write(
                f"**Categorías:** {', '.join(d['categories'])} | **Modalidad:** {', '.join(d['mode'])} | "
                f"**Material:** {', '.join(d['equipment'])}"
            )
            st.write(f"**Series:** {d['reps']}")
            st.write(d["description"])
            st.caption(f"Puntos clave: {d['coaching_points']}")
            if st.button("➕ Agregar a mi entrenamiento actual", key=f"add_lib_{d['id']}"):
                added = dict(d)
                added["assigned_minutes"] = d["base_minutes"]
                st.session_state.workout_plan.append(added)
                st.toast(f"Se agregó '{d['name']}' a tu entrenamiento.")
