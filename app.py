"""Aplicación Streamlit para armar entrenamientos, registrar lanzamientos y sincronizar con Google Sheets."""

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
from gsheets_sync import (
    DEFAULT_SPREADSHEET_ID,
    TRAINING_COLUMNS,
    append_row_to_sheet_and_csv,
    is_gsheets_configured,
    load_worksheet_df,
)
from shooting_map import (
    SHOOTING_ROUTINES,
    SHOOTING_SPOTS,
    build_daily_record,
    draw_shooting_map,
    get_log_columns,
)

SHOOTING_CSV_PATH = os.path.join("data", "shooting_log.csv")
TRAINING_CSV_PATH = os.path.join("data", "training_log.csv")
SPREADSHEET_URL = f"https://docs.google.com/spreadsheets/d/{DEFAULT_SPREADSHEET_ID}/edit"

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


def refresh_logs() -> None:
    """Recarga los historiales desde Google Sheets o CSV local."""
    st.session_state.shooting_log = load_worksheet_df(
        "Mapa_de_Tiro", SHOOTING_CSV_PATH, get_log_columns()
    )
    st.session_state.training_log = load_worksheet_df(
        "Entrenamientos", TRAINING_CSV_PATH, TRAINING_COLUMNS
    )


def init_state() -> None:
    """Inicializa variables de sesión."""
    if "workout_plan" not in st.session_state:
        st.session_state.workout_plan = []
    if "seed" not in st.session_state:
        st.session_state.seed = 42
    if "shooting_log" not in st.session_state or "training_log" not in st.session_state:
        refresh_logs()


init_state()

# --- SIDEBAR: PERFIL DEL JUGADOR Y ESTADO DE CONEXIÓN ---
with st.sidebar:
    st.header("🏀 Configurá tu sesión")
    player_name = st.text_input("Nombre del jugador/a", placeholder="Ej: Facundo")

    age = st.number_input("Edad (años)", min_value=6, max_value=60, value=14, step=1)
    auto_cat = map_age_to_category(int(age))

    cat_keys = list(CATEGORIES.keys())
    category_label = st.selectbox(
        "Categoría",
        options=cat_keys,
        index=cat_keys.index(auto_cat),
        help="Se selecciona automáticamente según la edad, pero podés ajustarla manualmente.",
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

    st.divider()
    if is_gsheets_configured():
        st.success("🟢 Conectado a Google Sheets")
    else:
        st.warning("🟡 Modo local (CSV) — Configurá Secrets para sincronizar")
    st.markdown(f"[📊 Abrir planilla en Google Sheets]({SPREADSHEET_URL})")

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
st.caption("Diseñá tu rutina personalizada, registrá tu efectividad de tiro y seguí el progreso de cada jugador en Google Sheets.")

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

tab_plan, tab_shooting, tab_coach, tab_library = st.tabs(
    [
        "📋 Mi Entrenamiento",
        "🎯 Mapa de Tiro y Registro Diario",
        "📊 Panel del Entrenador",
        "📚 Biblioteca de Ejercicios",
    ]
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
        col_save_t, col_dl1, col_dl2 = st.columns(3)
        with col_save_t:
            if st.button("💾 Guardar entrenamiento en historial", type="primary", use_container_width=True):
                if not player_name.strip():
                    st.error("Ingresá el nombre del jugador/a en la barra lateral antes de guardar.")
                else:
                    row_train = {
                        "fecha": datetime.date.today().strftime("%Y-%m-%d"),
                        "jugador": player_name.strip(),
                        "edad": int(age),
                        "categoria": cat_meta["code"],
                        "fundamentos": ", ".join(fundamentals) if fundamentals else "Integral",
                        "duracion_min": int(sum(d["assigned_minutes"] for d in plan)),
                        "nivel": level,
                        "modalidad": mode,
                        "ejercicios_completados": completed_count,
                        "total_ejercicios": len(plan),
                        "detalle_ejercicios": " | ".join(d["name"] for d in plan),
                    }
                    ok, msg = append_row_to_sheet_and_csv(
                        "Entrenamientos", row_train, TRAINING_COLUMNS, TRAINING_CSV_PATH
                    )
                    refresh_logs()
                    if ok:
                        st.success(msg)
                    else:
                        st.info(msg)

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
                label="📄 Descargar plan (.txt)",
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

        save_btn = st.button("💾 Guardar registro de tiro", type="primary", use_container_width=True)
        if save_btn:
            if not player_name.strip():
                st.error("Ingresá el nombre del jugador/a en la barra lateral antes de guardar.")
            else:
                new_row = build_daily_record(
                    fecha_str=shoot_date.strftime("%Y-%m-%d"),
                    jugador=player_name.strip(),
                    categoria=cat_meta["code"],
                    rutina=routine_name,
                    spot_stats=spot_stats,
                )
                ok, msg = append_row_to_sheet_and_csv(
                    "Mapa_de_Tiro", new_row, get_log_columns(), SHOOTING_CSV_PATH
                )
                refresh_logs()
                if ok:
                    st.success(
                        f"{msg} ({new_row['total_convertidos']}/{new_row['total_intentos']} - {new_row['efectividad_pct']}%)"
                    )
                else:
                    st.info(
                        f"{msg} ({new_row['total_convertidos']}/{new_row['total_intentos']} - {new_row['efectividad_pct']}%)"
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
            df_filtered_map = df_hist
            if player_name.strip() and "jugador" in df_hist.columns:
                df_p = df_hist[df_hist["jugador"].astype(str).str.lower() == player_name.strip().lower()]
                if not df_p.empty:
                    df_filtered_map = df_p
            for s in SHOOTING_SPOTS:
                sid = s["id"]
                c_col, i_col = f"p{sid}_conv", f"p{sid}_int"
                if c_col in df_filtered_map.columns and i_col in df_filtered_map.columns:
                    hist_stats[sid] = (
                        int(pd.to_numeric(df_filtered_map[c_col], errors="coerce").fillna(0).sum()),
                        int(pd.to_numeric(df_filtered_map[i_col], errors="coerce").fillna(0).sum()),
                    )
            fig_map = draw_shooting_map(
                spot_stats=hist_stats,
                active_ids=None,
                title="Mapa de Calor Histórico",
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

# ==============================================================================
# TAB 3: PANEL DEL ENTRENADOR (QUÉ HACE CADA JUGADOR)
# ==============================================================================
with tab_coach:
    col_t1, col_t2 = st.columns([3, 1])
    with col_t1:
        st.subheader("📊 Panel del Entrenador — Seguimiento por Jugador")
    with col_t2:
        if st.button("🔄 Actualizar datos", use_container_width=True):
            refresh_logs()
            st.rerun()

    df_train = st.session_state.training_log
    df_shoot = st.session_state.shooting_log

    players_set: set[str] = set()
    for df_tmp in (df_train, df_shoot):
        if not df_tmp.empty and "jugador" in df_tmp.columns:
            players_set.update(df_tmp["jugador"].dropna().astype(str).str.strip().tolist())
    players_list = sorted([p for p in players_set if p])

    selected_player = st.selectbox("Filtrar por jugador", options=["Todos"] + players_list)

    df_train_view = df_train.copy()
    df_shoot_view = df_shoot.copy()
    if selected_player != "Todos":
        if not df_train_view.empty:
            df_train_view = df_train_view[df_train_view["jugador"].astype(str).str.strip() == selected_player]
        if not df_shoot_view.empty:
            df_shoot_view = df_shoot_view[df_shoot_view["jugador"].astype(str).str.strip() == selected_player]

    # Métricas globales del jugador seleccionado (o plantel completo)
    tot_sessions = len(df_train_view)
    tot_minutes = (
        int(pd.to_numeric(df_train_view["duracion_min"], errors="coerce").fillna(0).sum())
        if not df_train_view.empty
        else 0
    )
    tot_made = (
        int(pd.to_numeric(df_shoot_view["total_convertidos"], errors="coerce").fillna(0).sum())
        if not df_shoot_view.empty
        else 0
    )
    tot_att = (
        int(pd.to_numeric(df_shoot_view["total_intentos"], errors="coerce").fillna(0).sum())
        if not df_shoot_view.empty
        else 0
    )
    global_pct = (tot_made / tot_att * 100.0) if tot_att > 0 else 0.0

    cm1, cm2, cm3, cm4 = st.columns(4)
    cm1.metric("Sesiones de entrenamiento", tot_sessions)
    cm2.metric("Minutos entrenados", f"{tot_minutes} min")
    cm3.metric("Tiros convertidos / int.", f"{tot_made} / {tot_att}")
    cm4.metric("Efectividad acumulada", f"{global_pct:.1f}%")

    st.markdown("#### 🏋️ Historial de Entrenamientos Realizados")
    if df_train_view.empty:
        st.info("Todavía no hay sesiones de entrenamiento registradas.")
    else:
        st.dataframe(df_train_view.sort_values("fecha", ascending=False), use_container_width=True, hide_index=True)

    st.markdown("#### 🎯 Historial Diario de Lanzamientos por Posición")
    if df_shoot_view.empty:
        st.info("Todavía no hay registros de tiro guardados.")
    else:
        display_df = df_shoot_view.copy()
        for s in SHOOTING_SPOTS:
            sid = s["id"]
            c_col, i_col = f"p{sid}_conv", f"p{sid}_int"
            if c_col in display_df.columns and i_col in display_df.columns:
                c_val = pd.to_numeric(display_df[c_col], errors="coerce").fillna(0).astype(int).astype(str)
                i_val = pd.to_numeric(display_df[i_col], errors="coerce").fillna(0).astype(int).astype(str)
                display_df[f"P{sid}"] = c_val + "/" + i_val

        summary_cols = [
            "fecha",
            "jugador",
            "categoria",
            "rutina",
            "total_convertidos",
            "total_intentos",
            "efectividad_pct",
        ] + [f"P{s['id']}" for s in SHOOTING_SPOTS]
        existing_cols = [c for c in summary_cols if c in display_df.columns]
        st.dataframe(display_df[existing_cols].sort_values("fecha", ascending=False), use_container_width=True, hide_index=True)

        if "fecha" in df_shoot_view.columns and "efectividad_pct" in df_shoot_view.columns:
            st.markdown("##### Evolución de efectividad (%)")
            df_chart = df_shoot_view.copy()
            df_chart["efectividad_pct"] = pd.to_numeric(df_chart["efectividad_pct"], errors="coerce")
            chart_df = df_chart.groupby("fecha", as_index=False)["efectividad_pct"].mean().sort_values("fecha")
            st.line_chart(chart_df.set_index("fecha")["efectividad_pct"], height=220)

# ==============================================================================
# TAB 4: BIBLIOTECA DE EJERCICIOS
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
