"""BasketLab — Archivo único todo-en-uno para GitHub + Streamlit Cloud."""

from __future__ import annotations

import datetime
import os
import random
from typing import Any

import gspread
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

# ==============================================================================
# SINCRONIZACIÓN CON GOOGLE SHEETS
# ==============================================================================
DEFAULT_SPREADSHEET_ID = "1MxcSDku_04zL-RqbqJW_K1FvOYiialZFwKndy9bD1vk"
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

TRAINING_COLUMNS = [
    "fecha",
    "jugador",
    "edad",
    "categoria",
    "fundamentos",
    "duracion_min",
    "nivel",
    "modalidad",
    "ejercicios_completados",
    "total_ejercicios",
    "detalle_ejercicios",
]


def is_gsheets_configured() -> bool:
    """Verifica si existen credenciales de Service Account en st.secrets."""
    try:
        return "gcp_service_account" in st.secrets
    except Exception:
        return False


def _get_spreadsheet() -> tuple[gspread.Spreadsheet | None, str]:
    """Abre la planilla de Google Sheets usando st.secrets y devuelve (planilla, error)."""
    if not is_gsheets_configured():
        return None, "Falta la sección [gcp_service_account] en Secrets."
    try:
        creds_dict = dict(st.secrets["gcp_service_account"])
        if "private_key" in creds_dict and isinstance(creds_dict["private_key"], str):
            creds_dict["private_key"] = creds_dict["private_key"].replace(chr(92) + "n", chr(10))
        creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
        client = gspread.authorize(creds)
        sheet_id = DEFAULT_SPREADSHEET_ID
        if "gsheets" in st.secrets and "spreadsheet_id" in st.secrets["gsheets"]:
            sheet_id = st.secrets["gsheets"]["spreadsheet_id"]
        return client.open_by_key(sheet_id), ""
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


def load_worksheet_df(tab_name: str, fallback_csv: str, default_columns: list[str]) -> pd.DataFrame:
    """Lee una pestaña de Google Sheets o cae al CSV local si no hay conexión."""
    sh, _ = _get_spreadsheet()
    if sh is not None:
        try:
            ws = sh.worksheet(tab_name)
            records = ws.get_all_records()
            if records:
                return pd.DataFrame(records)
            return pd.DataFrame(columns=default_columns)
        except Exception:
            pass

    if os.path.exists(fallback_csv):
        try:
            df = pd.read_csv(fallback_csv)
            if not df.empty or len(df.columns) > 0:
                return df
        except Exception:
            pass
    return pd.DataFrame(columns=default_columns)


def append_row_to_sheet_and_csv(
    tab_name: str,
    row_dict: dict[str, Any],
    ordered_columns: list[str],
    fallback_csv: str,
) -> tuple[bool, str]:
    """Guarda una fila en Google Sheets (si está configurado) y también en CSV local."""
    os.makedirs(os.path.dirname(fallback_csv), exist_ok=True)
    if os.path.exists(fallback_csv):
        try:
            df_local = pd.read_csv(fallback_csv)
        except Exception:
            df_local = pd.DataFrame(columns=ordered_columns)
    else:
        df_local = pd.DataFrame(columns=ordered_columns)

    df_local = pd.concat([df_local, pd.DataFrame([row_dict])], ignore_index=True)
    df_local.to_csv(fallback_csv, index=False)

    sh, err = _get_spreadsheet()
    if sh is None:
        return False, f"Guardado local. Error al conectar con Google Sheets: {err}"

    try:
        ws = sh.worksheet(tab_name)
        values = [row_dict.get(col, "") for col in ordered_columns]
        ws.append_row(values, value_input_option="USER_ENTERED")
        return True, "Sincronizado con Google Sheets correctamente."
    except Exception as exc:
        return False, f"Guardado local, pero falló al escribir en la hoja '{tab_name}': {type(exc).__name__}: {exc}"

# ==============================================================================
# BASE DE DATOS DE EJERCICIOS (ENEBA/CAB + BIBLIOTECA DEL CLUB)
# ==============================================================================
CATEGORIES: dict[str, dict[str, Any]] = {
    "Pre-Mini / U11 (6-11 años)": {
        "code": "U11",
        "min_age": 6,
        "max_age": 11,
        "focus": "Juego lúdico, coordinación motriz, postura de carga lista, control del balón y toma de decisiones simple.",
        "tips": "Mantené series cortas, divertidas y sin filas largas. Priorizá la postura atlética y mirar hacia adelante.",
    },
    "U13 (12-13 años)": {
        "code": "U13",
        "min_age": 12,
        "max_age": 13,
        "focus": "Fundamentos en velocidad, paradas en 1T y 2T, mecánica limpia de tiro y pase, lectura básica 1v1.",
        "tips": "Ejecutá los fundamentos en movimiento real de juego, usando ambas manos por igual.",
    },
    "U15 (14-15 años)": {
        "code": "U15",
        "min_age": 14,
        "max_age": 15,
        "focus": "Cambios de ritmo, desequilibrio (hesitation/in&out), finalizaciones variadas y tiro tras salida o recepción.",
        "tips": "Exigí intensidad de partido en cada repetición y lectura rápida del defensor.",
    },
    "U17 (16-17 años)": {
        "code": "U17",
        "min_age": 16,
        "max_age": 17,
        "focus": "Detalles técnicos avanzados, lectura de cortinas, ventaja en 1v1, tiro bajo fatiga y finalizaciones con contacto.",
        "tips": "Trabajá al 100% de velocidad de juego, cuidando los ángulos de ataque y el balance corporal.",
    },
    "Mayores (18+ años)": {
        "code": "Mayores",
        "min_age": 18,
        "max_age": 99,
        "focus": "Eficiencia táctica individual, lectura de ayudas, recursos de élite, potencia física y consistencia.",
        "tips": "Simulá situaciones reales de partido (reloj, fatiga, marcadores) para transferir directo al 5v5.",
    },
}

FUNDAMENTALS: list[str] = [
    "Bote y Manejo de Balón",
    "Tiro y Mecánica",
    "Finalizaciones y Bandejas",
    "Pase y Recepción",
    "Defensa y Desplazamientos",
    "1v1 y Toma de Decisiones",
]

BLOCKS_ORDER: list[tuple[str, float, str]] = [
    ("Entrada en Calor", 0.18, "Activación neuromuscular, movilidad y dominio inicial."),
    ("Técnica Base", 0.30, "Construcción mecánica y control del fundamento."),
    ("Transferencia y Velocidad", 0.32, "Aplicación en movimiento real y cambios de ritmo."),
    ("Desafío / Juego Aplicado", 0.20, "Competencia con objetivo medible y vuelta a la calma."),
]

DRILLS: list[dict[str, Any]] = [
    # --- ENTRADA EN CALOR ---
    {
        "id": "warm_01",
        "name": "Despertar con balón (Slaps, vueltas y figuras en 8)",
        "block": "Entrada en Calor",
        "fundamentals": ["Bote y Manejo de Balón", "Pase y Recepción", "Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "30 seg por ejercicio x 2 rondas",
        "description": "Golpes suaves al balón con yemas, círculos alrededor de cabeza, cintura y piernas, y ochos entre las piernas sin mirar el balón.",
        "coaching_points": "Espalda recta, vista al frente y yemas activas (no palmas). Aumentar velocidad progresivamente.",
        "progression": "Realizarlo con ojos cerrados o haciendo tapping con los pies al mismo tiempo.",
    },
    {
        "id": "warm_02",
        "name": "Bote estacionario progresivo (Alto, medio y bajo)",
        "block": "Entrada en Calor",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 niveles de 2 min (mano hábil y no hábil)",
        "description": "En postura atlética, progresar de bote alto (cintura) a medio y bajo (debajo de rodilla) alternando mano dominante y no dominante sin mirar el balón.",
        "coaching_points": "La pelota no se mira, se siente. Cadera baja y mano libre protegiendo.",
        "progression": "Sumar cambios bajos en V por delante cada 5 botes.",
    },
    {
        "id": "warm_03",
        "name": "Mano en C y Form Shooting cercano (Backspin)",
        "block": "Entrada en Calor",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "30 conversiones limpias (10 frente, 10 der, 10 izq)",
        "description": "A 1 metro del aro, apoyar el balón en los dedos (mano en C, espacio entre palma y balón) y lanzar a un brazo buscando rotación hacia atrás (backspin) y parábola alta.",
        "coaching_points": "Codo alineado al aro, salto vertical sin irse hacia adelante y muñeca relajada al finalizar.",
        "progression": "Retroceder un paso cada 3 conversiones seguidas limpias (sin tocar el aro).",
    },
    {
        "id": "warm_04",
        "name": "Movilidad articular dinámica + Lunges con rotación",
        "block": "Entrada en Calor",
        "fundamentals": ["Defensa y Desplazamientos", "Finalizaciones y Bandejas", "Tiro y Mecánica"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "2 pasadas de media cancha por movimiento",
        "description": "Zancadas profundas caminando con rotación de torso hacia la pierna adelantada, movilidad de tobillos y caderas, y desplazamientos laterales suaves en zigzag.",
        "coaching_points": "Cero rebotes bruscos, respiración nasal profunda y control postural en cada apoyo.",
        "progression": "Sumar pases suaves de pecho en parejas durante el último tramo.",
    },
    {
        "id": "warm_05",
        "name": "Mikan Drill clásico y reverso",
        "block": "Entrada en Calor",
        "fundamentals": ["Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "3 series de 45 seg continuos",
        "description": "Debajo del aro, definir alternando mano derecha e izquierda usando el tablero, manteniendo el balón arriba sin bajarlo de los hombros.",
        "coaching_points": "Saltar con el pie contrario a la mano que lanza, vista fija en el cuadrado del tablero.",
        "progression": "Mikan inverso (de espaldas al aro) o con toque rápido sin que el balón toque el suelo.",
    },
    {
        "id": "warm_06",
        "name": "Postura de Carga Lista + Juego del Semáforo",
        "block": "Entrada en Calor",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial", "Intermedio"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 bloques de 1 minuto",
        "description": "Desplazarse botando; a la señal: Verde = sprint, Amarillo = drible de protección girando 90°, Rojo = parada atlética en 1 tiempo en postura de carga lista.",
        "coaching_points": "Mirada siempre arriba, rodillas flexionadas sin endurecerse hacia adentro.",
        "progression": "Realizar parada en 2 tiempos (interno-externo) y pivote frontal al escuchar Rojo.",
    },
    {
        "id": "warm_07",
        "name": "Circuito de agilidad T-Drill y Shuttle Run",
        "block": "Entrada en Calor",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 pasadas completas (30 seg pausa)",
        "description": "Armar una T con 4 conos: sprint frontal al cono central, deslizamiento defensivo lateral a izquierda y derecha sin cruzar pies, y retroceso rápido al inicio.",
        "coaching_points": "Centro de gravedad bajo en los deslizamientos laterales y frenos equilibrados en cada cono.",
        "progression": "Ejecutarlo botando un balón con la mano externa al desplazamiento.",
    },

    # --- TÉCNICA BASE: BOTE Y MANEJO ---
    {
        "id": "drib_01",
        "name": "Cambios de dirección (Cross, Entre Piernas, Faja y Giro)",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "4 series de 12 repeticiones por lado",
        "description": "Encadenar cambio frontal, entre piernas, faja por detrás de la espalda y giro (spin move) con bote de ataque firme.",
        "coaching_points": "Mover los pies junto con el balón (split step), bajar la cadera en cada cambio.",
        "progression": "Combinar dos cambios seguidos (entre piernas + espalda) sin bote intermedio.",
    },
    {
        "id": "drib_02",
        "name": "Manejo con Dos Balones (Simultáneo, alternado y cruzado)",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 14,
        "reps": "4 series de 40 seg por variante",
        "description": "Botar dos balones de básquet a la vez: simultáneo fuerte, alternado rápido, alturas distintas (uno alto y uno bajo) y cruzado en movimiento.",
        "coaching_points": "Vista al frente, muñecas activas y mismo ritmo en ambas manos para fortalecer la mano inhábil.",
        "progression": "Avanzar de línea a línea haciendo cambios de ritmo con los dos balones.",
    },
    {
        "id": "drib_03",
        "name": "Hesitation, In & Out y Látigo ante cono",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón", "Conos"],
        "mode": ["Solo"],
        "base_minutes": 14,
        "reps": "3 series de 10 ataques por perfil",
        "description": "Atacar el cono alternando finta de detención (hesitation), amague In & Out (hombro y cadera) y cambio látigo para superar al defensor.",
        "coaching_points": "Vender la finta con la mirada y el tronco; la mano siempre por encima/costado del balón.",
        "progression": "Encadenar In & Out + Crossover explosivo al otro perfil.",
    },
    {
        "id": "drib_04",
        "name": "Drible de protección y giro de 90°",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial", "Intermedio"],
        "equipment": ["Solo balón", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "4 series de 8 avances con giro",
        "description": "Avanzar botando y ante el cono o presión del compañero girar 90° interponiendo el torso y el brazo libre para proteger el balón.",
        "coaching_points": "Tapar el balón con el cuerpo, bote bajo a la altura de la rodilla atrasada.",
        "progression": "Salir del giro con cambio de ritmo explosivo hacia el espacio libre.",
    },

    # --- TÉCNICA BASE: TIRO Y MECÁNICA ---
    {
        "id": "shoot_01",
        "name": "Tiro progresivo (1m, 2m, 3m) + Catch & Shoot",
        "block": "Técnica Base",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "Avanzar solo al encestar 3 de 5 por distancia",
        "description": "La distancia es un premio: empezar cerca del aro con autopase o pase, recepción en flexión (pies preparados) y avanzar solo tras lograr 3/5 limpios.",
        "coaching_points": "Atraparla con cadera baja, mano de apoyo solo sostiene (no empuja) y seguimiento completo.",
        "progression": "Alternar parada en 1 tiempo y parada en 2 tiempos (pie interior-externo).",
    },
    {
        "id": "shoot_02",
        "name": "Freno y tiro tras 1 bote (Pull-up y Step-back)",
        "block": "Técnica Base",
        "fundamentals": ["Tiro y Mecánica", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "4 series de 8 tiros por perfil (derecha e izquierda)",
        "description": "Desde 3 puntos, salida abierta o cruzada, 1 bote largo y frenado seco en equilibrio vertical para lanzar de media distancia.",
        "coaching_points": "Frenar fuerte con el pie de ataque y subir recto sin irse hacia adelante.",
        "progression": "Sumar Step-back (paso atrás) en U15+ para generar separación.",
    },
    {
        "id": "shoot_03",
        "name": "Tiros libres con rutina fija y pulsaciones altas",
        "block": "Técnica Base",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 tandas de 5 tiros libres (20 total)",
        "description": "Definir una rutina previa exacta (aliento, botes, agarre y mirada al aro) y repetirla idéntica en cada lanzamiento.",
        "coaching_points": "Ritmo constante, flexión de rodillas y arco pronunciado.",
        "progression": "Realizar 2 sprints de media cancha antes de cada tanda.",
    },

    # --- TÉCNICA BASE: FINALIZACIONES ---
    {
        "id": "fin_01",
        "name": "Bandejas: Ritmo 1-2, Pie Cambiado (Wrong-Foot) y Pasada",
        "block": "Técnica Base",
        "fundamentals": ["Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "3 series de 8 bandejas por lado y variante",
        "description": "En U11/Inicial fijar ritmo 1-2 antes del balón; en U13+ alternar bandeja tradicional, bajo mano, a pie cambiado (1 paso) y pasada (reverse) por detrás del aro.",
        "coaching_points": "Apoyo firme antes de elevar el balón; proteger la pelota arriba y soltar suave al tablero.",
        "progression": "Definir con mano externa o desde recepción en carrera.",
    },
    {
        "id": "fin_02",
        "name": "Eurostep y Floater (Bomba) frente a ayuda",
        "block": "Técnica Base",
        "fundamentals": ["Finalizaciones y Bandejas", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 16,
        "reps": "4 series de 6 repeticiones por perfil",
        "description": "Colocar un cono en la línea de carga. Atacar en velocidad y resolver con Eurostep (paso lateral amplio) o Floater a 1 paso antes de llegar al cono.",
        "coaching_points": "En Eurostep, recoger firme con dos manos y cambiar de carril. En floater, saltar hacia arriba con toque suave.",
        "progression": "Un compañero muestra una señal al último segundo (mano arriba = floater, quieto = Eurostep).",
    },
    {
        "id": "fin_03",
        "name": "Parada en 2 tiempos, finta y Power Layup con contacto",
        "block": "Técnica Base",
        "fundamentals": ["Finalizaciones y Bandejas"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 14,
        "reps": "3 series de 10 finalizaciones",
        "description": "Penetrar a la pintura, caer firme en dos pies (jump stop), finta de tiro (up-and-under) y definir arriba con fuerza.",
        "coaching_points": "Caer equilibrado y ancho para absorber contacto; no apurar la definición tras la finta.",
        "progression": "Agregar contacto controlado con compañero o salida con medio gancho.",
    },

    # --- TÉCNICA BASE: PASE Y RECEPCIÓN ---
    {
        "id": "pass_01",
        "name": "Pases contra pared: Pecho, Pique (2/3) y Push Pass",
        "block": "Técnica Base",
        "fundamentals": ["Pase y Recepción"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo"],
        "base_minutes": 14,
        "reps": "4 series de 20 pases por tipo",
        "description": "A 3 metros de una pared: pase de pecho recto (pulgares abajo), pase de pique picando a 2/3 de distancia y pase a 1 mano (push pass) directo desde el bote.",
        "coaching_points": "El pase de pecho va en línea recta, no en arco. Recibir absorbiendo en W con dos manos.",
        "progression": "En U15+, sumar pase de bolsillo (pocket pass) y de faja tras bote.",
    },
    {
        "id": "pass_02",
        "name": "¿Pecho o Pique? Lectura de cono / defensor (Con compañero)",
        "block": "Técnica Base",
        "fundamentals": ["Pase y Recepción", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón", "Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 15,
        "reps": "4 bloques de 2 minutos",
        "description": "El compañero (o un cono móvil) cierra o abre la línea de pase. Si hay obstáculo = pase de pique o bowling; si está libre = pecho directo. El receptor corta hacia el balón.",
        "coaching_points": "El receptor no persigue la pelota: corta hacia la trayectoria mostrando blanco en W.",
        "progression": "Hacerlo en carrera a todo el campo (largo: béisbol / sobre hombro).",
    },

    # --- TÉCNICA BASE: DEFENSA ---
    {
        "id": "def_01",
        "name": "Close-out 2/3 - 1/3 y contención lateral",
        "block": "Técnica Base",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "4 series de 6 repeticiones por lado",
        "description": "Salir de pintura en sprint los primeros 2/3 del recorrido, frenar con pasos cortos (1/3 final) con mano arriba contestando el tiro y deslizar lateralmente.",
        "coaching_points": "Llegar primero con el cuerpo, no con los brazos. No cruzar los pies ni dejarse superar por el centro.",
        "progression": "Un compañero en el perímetro decide al instante si tira o penetra para obligar a reaccionar.",
    },
    {
        "id": "def_02",
        "name": "Shell Drill posicional y defensa 3 momentos",
        "block": "Técnica Base",
        "fundamentals": ["Defensa y Desplazamientos", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón", "Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 14,
        "reps": "6 duelos de 20 segundos (30 seg pausa)",
        "description": "Defender los 3 momentos del jugador con balón (cuando recibe, cuando bota y cuando cesa el bote) más finta de ayuda (stunt & recover) y box out tras tiro.",
        "coaching_points": "Mirar la cadera del atacante, manos activas en línea de pase y comunicación en voz alta.",
        "progression": "Agregar corte puerta atrás para entrenar salto al balón y recuperación.",
    },

    # --- TRANSFERENCIA Y VELOCIDAD ---
    {
        "id": "trans_01",
        "name": "Slalom explosivo entre conos + Finalización",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Bote y Manejo de Balón", "Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 16,
        "reps": "4 series de 6 pasadas completas",
        "description": "Superar 3 conos en zigzag cambiando de mano en cada cono (frontal, entre piernas o espalda) y atacar el aro con bandeja o parada y tiro.",
        "coaching_points": "Alternar velocidad lenta en la finta y explosión en el ataque.",
        "progression": "Hacerlo con dos balones hasta el último cono, soltar uno y definir.",
    },
    {
        "id": "trans_02",
        "name": "Salidas de cortina indirecta (Pie interior / exterior) y tiro",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 16,
        "reps": "3 series de 9 tiros (3 por lectura: Curl, Flare, Fade)",
        "description": "Rodear un cono simulando cortina indirecta a velocidad de juego, alinear pies (interior-exterior) y lanzar en Catch & Shoot inmediato.",
        "coaching_points": "Orientar hombros hacia el aro antes de recibir la pelota; no bajar el balón del pecho.",
        "progression": "Agregar finta de tiro + 1 bote lateral antes de lanzar.",
    },
    {
        "id": "trans_03",
        "name": "Triple Amenaza: Finta y Acción (Leer y atacar)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["1v1 y Toma de Decisiones", "Bote y Manejo de Balón", "Tiro y Mecánica"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "4 series de 8 ataques (4 por lado)",
        "description": "Recibir en postura de triple amenaza y leer al defensor/cono: si está lejos = tirar; si salta = salida cruzada o abierta al aro; si se pega = finta y paso.",
        "coaching_points": "Primero leer, después actuar. Primer paso largo superando la cadera del defensor.",
        "progression": "Limitar a máximo 2 botes para resolver.",
    },
    {
        "id": "trans_04",
        "name": "Transición con frenos y descarga al perímetro",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Defensa y Desplazamientos", "Bote y Manejo de Balón", "Tiro y Mecánica"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 15,
        "reps": "6 repeticiones intensas con 40 seg pausa",
        "description": "Correr la calle central al 70-80%, aplicar parada protectora en 2 tiempos al llegar a 3 puntos rival, simular descarga o atacar el espacio y volver en balance defensivo.",
        "coaching_points": "Paradas equilibradas sin deslizar para cuidar rodillas; correr el balance mirando el balón.",
        "progression": "Con compañero: el compañero devuelve pase para Catch & Shoot limpio.",
    },
    {
        "id": "trans_05",
        "name": "Rueda de cortes: Pasar, cortar y reemplazar (Give & Go / Backdoor)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Pase y Recepción", "Finalizaciones y Bandejas", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Con compañero"],
        "base_minutes": 15,
        "reps": "3 series de 10 conversiones",
        "description": "Pasar al compañero en el alero, fintar hacia afuera y cortar explosivo hacia el aro (o puerta atrás si niega) para recibir y definir.",
        "coaching_points": "Cambio de ritmo en el corte y mano objetivo pidiendo el balón lejos del defensor.",
        "progression": "Jugar 2v2 real con regla de máximo 2 botes.",
    },
    {
        "id": "trans_06",
        "name": "Potencia VerticalMax: Saltos reactivos + Definición arriba",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Finalizaciones y Bandejas", "Defensa y Desplazamientos"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 14,
        "reps": "3 series de 6 saltos + 6 definiciones",
        "description": "Combinar 3 sentadillas con salto (aterrizaje suave absorbiendo impacto) o saltos frontales explosivos seguidos inmediatamente de un ataque al aro o rebote alto.",
        "coaching_points": "Aterrizar silencioso en postura atlética (rodillas alineadas, nunca hacia adentro).",
        "progression": "Sumar toque al tablero con ambas manos tras cada salto.",
    },
    {
        "id": "trans_07",
        "name": "Circuito de manejo sin aro (Velocidad, retroceso y frenos)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Bote y Manejo de Balón", "Defensa y Desplazamientos"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón", "Conos"],
        "mode": ["Solo"],
        "base_minutes": 15,
        "reps": "5 pasadas cronometradas (45 seg pausa)",
        "description": "Trazar 4 conos en cuadrado. Sprint con bote al frente, retroceso defensivo con bote de protección, cambio entre piernas y sprint lateral.",
        "coaching_points": "Control total en los cambios de dirección sin perder la altura baja.",
        "progression": "Intentar bajar el tiempo propio en cada pasada sin cometer pérdidas.",
    },

    # --- DESAFÍO / JUEGO APLICADO ---
    {
        "id": "game_01",
        "name": "Reto de los 21 puntos / Racha de tiro",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Tiro y Mecánica", "Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "Hasta llegar a 21 puntos (o máximo 10 min)",
        "description": "Cada conversión limpia vale +2 pts, conversión con aro +1 pt, fallo -1 pt (en U11 no restar puntos). Exige máxima concentración al cierre.",
        "coaching_points": "Respirar antes de lanzar incluso cansado; mantener la mecánica exacta del inicio.",
        "progression": "En U15+, un fallo consecutivo reinicia el puntaje a la mitad.",
    },
    {
        "id": "game_02",
        "name": "1v1 King of the Court (Máximo 2 o 3 botes)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["1v1 y Toma de Decisiones", "Defensa y Desplazamientos", "Finalizaciones y Bandejas"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "Al mejor de 7 puntos (gana por 2)",
        "description": "Partido 1v1 con límite estricto de 3 botes por posesión (2 botes en U15+). Premia la lectura rápida de ventajas y la defensa sin faltas.",
        "coaching_points": "Atacar espacios abiertos de inmediato; en defensa, obligar a tirar punteado.",
        "progression": "Iniciar de espaldas al aro o tras un close-out real.",
    },
    {
        "id": "game_03",
        "name": "Desafío de 60 segundos: Cambios y control",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Bote y Manejo de Balón", "Pase y Recepción", "Defensa y Desplazamientos"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 intentos de 60 seg (superar récord personal)",
        "description": "Contar cuántos cambios limpios (crossover, entre piernas o pases contra pared) se logran en 60 segundos sin perder el control del balón.",
        "coaching_points": "Mantener postura baja y ritmo constante; si se escapa, recuperar rápido y seguir.",
        "progression": "Alternar mano izquierda/derecha cada 10 repeticiones o sumar desplazamiento lateral.",
    },
    {
        "id": "game_04",
        "name": "Vuelta a la calma: Tiros libres suaves + Elongación guiada",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Bote y Manejo de Balón", "Tiro y Mecánica", "Finalizaciones y Bandejas", "Pase y Recepción", "Defensa y Desplazamientos", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial", "Intermedio", "Avanzado"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 6,
        "reps": "5 minutos de estiramiento estático",
        "description": "Caminar suave bajando pulsaciones y estirar gemelos, cuádriceps, isquiotibiales, cadera, hombros y antebrazos (20-30 seg por grupo).",
        "coaching_points": "Respiración nasal profunda, sin rebotes en los estiramientos.",
        "progression": "Guardar la sesión en el historial para seguir tu evolución.",
    },
    # --- NUEVOS DRILLS POR TÉCNICA Y NIVEL (18 EJERCICIOS: 3 POR FUNDAMENTO) ---
    # Bote y Manejo de Balón
    {
        "id": "drib_ini_05",
        "name": "Bote en cuadrado con cambio frontal (Vista al frente)",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 vueltas por sentido (6 en total)",
        "description": "Armar un cuadrado de 4 conos (4x4 m). En cada esquina frenar en postura baja, ejecutar un cambio por delante y continuar con la otra mano sin mirar la pelota.",
        "coaching_points": "Espalda recta, cadera baja en cada giro y yemas firmes empujando el balón.",
        "progression": "Sumar una finta de mirada hacia el lado contrario antes del cambio.",
    },
    {
        "id": "drib_int_06",
        "name": "Combo de cambios: Entre piernas + Espalda en ritmo",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "4 pasadas de cancha completa (2 con cada mano inicial)",
        "description": "En línea recta con conos cada 3 metros, encadenar un cambio entre piernas seguido inmediatamente de un cambio por detrás de la espalda, acelerando 2 pasos tras cada combo.",
        "coaching_points": "Cambiar realmente la velocidad (lento antes del combo, explosivo después).",
        "progression": "Terminar cada pasada con detención en 1T y tiro o bandeja.",
    },
    {
        "id": "drib_ava_07",
        "name": "Bote reactivo con pelota de tenis y cambios explosivos",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Pelota de tenis", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "5 series de 40 seg con 20 seg pausa",
        "description": "Botar fuerte el balón de básquet mientras se lanza y atrapa la pelota de tenis con la mano libre (o a la orden del compañero), metiendo un cambio de dirección al atraparla.",
        "coaching_points": "Separar ambas manos: bote agresivo y mirada arriba todo el tiempo.",
        "progression": "Cambiar la pelota de tenis de mano entre piernas tras cada atrapada.",
    },
    # Tiro y Mecánica
    {
        "id": "shoot_ini_04",
        "name": "Tiro desde silla y alineación de muñeca (1 mano)",
        "block": "Técnica Base",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 series de 10 tiros cerca del aro",
        "description": "Sentado frente al aro a 1,5 metros, armar el tiro con codo bajo el balón y extender brazo hacia arriba buscando parábola alta y rotación hacia atrás (backspin).",
        "coaching_points": "Congelar la muñeca relajada (mano de cuello de cisne) hasta que el balón toque la red.",
        "progression": "Pasar a pararse y sumar el salto vertical suave manteniendo la misma alineación.",
    },
    {
        "id": "shoot_int_05",
        "name": "Catch & Shoot en 5 ángulos con pies listos",
        "block": "Técnica Base",
        "fundamentals": ["Tiro y Mecánica", "Pase y Recepción"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "5 conversiones por ángulo (esquinas, 45° y frontal)",
        "description": "Recibir el pase (o autopase) en movimiento con rodillas flexionadas y manos listas, apoyar pies en 1-2 o salto simultáneo y lanzar sin bajar la pelota a la cintura.",
        "coaching_points": "Bajar la cadera antes de recibir para salir rápido hacia arriba.",
        "progression": "Anotar 2 tiros seguidos en cada punto para poder rotar al siguiente.",
    },
    {
        "id": "shoot_ava_06",
        "name": "Step-back y Side-step tras 1 bote bajo fatiga",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Tiro y Mecánica", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "4 series de 8 tiros (2 por cada lado y variante)",
        "description": "Atacar con un bote fuerte hacia un cono, frenar explosivo y separar espacio hacia atrás (step-back) o hacia el costado (side-step) para lanzar equilibrado.",
        "coaching_points": "Balance vertical en el aire y no irse hacia atrás con el torso al soltar.",
        "progression": "Cronometrar: meter 6 de 8 antes de descansar 30 segundos.",
    },
    # Finalizaciones y Bandejas
    {
        "id": "fin_ini_04",
        "name": "Mikan Drill clásico (Alternando ambos lados)",
        "block": "Técnica Base",
        "fundamentals": ["Finalizaciones y Bandejas"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "3 series de 10 conversiones (5 der, 5 izq)",
        "description": "Debajo del aro, finalizar con derecha usando el cuadradito del tablero, tomar el rebote antes de que caiga al piso, pivotar y finalizar con izquierda sin picar el balón.",
        "coaching_points": "Mantener el balón siempre alto por encima de la cabeza y buscar el ángulo del tablero.",
        "progression": "Ejecutarlo en 30 segundos buscando el máximo de conversiones seguidas.",
    },
    {
        "id": "fin_int_05",
        "name": "Flotadora / Runner en la pintura (1 y 2 apoyos)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Finalizaciones y Bandejas", "Tiro y Mecánica"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 series de 8 conversiones por lado",
        "description": "Atacar desde 45° o eje central con 1 bote, frenar en la zona de tiro corto antes del defensor interior y soltar una flotadora suave a 1 mano con arco alto.",
        "coaching_points": "Desacelerar el cuerpo en el último paso para no irse de largo bajo el aro.",
        "progression": "Alternar entre salida derecha, izquierda y eje central tras amague.",
    },
    {
        "id": "fin_ava_06",
        "name": "Eurostep, extensión y reverso contra contacto",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Finalizaciones y Bandejas", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "3 rondas de 6 finalizaciones (2 eurostep, 2 extensión, 2 reverso)",
        "description": "Atacar en velocidad el aro resolviendo según la posición imaginaria (o real) del defensor: paso largo lateral (eurostep), brazo extendido lejos o bandeja pasada (reverso).",
        "coaching_points": "Esconder el balón en el primer paso y absorber el contacto con el hombro antes de soltar.",
        "progression": "Con compañero aplicando contacto suave con almohadilla o antebrazo.",
    },
    # Pase y Recepción
    {
        "id": "pass_ini_03",
        "name": "Pase de pecho y picado en parejas (Desplazamiento)",
        "block": "Técnica Base",
        "fundamentals": ["Pase y Recepción"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Solo balón"],
        "mode": ["Con compañero"],
        "base_minutes": 10,
        "reps": "4 idas y vueltas de media cancha",
        "description": "Avanzar lateralmente o en carrera suave a 4 metros de distancia pasándose la pelota a dos manos (pecho a la ida, picado a 2/3 de distancia a la vuelta) con manos como blanco.",
        "coaching_points": "Paso al frente al pasar, pulgares hacia abajo y atacar el balón al recibir.",
        "progression": "Agregar un aplauso o toque al suelo entre pase y recepción.",
    },
    {
        "id": "pass_int_04",
        "name": "Pase sobre cabeza y salida rápida (Outlet) en zigzag",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Pase y Recepción", "Defensa y Desplazamientos"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 series de 10 pases precisos a blanco",
        "description": "Simular rebote defensivo con caída equilibrada, giro de protección hacia el lateral y pase rápido de apertura (outlet) tenso y exacto hacia un blanco o compañero corriendo.",
        "coaching_points": "No bajar el balón al girar y soltar el pase rápido antes de que llegue la presión.",
        "progression": "Realizar el pase contra pared (si entrenás solo) buscando precisión a la altura del pecho.",
    },
    {
        "id": "pass_ava_05",
        "name": "Lectura de pase avanzado: Skip, Pocket y Extra Pass",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Pase y Recepción", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "4 series de 2 min rotando roles",
        "description": "Trabajar tres lecturas clave contra presión: pase largo cruzado al lado opuesto (skip), pase picado entre defensores al pivote (pocket) y pase extra al compañero mejor ubicado.",
        "coaching_points": "Engañar con la mirada (no telegrafiar) y dar el pase con la tensión justa para tirar directo.",
        "progression": "Sumar un defensor activo que cierre líneas de pase para forzar decisión real.",
    },
    # Defensa y Desplazamientos
    {
        "id": "def_ini_03",
        "name": "Espejo lateral en el carril (Sin cruzar pies)",
        "block": "Entrada en Calor",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "4 bloques de 25 seg con 20 seg pausa",
        "description": "Entre dos líneas separadas por 4 metros, desplazarse lateralmente en postura defensiva baja (copiando al compañero o tocando conos) manteniendo pies anchos y brazos activos.",
        "coaching_points": "Cadera abajo, espalda derecha y nunca juntar ni cruzar los pies al moverse.",
        "progression": "Hacerlo sin mirar el piso, respondiendo a señales visuales de mano.",
    },
    {
        "id": "def_int_04",
        "name": "Close-out explosivo + Contención y Box-out",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 series de 6 repeticiones (3 cada ángulo)",
        "description": "Salir desde el centro de la pintura a sprint controlado (2/3 rápido, 1/3 frenando en pasos cortos con mano arriba), contener 2 desplazamientos laterales y cerrar el rebote defensivo (box-out).",
        "coaching_points": "Frenar antes de que el atacante pueda romper con primer paso explosivo.",
        "progression": "Con compañero simulando tiro o salida en 1 bote tras el close-out.",
    },
    {
        "id": "def_ava_05",
        "name": "Defensa de línea de pase + Help & Recover en triángulo",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Defensa y Desplazamientos", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "4 series de 90 seg de intensidad alta",
        "description": "Mantener visión periférica (balón y hombre) en posición de ayuda. Al penetrar el balón saltar a frenar el eje y recuperar rápido al tirador abierto mediante close-out equilibrado.",
        "coaching_points": "Comunicación constante ('¡Mío!', '¡Ayuda!', '¡Llego!') y cadera siempre orientada al balón.",
        "progression": "Conectar directamente con salida de transición defensiva 2v1.",
    },
    # 1v1 y Toma de Decisiones
    {
        "id": "1v1_ini_01",
        "name": "Triple amenaza y lectura básica (Tiro, bote o pase)",
        "block": "Técnica Base",
        "fundamentals": ["1v1 y Toma de Decisiones", "Tiro y Mecánica"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 series de 6 acciones por lado",
        "description": "Recibir el balón en triple amenaza (cadera baja, pelota en cadera lateral) y decidir rápido: si hay espacio tirar, si el defensor cierra picar hacia el lado opuesto o pasar.",
        "coaching_points": "Mirar primero el aro antes de picar la pelota; el bote no se gasta sin objetivo.",
        "progression": "Agregar un compañero que muestre mano alta (penetrar) o mano baja (tirar).",
    },
    {
        "id": "1v1_int_02",
        "name": "Jab step + Salida cruzada o abierta (Máximo 2 botes)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["1v1 y Toma de Decisiones", "Finalizaciones y Bandejas"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "3 rondas de 8 ataques (4 derecha, 4 izquierda)",
        "description": "Desde 45° usar una finta corta de pie (jab step) para mover al defensor. Si retrocede, tirar; si abre la cadera, atacar el pie adelantado en máximo 2 botes hasta finalizar o lanzar.",
        "coaching_points": "El hombro del atacante debe pasar bajo y pegado a la cadera del defensor.",
        "progression": "Jugar 1v1 real con límite estricto de 2 botes y 5 segundos de reloj.",
    },
    {
        "id": "1v1_ava_03",
        "name": "Lectura de Pick & Roll (Reject, Snake y Pull-Up)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["1v1 y Toma de Decisiones", "Tiro y Mecánica", "Bote y Manejo de Balón"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 14,
        "reps": "4 series de 6 repeticiones (2 de cada lectura)",
        "description": "Usar un cono o compañero como cortina central: si pasa por arriba atacar en snake hacia el medio; si anticipa la cortina rechazar (reject) por el lado opuesto; si se hunde lanzar pull-up.",
        "coaching_points": "Hombro con hombro al salir de la cortina y leer al defensor grande antes del segundo bote.",
        "progression": "Definir en ritmo de partido llevando marcador real (gana el primero en llegar a 7 puntos).",
    },
    # --- AMPLIACIÓN A 100 EJERCICIOS POR TÉCNICA Y NIVEL (+50 DRILLS) ---
    {
        "id": "drib_ex_01",
        "name": "Bote sentado (Aislamiento de muñeca y antebrazo)",
        "block": "Entrada en Calor",
        "fundamentals": ["Bote y Manejo de Balón"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 6,
        "reps": "30 seg por mano x 2 rondas",
        "description": "Sentado en el piso o banco, picar el balón al costado del muslo usando únicamente dedos y muñeca, manteniendo el bote bien bajo y rápido.",
        "coaching_points": "Vista al frente, espalda erguida y bote constante sin golpear con la palma.",
        "progression": "Pasar la pelota por debajo de las piernas estiradas sin detener el bote.",
    },
    {
        "id": "drib_ex_02",
        "name": "Limpiaparabrisas lateral (Bote en V con una mano)",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 7,
        "reps": "3 series de 20 repeticiones por mano",
        "description": "Con una sola mano, mover el balón de izquierda a derecha frente al cuerpo dibujando una V bien amplia sin perder altura de cadera.",
        "coaching_points": "Rotar bien el antebrazo para acompañar el balón sin llevarlo (evitar violación de transporte).",
        "progression": "Realizarlo en movimiento avanzando lentamente hasta media cancha.",
    },
    {
        "id": "drib_ex_03",
        "name": "Carrera en zigzag con parada en 2T en cada esquina",
        "block": "Entrada en Calor",
        "fundamentals": ["Bote y Manejo de Balón"],
        "categories": ["U11", "U13", "U15"],
        "levels": ["Inicial"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "4 pasadas completas ida y vuelta",
        "description": "Colocar 5 conos en zigzag. Llegar a cada cono, frenar en dos tiempos protegiendo la pelota con el cuerpo y salir hacia el siguiente con la mano opuesta.",
        "coaching_points": "Frenar equilibrado y cambiar la pelota lejos del cono.",
        "progression": "Sumar una finta de hombro antes de salir hacia el próximo cono.",
    },
    {
        "id": "drib_ex_04",
        "name": "Doble cambio frontal rápido (Double Crossover)",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 9,
        "reps": "4 series de 6 conos",
        "description": "Atacar cada cono y ejecutar dos cambios frontales seguidos bien bajos y veloces para regresar a la mano original y acelerar hacia el costado.",
        "coaching_points": "Mover los pies con el balón (no quedarse clavado) y mantener hombros bajos.",
        "progression": "Terminar cada pasada atacando el aro en 1 bote.",
    },
    {
        "id": "drib_ex_05",
        "name": "Bote de retroceso (Retreat Dribble) y reataque",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 series de 8 repeticiones",
        "description": "Avanzar hacia el cono, dar 2 botes rápidos hacia atrás manteniendo la vista en el frente y volver a atacar por el lado contrario con cambio frontal o entre piernas.",
        "coaching_points": "No dar la espalda al defensor al retroceder y proteger el balón con la mano libre.",
        "progression": "Con compañero presionando en sombra para disparar el retroceso.",
    },
    {
        "id": "drib_ex_06",
        "name": "Dos balones: ritmo disociado (Alto y bajo a la vez)",
        "block": "Técnica Base",
        "fundamentals": ["Bote y Manejo de Balón"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 series de 45 seg alternando manos",
        "description": "Con dos pelotas, mantener una en bote alto a la altura del hombro y la otra en bote rápido por debajo de la rodilla, invirtiendo roles cada 10 segundos.",
        "coaching_points": "No mirar ninguno de los dos balones; sostener la estabilidad del core.",
        "progression": "Caminar hacia adelante y atrás mientras se invierten los ritmos.",
    },
    {
        "id": "drib_ex_07",
        "name": "Shammgod (Amague con mano hábil y recuperación)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 series de 8 repeticiones por lado",
        "description": "Empujar el balón ligeramente al frente con una mano simulando un pase/avance y traerlo de vuelta hacia el otro lado con la mano opuesta en un movimiento explosivo.",
        "coaching_points": "Vender el amague con cabeza y pie adelantado antes de cruzar el balón.",
        "progression": "Conectar directo con flotadora o pull-up desde media distancia.",
    },
    {
        "id": "drib_ex_08",
        "name": "Secuencia Killer (In&Out + Between + Behind en carrera)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Bote y Manejo de Balón", "1v1 y Toma de Decisiones"],
        "categories": ["U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Conos", "Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "5 rondas cronometradas a cancha completa",
        "description": "Encadenar amague hacia afuera/adentro, cambio entre piernas y cambio por detrás de la espalda a ritmo de juego sin repetir dos veces la misma secuencia en el aro.",
        "coaching_points": "Mantener balance y golpear fuerte el balón contra el suelo para ganar velocidad.",
        "progression": "Finalizar cada corrida con bandeja o tiro de media distancia en menos de 9 segundos.",
    },
    {
        "id": "shoot_ex_01",
        "name": "Tiro con mano guía pasiva (Mano fantasma)",
        "block": "Técnica Base",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "3 series de 10 conversiones cerca del aro",
        "description": "Colocar la mano débil cerca del balón pero sin tocarlo (a 2 cm) mientras la mano hábil ejecuta el tiro buscando máxima limpieza y alineación.",
        "coaching_points": "Evitar que el pulgar de la mano guía empuje o desvíe el balón.",
        "progression": "Apoyar levemente la mano guía y soltarla justo antes de la extensión.",
    },
    {
        "id": "shoot_ex_02",
        "name": "Tiro libre con rutina mental y respiración",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U11", "U13", "U15", "U17", "Mayores"],
        "levels": ["Inicial"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "5 tandas de 4 libres (20 en total)",
        "description": "Definir una rutina fija (ejemplo: 2 botes, respiración profunda, pausa y tiro) y repetirla exactamente igual en cada lanzamiento libre.",
        "coaching_points": "Consistencia total en el ritmo y vista clavada en la parte trasera del aro.",
        "progression": "Sumar una corrida corta de ida y vuelta antes de tirar para simular cansancio.",
    },
    {
        "id": "shoot_ex_03",
        "name": "Pull-up de media distancia tras 1 bote (Derecha e Izquierda)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Tiro y Mecánica", "Bote y Manejo de Balón"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "6 conversiones por lado en 3 ángulos",
        "description": "Recibir en la línea de 3 puntos, atacar con un bote largo y fuerte hacia adentro, frenar equilibrado en 1 o 2 tiempos y elevarse vertical para lanzar.",
        "coaching_points": "El freno debe convertir velocidad horizontal en salto vertical, no hacia adelante.",
        "progression": "Alternar salir directo o con finta de tiro antes del bote.",
    },
    {
        "id": "shoot_ex_04",
        "name": "Tiro tras corte en rizo (Curl) saliendo de cortina",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Tiro y Mecánica", "Pase y Recepción"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 series de 8 tiros (4 cada lado)",
        "description": "Simular una cortina indirecta con un cono en el codo de la pintura, girar pegado al cono recibiendo con pie interior y elevarse con balance al aro.",
        "coaching_points": "Llegar con las manos en blanco y los hombros alineados al aro antes de soltar.",
        "progression": "Variar entre curl hacia la pintura y flare (apertura) hacia la línea de tres.",
    },
    {
        "id": "shoot_ex_05",
        "name": "Juego de 21 (Escalera de media distancia y triples)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "Objetivo: llegar a 21 puntos",
        "description": "Tirar desde 5 ángulos: tiro libre vale 1, media distancia vale 2, triple vale 3. Si fallás un tiro seguís sumando -1; si embocás pasás al siguiente punto.",
        "coaching_points": "Presión psicológica real: concentrarse en la mecánica cuando falta poco para ganar.",
        "progression": "Exigir terminar siempre con un triple limpio (sin tocar aro).",
    },
    {
        "id": "shoot_ex_06",
        "name": "Relocalización (Relocate) en el perímetro tras pase",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Tiro y Mecánica", "Pase y Recepción", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "4 rondas de 6 tiros por esquina y 45°",
        "description": "Dar el pase hacia adentro, desplazarse rápido 2 o 3 metros para abrir nueva línea de tiro (drift o lift), recibir la descarga y tirar sin dudar.",
        "coaching_points": "Pies en movimiento antes de recibir y mecánica compacta y rápida.",
        "progression": "Sumar un defensor que cierre tardío para decidir si tirar o atacar con 1 bote.",
    },
    {
        "id": "shoot_ex_07",
        "name": "Desafío 5 en 3 minutos (Tiros de 3 bajo fatiga)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Tiro y Mecánica"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 minutos continuos buscando máximo de aciertos",
        "description": "Correr entre cada ángulo de 3 puntos buscando propio rebote (o con pasador). El objetivo es encestar al menos 5 triples en cada uno de los 5 puntos en 3 minutos.",
        "coaching_points": "Sostener piernas firmes y respiración controlada aunque suban las pulsaciones.",
        "progression": "Subir el estándar a 7 conversiones por punto o usar solo 2 minutos y medio.",
    },
    {
        "id": "shoot_ex_08",
        "name": "Tiro off-dribble en movimiento (Fade y Drift hacia atrás)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Tiro y Mecánica", "1v1 y Toma de Decisiones"],
        "categories": ["U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "3 series de 8 lanzamientos (4 por perfil)",
        "description": "Atacar hacia el poste medio, leer cierre imaginario y lanzar en suspensión controlando la inclinación lateral o hacia atrás con arco pronunciado.",
        "coaching_points": "Mantener la vista clavada en el aro y aterrizar en equilibrio.",
        "progression": "Alternar con giro sobre el hombro (turnaround jumper) desde poste bajo.",
    },
    {
        "id": "fin_ex_01",
        "name": "Bandeja desde 1 paso (Sin bote, ritmo de apoyo)",
        "block": "Técnica Base",
        "fundamentals": ["Finalizaciones y Bandejas"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "3 series de 8 por cada lado",
        "description": "Pararse a 1 paso del aro, apoyar firme el pie de impulso (izquierdo por derecha y derecho por izquierda), elevar rodilla opuesta y dejar suavemente el balón en el tablero.",
        "coaching_points": "Impulso vertical hacia el techo y uso limpio de la esquina del cuadrado.",
        "progression": "Pasar a dar 2 pasos completos sosteniendo el balón protegido arriba.",
    },
    {
        "id": "fin_ex_02",
        "name": "Toque al tablero con ambas manos (Rebote y control)",
        "block": "Entrada en Calor",
        "fundamentals": ["Finalizaciones y Bandejas", "Defensa y Desplazamientos"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 7,
        "reps": "3 series de 12 toques alternados",
        "description": "Colgar el balón contra el tablero de un lado y del otro saltando suave con pies paralelos, tomando el balón alto y sin dejarlo bajar al suelo.",
        "coaching_points": "Fuerza en los dedos y caer siempre con ambos pies firmes.",
        "progression": "Cada 4 toques, finalizar con bandeja por el lado contrario.",
    },
    {
        "id": "fin_ex_03",
        "name": "Power Layup (Freno de dos pies y salto explosivo)",
        "block": "Técnica Base",
        "fundamentals": ["Finalizaciones y Bandejas", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 series de 6 conversiones por lado",
        "description": "Atacar la pintura con 1 o 2 botes, caer con fuerza sobre ambos pies a la vez (jump stop) protegiendo el balón en el mentón y subir vertical con potencia.",
        "coaching_points": "Balance total en la caída; permite amagar antes de definir.",
        "progression": "Sumar una finta de tiro (pump fake) para hacer saltar al defensor antes de subir.",
    },
    {
        "id": "fin_ex_04",
        "name": "Bandeja de mano débil en velocidad desde media cancha",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Finalizaciones y Bandejas", "Bote y Manejo de Balón"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "10 conversiones limpias sin errar seguidas",
        "description": "Salir en carrera a velocidad real por el lado izquierdo (o mano no dominante), controlar el último bote largo y definir suave con tablero.",
        "coaching_points": "No cambiar a mano fuerte al llegar al aro; confiar en la mecánica.",
        "progression": "Alternar entre entrada recta y entrada pasada (por debajo del aro).",
    },
    {
        "id": "fin_ex_05",
        "name": "Rondó de acabados (Recta, gancho, tablero alto y pasada)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Finalizaciones y Bandejas"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "2 rondas completas por perfil",
        "description": "Desde la pintura completar 4 definiciones seguidas con cada mano: bandeja clásica, medio gancho, tiro contra parte alta del tablero y bandeja pasada.",
        "coaching_points": "Ajustar la fuerza de la muñeca al ángulo y velocidad de llegada.",
        "progression": "Intentar meter las 4 seguidas por lado; si se falla una se reinicia el lado.",
    },
    {
        "id": "fin_ex_06",
        "name": "Definición con pie equivocado (Wrong-foot Finish)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Finalizaciones y Bandejas", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 series de 8 conversiones (4 cada lado)",
        "description": "Saltar desde el mismo pie que la mano que lanza (ejemplo: pie derecho y mano derecha) para sorprender el timing de bloqueo del defensor interior.",
        "coaching_points": "Suelta rápida y protegida antes de que el protector del aro pueda saltar.",
        "progression": "Combinar con un ligero giro o escudo corporal ante contacto.",
    },
    {
        "id": "fin_ex_07",
        "name": "Pro-Hop (Salto lateral largo en pintura) + Acabado",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Finalizaciones y Bandejas", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 12,
        "reps": "3 series de 6 conversiones por perfil",
        "description": "Atacar hacia el lado de un cono, ejecutar un salto lateral explosivo cayendo en dos pies en el carril opuesto y finalizar rápido o con amague.",
        "coaching_points": "Sostener el balón bien pegado al cuerpo durante todo el salto lateral.",
        "progression": "Con defensor activo que obliga a elegir entre definir o descargar al tirador.",
    },
    {
        "id": "fin_ex_08",
        "name": "Reverse Jelly / Acabado con efecto bajo presión",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Finalizaciones y Bandejas"],
        "categories": ["U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 series de 5 aciertos por cada lado",
        "description": "Entrar por línea de fondo, pasar por debajo del aro usando el mismo como escudo y darle efecto hacia el tablero con giro de muñeca para encestar.",
        "coaching_points": "Mantener la mirada en el cuadrado del tablero durante toda la fase aérea.",
        "progression": "Alternar entre efecto hacia adentro (reverse) y extensión lejos (scoop).",
    },
    {
        "id": "pass_ex_01",
        "name": "Pase contra pared (Precisión a un blanco fijo)",
        "block": "Entrada en Calor",
        "fundamentals": ["Pase y Recepción"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Solo balón"],
        "mode": ["Solo"],
        "base_minutes": 7,
        "reps": "3 series de 20 pases (pecho y picado)",
        "description": "A 3 metros de una pared, marcar un punto imaginario a la altura del pecho y dar pases rápidos y firmes atrapando siempre con ambas manos en V.",
        "coaching_points": "Paso al frente con el pie dominante y extensión completa de codos.",
        "progression": "Alternar 5 pases con derecha y 5 con izquierda a una mano.",
    },
    {
        "id": "pass_ex_02",
        "name": "Recepción en 2T girando a triple amenaza",
        "block": "Técnica Base",
        "fundamentals": ["Pase y Recepción", "1v1 y Toma de Decisiones"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "3 series de 10 recepciones por lado",
        "description": "Hacer autopase con giro (o recibir de un compañero) y frenar equilibrado en 2 tiempos pivotando hacia el aro en postura de triple amenaza.",
        "coaching_points": "Atacar siempre el pase para no regalar la línea al defensor.",
        "progression": "Sumar una finta de pase o tiro apenas se aterriza.",
    },
    {
        "id": "pass_ex_03",
        "name": "Pase a dos manos sobre la cabeza en estático",
        "block": "Técnica Base",
        "fundamentals": ["Pase y Recepción"],
        "categories": ["U11", "U13", "U15"],
        "levels": ["Inicial"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "3 series de 15 pases tensos",
        "description": "Tomar el balón firme sobre la frente (nunca detrás de la nuca), dar un paso adelante y soltar el pase hacia el pecho del compañero o blanco en pared.",
        "coaching_points": "No bajar el balón antes de soltarlo para evitar robos.",
        "progression": "Aumentar la distancia a 6 metros buscando trayectoria tensa.",
    },
    {
        "id": "pass_ex_04",
        "name": "Pase tras bote (Live Dribble Push Pass)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Pase y Recepción", "Bote y Manejo de Balón"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 series de 12 pases (6 cada mano)",
        "description": "Venir picando el balón y, sin agarrarlo con ambas manos primero, empujar el pase lateral a una mano directamente desde el bote hacia un blanco o compañero.",
        "coaching_points": "Rapidez de ejecución: ganar medio segundo frente a la ayuda defensiva.",
        "progression": "Alternar entre push pass aéreo y pase picado desde el bote.",
    },
    {
        "id": "pass_ex_05",
        "name": "Trenza de 3 jugadores (Pase y corte por detrás)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Pase y Recepción", "Finalizaciones y Bandejas"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro"],
        "mode": ["Con compañero"],
        "base_minutes": 10,
        "reps": "6 idas y vueltas continuas",
        "description": "Avanzar a cancha completa entre tres jugadores pasando el balón al centro y cortando siempre por detrás del compañero que recibe hasta definir en bandeja.",
        "coaching_points": "Sin botes: pase adelantado al espacio donde corre el receptor.",
        "progression": "Agregar un reloj de 6 segundos para finalizar cada corrida.",
    },
    {
        "id": "pass_ex_06",
        "name": "Pase de entrada al poste bajo (Post Entry)",
        "block": "Técnica Base",
        "fundamentals": ["Pase y Recepción", "1v1 y Toma de Decisiones"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 9,
        "reps": "3 series de 10 pases por ángulo",
        "description": "Fintar pase arriba para mover los brazos del defensor del perímetro y ejecutar un pase picado o lob preciso hacia la mano alejada del pivote.",
        "coaching_points": "Ajustar el ángulo de pase cambiando de posición antes de soltar.",
        "progression": "Conectar con un corte de backdoor o relocalización tras dar el pase.",
    },
    {
        "id": "pass_ex_07",
        "name": "Juego de 5 pases seguidos sin bote",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Pase y Recepción", "Defensa y Desplazamientos"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Solo balón"],
        "mode": ["Con compañero"],
        "base_minutes": 10,
        "reps": "4 bloques de 90 seg",
        "description": "En media cancha, mantener posesión del balón sin picarlo sumando 5 pases limpios consecutivos mientras la defensa intenta interceptar.",
        "coaching_points": "Pedir el balón en espacios libres y pivotar protegiendo en todo momento.",
        "progression": "Reducir el espacio de juego a solo el perímetro.",
    },
    {
        "id": "pass_ex_08",
        "name": "Pase de béisbol a cancha completa (Touchdown Pass)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Pase y Recepción"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Con compañero"],
        "base_minutes": 9,
        "reps": "3 series de 8 pases largos (4 por perfil)",
        "description": "Tras rebote, girar y lanzar un pase largo con una mano adelantando al compañero que corre en contraataque hacia el aro rival.",
        "coaching_points": "Apuntar siempre delante de la carrera del receptor para que no tenga que frenar.",
        "progression": "Terminar la recepción con bandeja en 1 bote máximo.",
    },
    {
        "id": "pass_ex_09",
        "name": "No-look pass y engaño de cadera en tráfico",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Pase y Recepción", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 10,
        "reps": "3 series de 10 ejecuciones por lado",
        "description": "Fijar la mirada en una esquina o en el aro mientras se suelta un pase tenso hacia el compañero que corta por el eje opuesto.",
        "coaching_points": "La precisión es prioridad: primero dominar la visión periférica antes de acelerar.",
        "progression": "Realizarlo saliendo de un amague de bandeja (jump pass controlado).",
    },
    {
        "id": "pass_ex_10",
        "name": "Circuito de 4 lecturas de descarga (Drive & Kick)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Pase y Recepción", "1v1 y Toma de Decisiones", "Tiro y Mecánica"],
        "categories": ["U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "4 rondas de 5 ataques continuos",
        "description": "Atacar hacia el aro y, según una señal del defensor o entrenador, descargar rápido al tirador de esquina, ala opuesta, tráiler o pase interior.",
        "coaching_points": "No saltar en el aire para decidir el pase; leer con los pies en el piso.",
        "progression": "Cada acierto de tiro tras descarga vale doble en la competencia.",
    },
    {
        "id": "def_ex_01",
        "name": "Posición defensiva estática con cambios de mano",
        "block": "Entrada en Calor",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 6,
        "reps": "3 series de 30 seg con 20 seg pausa",
        "description": "Mantener postura baja (rodillas flexionadas, pies más anchos que hombros) moviendo un brazo arriba para contestar tiro y el otro abajo para línea de pase.",
        "coaching_points": "Peso en los metatarsos (punta de pie), nunca sobre talones.",
        "progression": "Responder a palmas o silbato cambiando qué brazo sube.",
    },
    {
        "id": "def_ex_02",
        "name": "Carrera atrás-adelante y toque en pintura",
        "block": "Entrada en Calor",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 7,
        "reps": "4 repeticiones con 30 seg de descanso",
        "description": "Sprint corto hacia la línea de tiro libre, frenar, desplazarse en pasos laterales hasta el costado de la pintura y volver de espalda sin cruzar pies.",
        "coaching_points": "Mantener la cabeza siempre al frente y el tronco firme.",
        "progression": "Cerrar cada repetición con un salto vertical de rebote.",
    },
    {
        "id": "def_ex_03",
        "name": "Deslizamiento lateral en triángulo (3 conos)",
        "block": "Técnica Base",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U11", "U13", "U15"],
        "levels": ["Inicial"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "4 series de 20 seg en cada sentido",
        "description": "Armar un triángulo de conos. Desplazarse lateralmente de un cono a otro tocando cada base con la mano externa sin levantarse de la postura.",
        "coaching_points": "No rebotar hacia arriba al desplazarse; mantener la cadera en la misma línea.",
        "progression": "Aumentar la separación entre conos a 4 metros.",
    },
    {
        "id": "def_ex_04",
        "name": "Defensa en zigzag a cancha completa (Giro de cadera)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 pasadas completas ida y vuelta",
        "description": "Desplazarse lateralmente en diagonal por todo el campo cambiando la orientación de la cadera (drop step) en cada cono o línea lateral.",
        "coaching_points": "Usar el giro de cadera rápido para no perder velocidad ante cambios de dirección.",
        "progression": "Hacerlo marcando a un atacante que avanza con balón al 80%.",
    },
    {
        "id": "def_ex_05",
        "name": "Rebote defensivo: contacto, box-out y caída firme",
        "block": "Técnica Base",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 9,
        "reps": "4 series de 8 rebotes",
        "description": "Ante tiro al aro, girar de frente al atacante imaginario o real, frenar con antebrazo y cadera baja (box-out), ubicar el balón y asegurarlo arriba.",
        "coaching_points": "Primero encontrar al rival, después mirar el balón.",
        "progression": "Conectar cada rebote con un giro lateral y pase rápido de salida.",
    },
    {
        "id": "def_ex_06",
        "name": "Defensa de cortes (Bump the cutter) en el perímetro",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["Defensa y Desplazamientos", "1v1 y Toma de Decisiones"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 10,
        "reps": "4 series de 6 cortes por perfil",
        "description": "Impedir que el atacante corte libre hacia el aro anticipando su trayectoria con paso lateral y antebrazo firme sin agarrar.",
        "coaching_points": "Nunca perder de vista el balón ni quedar dormido de espaldas.",
        "progression": "Cerrar la jugada contestando un pase o tiro exterior tras el corte.",
    },
    {
        "id": "def_ex_07",
        "name": "Close-out + sprint de recuperación al eje (Recover)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Defensa y Desplazamientos"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "4 series de 30 seg máxima intensidad",
        "description": "Salir explosivo al perímetro (close-out), simular que te superan por el lado derecho y sprintar en diagonal para volver a interponerse frente al aro.",
        "coaching_points": "No bajar los brazos al recuperar; cortar el camino más corto al aro.",
        "progression": "Con atacante real intentando llegar a la pintura antes que el defensor.",
    },
    {
        "id": "def_ex_08",
        "name": "Defensa de bloqueos indirectos (Chase / Lock & Trail)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["Defensa y Desplazamientos", "1v1 y Toma de Decisiones"],
        "categories": ["U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "4 rondas de 6 repeticiones por lado",
        "description": "Perseguir pegado al tirador sobre una cortina indirecta (lock & trail) negándole el tiro abierto, listo para frenar en el rizo si corta hacia adentro.",
        "coaching_points": "Hacer el cuerpo lo más fino posible para no chocar la cortina y no regalar el triple.",
        "progression": "Decidir en vivo entre perseguir por arriba o pasar por abajo según el tirador.",
    },
    {
        "id": "1v1_ex_01",
        "name": "Pivote anterior y posterior con protección alta/baja",
        "block": "Técnica Base",
        "fundamentals": ["1v1 y Toma de Decisiones", "Bote y Manejo de Balón"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Solo balón"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "3 series de 10 giros con cada pie pivote",
        "description": "Establecer un pie fijo y girar hacia adelante y hacia atrás barriendo el balón bajo (rodilla) o alto (frente) lejos de la presión imaginaria.",
        "coaching_points": "Mantener rodillas flexionadas para no perder equilibrio ni arrastrar el pie de pivote.",
        "progression": "Sumar un compañero intentando tocar el balón sin cometer falta.",
    },
    {
        "id": "1v1_ex_02",
        "name": "Luz verde / Luz roja (Lectura de velocidad en 1v1)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["1v1 y Toma de Decisiones", "Bote y Manejo de Balón"],
        "categories": ["U11", "U13"],
        "levels": ["Inicial"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 8,
        "reps": "4 carreras desde media cancha",
        "description": "Avanzar botando fuerte; a la orden 'luz roja' frenar al instante en 1T o 2T sin caminar y a 'luz verde' explotar al aro en velocidad.",
        "coaching_points": "Reacción inmediata manteniendo control absoluto del balón y la postura.",
        "progression": "Si la orden es 'azul', cambiar de mano y salir hacia el otro lateral.",
    },
    {
        "id": "1v1_ex_03",
        "name": "Ataque 1v1 desde poste medio (Cara al aro)",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["1v1 y Toma de Decisiones", "Tiro y Mecánica"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 series de 6 ataques por lado",
        "description": "Recibir de espaldas, girar rápido para encarar al aro en triple amenaza y decidir entre tiro de media distancia o salida rápida en 1 bote.",
        "coaching_points": "Leer la distancia del defensor apenas se gira el hombro.",
        "progression": "Limite estricto de 3 segundos para ejecutar el movimiento.",
    },
    {
        "id": "1v1_ex_04",
        "name": "1v1 de desventaja (El atacante empieza con 2 metros atrás)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["1v1 y Toma de Decisiones", "Defensa y Desplazamientos"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "Al mejor de 7 puntos por rotación",
        "description": "El defensor larga con ventaja hacia el aro y el atacante debe usar velocidad, cambios de ritmo o freno seco para ganar la línea y definir.",
        "coaching_points": "Buscar contacto de cadera y no conformarse con tiros forzados.",
        "progression": "Invertir roles: el defensor arranca un paso atrás y debe recuperar (close-out).",
    },
    {
        "id": "1v1_ex_05",
        "name": "Finta de tiro + salida en 1 bote hacia espacio libre",
        "block": "Transferencia y Velocidad",
        "fundamentals": ["1v1 y Toma de Decisiones", "Tiro y Mecánica"],
        "categories": ["U13", "U15", "U17", "Mayores"],
        "levels": ["Intermedio"],
        "equipment": ["Aro", "Conos"],
        "mode": ["Solo", "Con compañero"],
        "base_minutes": 10,
        "reps": "3 series de 8 repeticiones (4 por lado)",
        "description": "Ejecutar una finta de tiro real (ojos al aro, balón arriba) para hacer saltar o levantar al defensor y salir de inmediato en 1 bote hacia el lado débil.",
        "coaching_points": "No exagerar la finta saltando; el primer paso debe ser largo y rasante.",
        "progression": "Definir en bandeja, flotadora o pull-up según la ayuda.",
    },
    {
        "id": "1v1_ex_06",
        "name": "1v1 desde el rincón con máximo 2 botes (Corner Attack)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["1v1 y Toma de Decisiones", "Finalizaciones y Bandejas"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "8 posesiones seguidas por jugador",
        "description": "Recibir en la esquina donde la línea lateral funciona como defensor extra. Leer si se ataca línea de fondo o el eje en máximo 2 botes.",
        "coaching_points": "Cuidar el espacio para no pisar afuera y usar el tablero como aliado.",
        "progression": "Agregar un defensor de ayuda parado en el lado opuesto de la pintura.",
    },
    {
        "id": "1v1_ex_07",
        "name": "Ataque 1v1 con reloj de 4 segundos (Decisión rápida)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["1v1 y Toma de Decisiones", "Tiro y Mecánica"],
        "categories": ["U15", "U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Aro"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "3 tandas de 6 posesiones cada una",
        "description": "Desde el perímetro central, anotar sí o sí antes de que el reloj (o compañero) cuente 4 segundos; prohíbe botar en el lugar sin propósito.",
        "coaching_points": "Cada bote debe acercar al aro o generar separación limpia para lanzar.",
        "progression": "Reducir a 3 segundos y exigir una definición distinta en cada posesión.",
    },
    {
        "id": "1v1_ex_08",
        "name": "Lectura de hostigamiento (Traps / Double Team Escape)",
        "block": "Desafío / Juego Aplicado",
        "fundamentals": ["1v1 y Toma de Decisiones", "Pase y Recepción", "Bote y Manejo de Balón"],
        "categories": ["U17", "Mayores"],
        "levels": ["Avanzado"],
        "equipment": ["Conos"],
        "mode": ["Con compañero"],
        "base_minutes": 12,
        "reps": "4 series de 6 situaciones",
        "description": "Simular un atrapamiento de dos defensores cerca de la esquina o mitad de cancha: usar pivote de protección, bote de retroceso o pase preciso para romper la trampa.",
        "coaching_points": "Calma visual, no meterse en la línea lateral y buscar el centro del campo.",
        "progression": "Premiar con punto extra si la salida termina en canasta rápida en menos de 5 seg.",
    },
]


def map_age_to_category(age: int) -> str:
    """Devuelve la clave de categoría correspondiente a una edad dada."""
    for label, meta in CATEGORIES.items():
        if meta["min_age"] <= age <= meta["max_age"]:
            return label
    return "Mayores (18+ años)"


def filter_drills(
    category_label: str,
    fundamentals: list[str],
    level: str,
    mode: str,
    available_equipment: list[str],
    block: str | None = None,
) -> list[dict[str, Any]]:
    """Filtra ejercicios compatibles con los parámetros del jugador."""
    cat_code = CATEGORIES[category_label]["code"]
    results: list[dict[str, Any]] = []

    for drill in DRILLS:
        if block and drill["block"] != block:
            continue
        if cat_code not in drill["categories"]:
            continue
        if level not in drill["levels"]:
            continue
        if mode not in drill["mode"]:
            continue
        req_eq = drill["equipment"]
        if not any(eq in available_equipment or eq == "Solo balón" for eq in req_eq):
            continue
        if fundamentals and not any(f in drill["fundamentals"] for f in fundamentals):
            continue
        results.append(drill)

    return results


def generate_workout(
    category_label: str,
    fundamentals: list[str],
    total_minutes: int,
    level: str,
    mode: str,
    available_equipment: list[str],
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Arma un entrenamiento completo dividido en 4 bloques proporcionales."""
    rng = random.Random(seed)
    cat_code = CATEGORIES[category_label]["code"]
    plan: list[dict[str, Any]] = []
    used_ids: set[str] = set()

    for block_name, ratio, block_goal in BLOCKS_ORDER:
        target_min = max(5, round(total_minutes * ratio))

        candidates = [
            d
            for d in filter_drills(
                category_label, fundamentals, level, mode, available_equipment, block=block_name
            )
            if d["id"] not in used_ids
        ]

        if not candidates:
            candidates = [
                d
                for d in DRILLS
                if d["block"] == block_name
                and cat_code in d["categories"]
                and mode in d["mode"]
                and any(eq in available_equipment or eq == "Solo balón" for eq in d["equipment"])
                and (not fundamentals or any(f in d["fundamentals"] for f in fundamentals))
                and d["id"] not in used_ids
            ]

        if not candidates:
            candidates = [
                d
                for d in DRILLS
                if d["block"] == block_name
                and cat_code in d["categories"]
                and any(eq in available_equipment or eq == "Solo balón" for eq in d["equipment"])
                and d["id"] not in used_ids
            ]

        if not candidates:
            continue

        chosen = rng.choice(candidates)
        used_ids.add(chosen["id"])

        drill_copy = dict(chosen)
        drill_copy["assigned_minutes"] = target_min
        drill_copy["block_goal"] = block_goal
        plan.append(drill_copy)

    if plan:
        diff = total_minutes - sum(item["assigned_minutes"] for item in plan)
        plan[-1]["assigned_minutes"] = max(4, plan[-1]["assigned_minutes"] + diff)

    return plan

# ==============================================================================
# MAPA DE TIRO DE 13 POSICIONES
# ==============================================================================
SHOOTING_SPOTS: list[dict[str, Any]] = [
    {"id": 1, "name": "Zona corta izquierda", "zone": "Pintura", "x": -2.2, "y": 2.4},
    {"id": 2, "name": "Tiro libre / Centro pintura", "zone": "Pintura", "x": 0.0, "y": 5.2},
    {"id": 3, "name": "Zona corta derecha", "zone": "Pintura", "x": 2.2, "y": 2.4},
    {"id": 4, "name": "Media dist. esquina izq.", "zone": "Media Distancia", "x": -4.6, "y": 2.2},
    {"id": 5, "name": "Media dist. 45° izq.", "zone": "Media Distancia", "x": -3.6, "y": 5.6},
    {"id": 6, "name": "Media dist. frontal", "zone": "Media Distancia", "x": 0.0, "y": 6.8},
    {"id": 7, "name": "Media dist. 45° der.", "zone": "Media Distancia", "x": 3.6, "y": 5.6},
    {"id": 8, "name": "Media dist. esquina der.", "zone": "Media Distancia", "x": 4.6, "y": 2.2},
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


def _spot_color(pct: float | None) -> tuple[str, str, str]:
    """Devuelve (color_centro, color_halo, color_texto) según efectividad."""
    if pct is None:
        return ("#FFFFFF", "#FEF3C7", "#111827")
    if pct >= 70.0:
        return ("#22C55E", "#86EFAC", "#FFFFFF")
    if pct >= 45.0:
        return ("#F59E0B", "#FDE68A", "#111827")
    return ("#EF4444", "#FCA5A5", "#FFFFFF")


def draw_shooting_map(
    spot_stats: dict[int, tuple[int, int]] | None = None,
    active_ids: list[int] | None = None,
    title: str = "Mapa de Tiro (13 Posiciones)",
) -> plt.Figure:
    """Dibuja la media cancha luminosa estilo mobile app con halos de efectividad."""
    fig, ax = plt.subplots(figsize=(6.4, 4.9), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Madera cálida exterior (estilo video)
    court_bg = patches.FancyBboxPatch(
        (-7.5, 0.0), 15.0, 12.0,
        boxstyle="round,pad=0.0,rounding_size=0.45",
        facecolor="#FCD34D", edgecolor="#F59E0B", linewidth=1.8, zorder=1,
    )
    ax.add_patch(court_bg)

    # Interior del arco de 3 puntos (amarillo más suave)
    three_arc_fill = patches.Wedge((0, 1.575), 6.75, 0, 180, facecolor="#FDE68A", edgecolor="none", zorder=2)
    ax.add_patch(three_arc_fill)
    corner_fill = patches.Rectangle((-6.75, 0), 13.5, 1.575, facecolor="#FDE68A", edgecolor="none", zorder=2)
    ax.add_patch(corner_fill)

    # Pintura naranja vibrante
    paint = patches.Rectangle((-2.45, 0), 4.9, 5.8, facecolor="#FB923C", edgecolor="#FFFFFF", linewidth=2.0, zorder=3)
    ax.add_patch(paint)

    # Círculo de tiro libre (líneas blancas limpias)
    ft_top = patches.Arc((0, 5.8), 3.6, 3.6, angle=0, theta1=0, theta2=180, edgecolor="#FFFFFF", linewidth=1.8, zorder=4)
    ft_bot = patches.Arc(
        (0, 5.8), 3.6, 3.6, angle=0, theta1=180, theta2=360, edgecolor="#FFFFFF", linewidth=1.5, linestyle="--", zorder=4
    )
    ax.add_patch(ft_top)
    ax.add_patch(ft_bot)

    # Líneas de triple blancas
    ax.plot([-6.6, -6.6], [0, 2.99], color="#FFFFFF", linewidth=2.2, zorder=4)
    ax.plot([6.6, 6.6], [0, 2.99], color="#FFFFFF", linewidth=2.2, zorder=4)
    three_arc = patches.Arc((0, 1.575), 13.5, 13.5, angle=0, theta1=12, theta2=168, edgecolor="#FFFFFF", linewidth=2.2, zorder=4)
    ax.add_patch(three_arc)

    # Tablero y aro
    ax.plot([-0.9, 0.9], [1.2, 1.2], color="#FFFFFF", linewidth=3.0, zorder=4)
    hoop = patches.Circle((0, 1.575), 0.28, facecolor="#FFFFFF", edgecolor="#EA580C", linewidth=2.4, zorder=4)
    ax.add_patch(hoop)

    # 13 estaciones con halo concéntrico luminoso
    for spot in SHOOTING_SPOTS:
        sid = spot["id"]
        is_active = active_ids is None or sid in active_ids
        made, att = (0, 0)
        if spot_stats and sid in spot_stats:
            made, att = spot_stats[sid]

        pct = (made / att * 100.0) if att > 0 else None
        fill_col, halo_col, txt_col = _spot_color(pct)
        alpha = 1.0 if is_active else 0.32

        # Halo exterior suave
        outer_halo = patches.Circle(
            (spot["x"], spot["y"]), radius=0.92,
            facecolor=halo_col, edgecolor="none",
            alpha=0.45 * alpha if pct is not None else 0.25 * alpha,
            zorder=5,
        )
        ax.add_patch(outer_halo)

        # Anillo intermedio
        mid_ring = patches.Circle(
            (spot["x"], spot["y"]), radius=0.73,
            facecolor="none", edgecolor="#FFFFFF",
            linewidth=2.0, alpha=0.85 * alpha,
            zorder=6,
        )
        ax.add_patch(mid_ring)

        # Círculo principal
        circle = patches.Circle(
            (spot["x"], spot["y"]), radius=0.60,
            facecolor=fill_col, edgecolor="#FFFFFF",
            linewidth=1.8, alpha=alpha,
            zorder=7,
        )
        ax.add_patch(circle)

        # Texto interior: si hay convertidos cargados muestra %, si no el número de posición
        label_txt = f"{pct:.0f}%" if (att > 0 and made > 0) else str(sid)
        font_sz = 8.4 if (att > 0 and made > 0) else 10.5
        ax.text(
            spot["x"], spot["y"], label_txt,
            ha="center", va="center",
            fontsize=font_sz, fontweight="bold",
            color=txt_col, alpha=alpha, zorder=8,
        )

        # Etiqueta compacta abajo solo cuando hay tiros convertidos
        if att > 0 and made > 0:
            ax.text(
                spot["x"], spot["y"] - 0.86,
                f"P{sid} · {made}/{att}",
                ha="center", va="top",
                fontsize=6.8, fontweight="bold",
                color="#111827",
                bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.90),
                zorder=9,
            )

    ax.set_xlim(-7.8, 7.8)
    ax.set_ylim(-0.35, 12.25)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=11.5, fontweight="bold", color="#111827", pad=6)
    fig.tight_layout(pad=0.4)
    return fig


def draw_progress_area_chart(dates: list[str], pcts: list[float]) -> plt.Figure:
    """Dibuja gráfico de área verde esmeralda estilo mobile app (como en el video)."""
    fig, ax = plt.subplots(figsize=(6.4, 2.7), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    xs = list(range(len(dates)))
    ax.fill_between(xs, pcts, 0, color="#10B981", alpha=0.22, zorder=2)
    ax.plot(xs, pcts, color="#10B981", linewidth=2.6, marker="o", markersize=5.5,
            markerfacecolor="#FFFFFF", markeredgecolor="#10B981", markeredgewidth=2.0, zorder=3)

    if len(xs) > 0:
        last_x, last_y = xs[-1], pcts[-1]
        ax.scatter([last_x], [last_y], s=75, color="#111827", zorder=4)
        ax.annotate(
            f"{last_y:.0f}%",
            xy=(last_x, last_y),
            xytext=(0, 10),
            textcoords="offset points",
            ha="center", fontsize=8.5, fontweight="bold", color="#FFFFFF",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#111827", edgecolor="none"),
            zorder=5,
        )

    ax.set_ylim(0, max(100, (max(pcts) + 15) if pcts else 100))
    ax.set_xticks(xs)
    ax.set_xticklabels([d[5:] if len(d) >= 10 else d for d in dates], fontsize=8, color="#64748B")
    ax.tick_params(axis="y", labelsize=8, colors="#64748B", length=0)
    ax.grid(axis="y", linestyle="-", alpha=0.25, color="#CBD5E1", zorder=1)
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#E2E8F0")
    fig.tight_layout(pad=0.6)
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
    """Construye una fila del registro diario con porcentaje compatible con Google Sheets."""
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
        "efectividad_pct": f"{pct:.1f}%",
    }
    for s in SHOOTING_SPOTS:
        sid = s["id"]
        conv, att = spot_stats.get(sid, (0, 0))
        row[f"p{sid}_conv"] = conv
        row[f"p{sid}_int"] = att
    return row

# ==============================================================================
# VIDEOS PÚBLICOS DE TÉCNICA INDIVIDUAL
# ==============================================================================
TECHNIQUE_VIDEOS: list[dict[str, Any]] = [
    # --- BOTE Y MANEJO DE BALÓN ---
    {
        "id": "vid_bote_01",
        "title": "Cómo botar el balón (postura, yemas y bote bajo)",
        "fundamental": "Bote y Manejo de Balón",
        "level": "Inicial",
        "categories": ["U11", "U13"],
        "duration": "2 min",
        "channel": "SIKANA Español",
        "url": "https://www.youtube.com/watch?v=zuU_fw4TdK0",
        "focus": "Posición del cuerpo, control con yemas de los dedos y bote bajo de protección.",
    },
    {
        "id": "vid_bote_02",
        "title": "Mejora el bote en 7 minutos (rutina diaria)",
        "fundamental": "Bote y Manejo de Balón",
        "level": "Inicial",
        "categories": ["U11", "U13", "U15", "U17"],
        "duration": "7 min",
        "channel": "Dario Coach",
        "url": "https://www.youtube.com/watch?v=OOMZnEe8pcs",
        "focus": "Rutina corta para ganar confianza, ritmo y sensibilidad antes de entrenar.",
    },
    {
        "id": "vid_bote_03",
        "title": "Entrena 15 min y lleva tu bote al siguiente nivel",
        "fundamental": "Bote y Manejo de Balón",
        "level": "Intermedio",
        "categories": ["U13", "U15", "U17", "Mayores"],
        "duration": "15 min",
        "channel": "Tony Basketball",
        "url": "https://www.youtube.com/watch?v=8x34Lcpjdn0",
        "focus": "Repeticiones reales con intensidad de partido, ritmo y cambios de mano.",
    },
    {
        "id": "vid_bote_04",
        "title": "10 ejercicios de dominio de balón en movimiento",
        "fundamental": "Bote y Manejo de Balón",
        "level": "Avanzado",
        "categories": ["U15", "U17", "Mayores"],
        "duration": "8 min",
        "channel": "Dario Coach",
        "url": "https://www.youtube.com/watch?v=0cK3X6DM4QQ",
        "focus": "Fuerza en el bote, amplitud en cambios de dirección, equilibrio y footwork.",
    },
    # --- TIRO Y MECÁNICA ---
    {
        "id": "vid_tiro_01",
        "title": "Cómo tirar a canasta (mecánica básica en 3 pasos)",
        "fundamental": "Tiro y Mecánica",
        "level": "Inicial",
        "categories": ["U11", "U13"],
        "duration": "3 min",
        "channel": "SIKANA Español",
        "url": "https://www.youtube.com/watch?v=sZLrrVWbALM",
        "focus": "Posición del cuerpo, preparación del tiro y suelta limpia hacia el aro.",
    },
    {
        "id": "vid_tiro_02",
        "title": "Cómo mejorar el tiro: 5 claves técnicas",
        "fundamental": "Tiro y Mecánica",
        "level": "Intermedio",
        "categories": ["U13", "U15", "U17", "Mayores"],
        "duration": "13 min",
        "channel": "Dario Coach",
        "url": "https://www.youtube.com/watch?v=yKy9cQZ0nxg",
        "focus": "Ojo dominante, mano tiradora, recepción (catch), coordinación y base de equilibrio.",
    },
    {
        "id": "vid_tiro_03",
        "title": "Ejercicios para la mano tiradora y sensibilidad",
        "fundamental": "Tiro y Mecánica",
        "level": "Inicial",
        "categories": ["U11", "U13", "U15", "U17"],
        "duration": "5 min",
        "channel": "Dario Coach",
        "url": "https://www.youtube.com/watch?v=WUTp-hd0lyM",
        "focus": "Cómo guiar el balón con la mano hábil, ganar tacto y mejorar el backspin.",
    },
    # --- FINALIZACIONES Y BANDEJAS ---
    {
        "id": "vid_band_01",
        "title": "Cómo hacer una bandeja (ritmo 1-2 y suelta)",
        "fundamental": "Finalizaciones y Bandejas",
        "level": "Inicial",
        "categories": ["U11", "U13"],
        "duration": "2 min",
        "channel": "SIKANA Español",
        "url": "https://www.youtube.com/watch?v=gZcQNUSYrs8",
        "focus": "Coordinación de pasos 1-2, impulso vertical y apoyo suave al tablero.",
    },
    {
        "id": "vid_band_02",
        "title": "5 claves para finalizar a canasta con consistencia",
        "fundamental": "Finalizaciones y Bandejas",
        "level": "Intermedio",
        "categories": ["U13", "U15", "U17", "Mayores"],
        "duration": "4 min",
        "channel": "Dario Coach",
        "url": "https://www.youtube.com/watch?v=4Xf_Znk4eu4",
        "focus": "Detalles técnicos de protección del balón, ángulos de tablero y equilibrio.",
    },
    {
        "id": "vid_band_03",
        "title": "Técnica y táctica individual de la entrada a canasta",
        "fundamental": "Finalizaciones y Bandejas",
        "level": "Avanzado",
        "categories": ["U15", "U17", "Mayores"],
        "duration": "3 min",
        "channel": "deposoft (Mauricio Ronzoni)",
        "url": "https://www.youtube.com/watch?v=BQ4mt24gsr8",
        "focus": "Múltiples recursos y correcciones al atacar el aro frente a defensores.",
    },
    # --- PASE Y RECEPCIÓN ---
    {
        "id": "vid_pase_01",
        "title": "La recepción de balón (manos, ir al pase y mirar el aro)",
        "fundamental": "Pase y Recepción",
        "level": "Inicial",
        "categories": ["U11", "U13", "U15"],
        "duration": "2 min",
        "channel": "SIKANA Español",
        "url": "https://www.youtube.com/watch?v=WdOeTa_h22c",
        "focus": "Colocar manos como blanco, atacar el pase y quedar en triple amenaza.",
    },
    {
        "id": "vid_pase_02",
        "title": "Cómo dar un pase a dos manos (pecho y picado)",
        "fundamental": "Pase y Recepción",
        "level": "Inicial",
        "categories": ["U11", "U13"],
        "duration": "2 min",
        "channel": "SIKANA Español",
        "url": "https://www.youtube.com/watch?v=TNYVK-s1HR4",
        "focus": "Agarre firme, paso hacia el objetivo y extensión completa de brazos.",
    },
    {
        "id": "vid_pase_03",
        "title": "Cómo hacer un pase lateral con una mano",
        "fundamental": "Pase y Recepción",
        "level": "Intermedio",
        "categories": ["U13", "U15", "U17", "Mayores"],
        "duration": "2 min",
        "channel": "SIKANA Español",
        "url": "https://www.youtube.com/watch?v=AQ3E-cn4m4A",
        "focus": "Superar presión cercana cambiando el pie de apoyo y sacando el brazo lateral.",
    },
    # --- DEFENSA Y DESPLAZAMIENTOS ---
    {
        "id": "vid_def_01",
        "title": "Ejercicios para mejorar tu postura defensiva",
        "fundamental": "Defensa y Desplazamientos",
        "level": "Inicial",
        "categories": ["U11", "U13", "U15"],
        "duration": "3 min",
        "channel": "Baskeball Lyfe by Coach Anthony",
        "url": "https://www.youtube.com/watch?v=lQf-aCvVq40",
        "focus": "Mantener cadera baja, espalda activa y desplazamientos laterales sin cruzar pies.",
    },
    {
        "id": "vid_def_02",
        "title": "Campus Tecnificación CABB: Driles defensivos",
        "fundamental": "Defensa y Desplazamientos",
        "level": "Intermedio",
        "categories": ["U13", "U15", "U17"],
        "duration": "3.5 min",
        "channel": "CABB Formativo",
        "url": "https://www.youtube.com/watch?v=whZACbcjePk",
        "focus": "Driles formativos argentinos de desplazamientos, postura y contención.",
    },
    {
        "id": "vid_def_03",
        "title": "6 recomendaciones para defender el 1vs1 (close-out y cross step)",
        "fundamental": "Defensa y Desplazamientos",
        "level": "Intermedio",
        "categories": ["U13", "U15", "U17", "Mayores"],
        "duration": "1 min",
        "channel": "Coach Nanco",
        "url": "https://www.youtube.com/watch?v=qBIyaC9j__g",
        "focus": "Postura base, manos activas, close-out controlado, contención y recuperación.",
    },
    # --- 1V1 Y TOMA DE DECISIONES ---
    {
        "id": "vid_1v1_01",
        "title": "Fundamentos del pivote y estabilidad",
        "fundamental": "1v1 y Toma de Decisiones",
        "level": "Inicial",
        "categories": ["U11", "U13", "U15", "U17"],
        "duration": "2 min",
        "channel": "Hoops Heaven Basketball",
        "url": "https://www.youtube.com/watch?v=tTSxiTK9zBw",
        "focus": "Pivote anterior y posterior con balance para evitar caminar y proteger el balón.",
    },
    {
        "id": "vid_1v1_02",
        "title": "4 movimientos cuando te presionan agresivamente",
        "fundamental": "1v1 y Toma de Decisiones",
        "level": "Intermedio",
        "categories": ["U13", "U15", "U17", "Mayores"],
        "duration": "4 min",
        "channel": "Dario Coach",
        "url": "https://www.youtube.com/watch?v=G--iVI0OHsE",
        "focus": "Bajar el centro de gravedad y atacar al defensor que presiona encima.",
    },
    {
        "id": "vid_1v1_03",
        "title": "5 consejos prácticos para atacar en 1v1",
        "fundamental": "1v1 y Toma de Decisiones",
        "level": "Avanzado",
        "categories": ["U15", "U17", "Mayores"],
        "duration": "9 min",
        "channel": "Dario Coach",
        "url": "https://www.youtube.com/watch?v=u6cjDoiPubU",
        "focus": "Lectura defensiva, cambios de ritmo y creación de ventajas hacia el aro.",
    },
]

# ==============================================================================
# CARPETA "MOVIMIENTOS" DE GOOGLE DRIVE
# ==============================================================================
MOVIMIENTOS_FOLDER_ID = "1Hjykc41_QUqJe9Eu9T4qj5ax3d25HIUK"
MOVIMIENTOS_FOLDER_URL = f"https://drive.google.com/drive/folders/{MOVIMIENTOS_FOLDER_ID}"

MOVIMIENTOS_DEFAULT_FILES: list[dict[str, str]] = [
    {"num": "1", "title": "1.mp4", "id": "1ukMbTie12OAgV7gXuXC6jBP0kIVcm1HA", "mime": "video/mp4"},
    {"num": "2", "title": "2.mp4", "id": "1r_3_oif7ByIOl8mOauMwaow2-GnyMc-C", "mime": "video/mp4"},
    {"num": "3", "title": "3.mp4", "id": "1YOgyHvFPdOOx3HcdSecZ_jLrda_02hHN", "mime": "video/mp4"},
    {"num": "4", "title": "4.mp4", "id": "1x1MhdtlAnlxG85QbojJbRctTxHjPvNG7", "mime": "video/mp4"},
    {"num": "5", "title": "5.mp4", "id": "1nvtEx7kzKH5-f3JNzc71w9VNVXvtHdlV", "mime": "video/mp4"},
    {"num": "6", "title": "6.mp4", "id": "1hFvJq7K7YD9VXG385gO8PXyOb7qnrcFQ", "mime": "video/mp4"},
    {"num": "7", "title": "7.mp4", "id": "1gai0sg2WgHfrntcpP4WSh8kbXEzWgyC_", "mime": "video/mp4"},
    {"num": "8", "title": "8.mp4", "id": "1jYv-oVJ-nnQYsUThRIuqJ-v485uBVUyT", "mime": "video/mp4"},
    {"num": "9", "title": "9.mp4", "id": "1Ee2bgpykityJrm8SYmD3hyT0QacDJuLw", "mime": "video/mp4"},
    {"num": "10", "title": "10.mp4", "id": "1eDkzeq8e083yWNImB6XMfZja23HrtvzF", "mime": "video/mp4"},
    {"num": "11", "title": "11.mp4", "id": "1X8I6ewuq9f2wFibi7QrCPaScjJ1EDqXU", "mime": "video/mp4"},
    {"num": "12", "title": "12.mp4", "id": "1xJ1fDqXal52uhcOxgoEMeOcJUD3bgre_", "mime": "video/mp4"},
    {"num": "13", "title": "13.mp4", "id": "1-ypj4rl3AxhHkJCB-VuIHKtr3vxvChWA", "mime": "video/mp4"},
    {"num": "14", "title": "14.mp4", "id": "17shLkz8_rykJGspx9uXKmhBCP4T2P9vl", "mime": "video/mp4"},
    {"num": "15", "title": "15.mp4", "id": "1mUPKAXMH3RkcALutIYCc8Ku92wT_aYn9", "mime": "video/mp4"},
    {"num": "16", "title": "16.mp4", "id": "1QqPjZXroGcH1Hi1K_-NXrQkyn18ioMhk", "mime": "video/mp4"},
    {"num": "17", "title": "17.mp4", "id": "1GEp_JlNNpLOAoVOrtZPoM8c-_wvCAmfu", "mime": "video/mp4"},
    {"num": "18", "title": "18.mp4", "id": "1LlrbPoLYUlsUYLGTEz-96pEQ05b1hg1G", "mime": "video/mp4"},
    {"num": "19", "title": "19.mp4", "id": "1rjobtOsiamY7S9LlnPOBLIEnLji1kaET", "mime": "video/mp4"},
    {"num": "20", "title": "20.mp4", "id": "1v5S1zEuh9SwQ3TT_UBSC5ET7BU8bHt3e", "mime": "video/mp4"},
    {"num": "21", "title": "21.mp4", "id": "1G4Erhs74QP9zMqvzQFRN5qzNu6U8EdLk", "mime": "video/mp4"},
    {"num": "22", "title": "22.mp4", "id": "1vX7YY7TOM1kOv30RzG1H_nUB7BjcbBkE", "mime": "video/mp4"},
    {"num": "23", "title": "23.mp4", "id": "18vLWhl7FMMT3gw39pYoPMzA5EXYiTPA_", "mime": "video/mp4"},
    {"num": "24", "title": "24.mp4", "id": "1OLdFs1alzuC1mi8XxUGQlRk3VLqmgIlY", "mime": "video/mp4"},
    {"num": "25", "title": "25.mp4", "id": "16TuVyx5N_zLDptmAIkraDfrQzo66fDPO", "mime": "video/mp4"},
    {"num": "26", "title": "26.mp4", "id": "1Yh6MZha-bL3V1w0l1PnTuoxX5OOLuFtL", "mime": "video/mp4"},
    {"num": "27", "title": "27.mp4", "id": "1CfHpfkbULz3_Tim-y5cihvycVC_Pi1sj", "mime": "video/mp4"},
    {"num": "28", "title": "28.jpeg", "id": "1QJyNakyIZIlnL_C2V6Q4SQmhSmavLVtc", "mime": "image/jpeg"},
]


def _get_drive_session() -> AuthorizedSession | None:
    """Devuelve una sesión autenticada de Drive usando st.secrets si está disponible."""
    if not is_gsheets_configured():
        return None
    try:
        creds_dict = dict(st.secrets["gcp_service_account"])
        if "private_key" in creds_dict and isinstance(creds_dict["private_key"], str):
            creds_dict["private_key"] = creds_dict["private_key"].replace(chr(92) + "n", chr(10))
        creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
        return AuthorizedSession(creds)
    except Exception:
        return None


@st.cache_data(ttl=1800, show_spinner=False)
def list_movimientos_drive() -> list[dict[str, str]]:
    """Lista archivos de la carpeta 'movimientos' en Drive si el bot tiene permiso, o usa la lista base."""
    session = _get_drive_session()
    if session is not None:
        try:
            resp = session.get(
                "https://www.googleapis.com/drive/v3/files",
                params={
                    "q": f"'{MOVIMIENTOS_FOLDER_ID}' in parents and trashed = false",
                    "fields": "files(id,name,mimeType)",
                    "pageSize": 100,
                },
                timeout=10,
            )
            if resp.status_code == 200:
                files = resp.json().get("files", [])
                if files:
                    def _sort_key(item: dict[str, str]) -> tuple[int, str]:
                        stem = os.path.splitext(item["name"])[0]
                        return (0, f"{int(stem):05d}") if stem.isdigit() else (1, item["name"].lower())

                    files_sorted = sorted(files, key=_sort_key)
                    return [
                        {
                            "num": os.path.splitext(f["name"])[0],
                            "title": f["name"],
                            "id": f["id"],
                            "mime": f.get("mimeType", "video/mp4"),
                        }
                        for f in files_sorted
                    ]
        except Exception:
            pass
    return MOVIMIENTOS_DEFAULT_FILES


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_drive_media_bytes(file_id: str) -> bytes | None:
    """Descarga los bytes de un archivo de Drive si el Service Account tiene acceso."""
    session = _get_drive_session()
    if session is None:
        return None
    try:
        resp = session.get(
            f"https://www.googleapis.com/drive/v3/files/{file_id}",
            params={"alt": "media"},
            timeout=20,
        )
        if resp.status_code == 200:
            return resp.content
    except Exception:
        pass
    return None


# ==============================================================================
# INTERFAZ STREAMLIT (MOBILE-FIRST)
# ==============================================================================
SHOOTING_CSV_PATH = os.path.join("data", "shooting_log.csv")
TRAINING_CSV_PATH = os.path.join("data", "training_log.csv")
SPREADSHEET_URL = f"https://docs.google.com/spreadsheets/d/{DEFAULT_SPREADSHEET_ID}/edit"

st.set_page_config(
    page_title="La Escuelita - Verano Activo",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    /* Fondo limpio claro estilo app móvil del video */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background-color: #FAFAFA !important;
        color: #111827 !important;
    }
    header[data-testid="stHeader"] {
        background-color: rgba(250, 250, 250, 0.92) !important;
    }
    .block-container {
        padding-top: 0.75rem;
        padding-bottom: 2.2rem;
        padding-left: 0.9rem;
        padding-right: 0.9rem;
        max-width: 760px;
    }

    /* Botones: estilo negro sólido redondeado para acción principal */
    .stButton > button[kind="primary"],
    .stButton > button[data-testid="baseButton-primary"] {
        background-color: #111827 !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 14px !important;
        min-height: 48px !important;
        font-weight: 700 !important;
        font-size: 0.96rem !important;
        box-shadow: 0 4px 12px rgba(17, 24, 39, 0.16) !important;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #1F2937 !important;
    }
    .stButton > button, .stDownloadButton > button, .stLinkButton > a {
        min-height: 44px;
        font-weight: 600;
        border-radius: 12px !important;
        border: 1px solid #E5E7EB !important;
        background-color: #FFFFFF !important;
        color: #111827 !important;
    }

    /* Inputs limpios redondeados */
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        min-height: 44px;
        border-radius: 12px !important;
        background-color: #FFFFFF !important;
        border-color: #E5E7EB !important;
        color: #111827 !important;
    }

    /* Tarjetas blancas suaves */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1px solid #ECEEF1 !important;
        border-radius: 16px !important;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04) !important;
        padding: 0.25rem 0.45rem !important;
    }

    /* KPI Metrics */
    [data-testid="stMetric"] {
        background-color: #FFFFFF !important;
        border: 1px solid #ECEEF1 !important;
        border-radius: 14px !important;
        padding: 0.7rem 0.85rem !important;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03) !important;
    }
    [data-testid="stMetricLabel"] {
        color: #6B7280 !important;
        font-size: 0.8rem !important;
    }
    [data-testid="stMetricValue"] {
        color: #111827 !important;
        font-weight: 800 !important;
    }

    /* Barra de progreso verde esmeralda */
    [data-testid="stProgress"] > div > div > div > div {
        background-color: #10B981 !important;
    }

    /* Solapas estilo minimalista con subrayado verde esmeralda */
    div[data-baseweb="tab-list"] {
        flex-wrap: wrap !important;
        gap: 0.15rem !important;
        border-bottom: 1.5px solid #E5E7EB !important;
        padding-bottom: 0.15rem !important;
        margin-bottom: 0.65rem !important;
    }
    button[data-baseweb="tab"] {
        padding: 0.42rem 0.62rem !important;
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        color: #6B7280 !important;
        background: transparent !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #059669 !important;
        font-weight: 800 !important;
        border-bottom: 3px solid #10B981 !important;
    }
    div[data-baseweb="tab-highlight"] {
        background-color: #10B981 !important;
        height: 3px !important;
    }

    /* Encabezado móvil */
    .app-topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.35rem 0 0.55rem 0;
    }
    .app-brand {
        display: flex;
        align-items: center;
        gap: 0.65rem;
    }
    .app-avatar {
        width: 42px;
        height: 42px;
        border-radius: 50%;
        background: linear-gradient(135deg, #F97316, #F59E0B);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.3rem;
        box-shadow: 0 3px 8px rgba(249, 115, 22, 0.25);
        flex-shrink: 0;
    }
    .app-title {
        font-size: 1.28rem;
        font-weight: 900;
        color: #111827;
        line-height: 1.1;
        margin: 0;
    }
    .app-subtitle {
        font-size: 0.8rem;
        color: #6B7280;
        margin: 0.1rem 0 0 0;
    }
    .sync-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.28rem 0.68rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 700;
        white-space: nowrap;
    }
    .sync-ok { background: #ECFDF5; color: #059669; border: 1px solid #A7F3D0; }
    .sync-local { background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }

    .block-badge {
        display: inline-block;
        padding: 0.2rem 0.62rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 700;
        background-color: #ECFDF5;
        color: #059669;
        margin-bottom: 0.3rem;
    }
    .cat-box {
        padding: 0.75rem 0.95rem;
        border-radius: 14px;
        background-color: #FFFFFF;
        border: 1px solid #ECEEF1;
        border-left: 4px solid #10B981;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
        margin-bottom: 0.75rem;
        color: #111827;
        font-size: 0.9rem;
    }
    /* Barra de navegación moderna en grilla 3x2 con pestaña activa destacada en verde esmeralda */
    .st-key-quick_nav {
        background: #FFFFFF;
        border: 1px solid #ECEEF1;
        border-radius: 18px;
        padding: 0.45rem 0.45rem 0.35rem 0.45rem;
        box-shadow: 0 3px 14px rgba(15, 23, 42, 0.05);
        margin-bottom: 0.55rem;
    }
    .st-key-quick_nav button {
        border-radius: 12px !important;
        min-height: 44px !important;
        font-size: 0.88rem !important;
        font-weight: 700 !important;
        padding: 0.25rem 0.35rem !important;
        transition: all 0.15s ease !important;
    }
    .st-key-quick_nav button[kind="primary"],
    .st-key-quick_nav button[data-testid="baseButton-primary"] {
        background: linear-gradient(135deg, #10B981, #059669) !important;
        color: #FFFFFF !important;
        border: none !important;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.35) !important;
    }
    .st-key-quick_nav button[kind="secondary"],
    .st-key-quick_nav button[data-testid="baseButton-secondary"] {
        background: #F8FAFC !important;
        color: #334155 !important;
        border: 1px solid #E2E8F0 !important;
    }
    .nav-active-banner {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: #ECFDF5;
        border: 1px solid #A7F3D0;
        border-radius: 12px;
        padding: 0.45rem 0.8rem;
        margin: 0.15rem 0 0.7rem 0;
        font-size: 0.86rem;
        color: #065F46;
    }
    .nav-active-banner strong {
        color: #047857;
    }
    .nav-dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #10B981;
        margin-right: 0.4rem;
    }
    .spot-header {
        font-size: 0.95rem;
        font-weight: 700;
        color: #111827;
        margin-top: 0.35rem;
        margin-bottom: 0.15rem;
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
    return chr(10).join(lines)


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

# --- SIDEBAR LIVIANO ---
with st.sidebar:
    st.header("🏀 La Escuelita")
    if is_gsheets_configured():
        st.success("🟢 Conectado a Google Sheets")
    else:
        st.warning("🟡 Modo local (CSV) — Configurá Secrets para sincronizar")
    st.markdown(f"[📊 Abrir planilla en Google Sheets]({SPREADSHEET_URL})")

# --- ENCABEZADO MÓVIL LIMPIO (ESTILO VIDEO) ---
_sync_html = (
    "<span class='sync-pill sync-ok'>● Sincronizado</span>"
    if is_gsheets_configured()
    else "<span class='sync-pill sync-local'>● Modo local</span>"
)
st.markdown(
    f"""
    <div class="app-topbar">
        <div class="app-brand">
            <div class="app-avatar">🏀</div>
            <div>
                <div class="app-title">La Escuelita - Verano Activo</div>
                <div class="app-subtitle">Entrenamiento, tiro y progreso desde el celu</div>
            </div>
        </div>
        {_sync_html}
    </div>
    """,
    unsafe_allow_html=True,
)

# --- CONFIGURACIÓN RÁPIDA EN PANTALLA PRINCIPAL (IDEAL PARA CELULAR) ---
default_expanded = not bool(st.session_state.get("player_name_input", "").strip())
with st.expander("👤 Jugador y configuración de sesión", expanded=default_expanded):
    c_p1, c_p2 = st.columns([2, 1])
    with c_p1:
        player_name = st.text_input(
            "Nombre del jugador/a",
            placeholder="Ej: Facundo",
            key="player_name_input",
        )
    with c_p2:
        age = st.number_input("Edad", min_value=6, max_value=60, value=14, step=1)

    auto_cat = map_age_to_category(int(age))
    cat_keys = list(CATEGORIES.keys())

    c_p3, c_p4 = st.columns(2)
    with c_p3:
        category_label = st.selectbox(
            "Categoría",
            options=cat_keys,
            index=cat_keys.index(auto_cat),
            help="Se sugiere según la edad, podés ajustarla manualmente.",
        )
    with c_p4:
        level = st.selectbox("Nivel", options=["Inicial", "Intermedio", "Avanzado"], index=1)

    fundamentals = st.multiselect(
        "Fundamento(s) a trabajar",
        options=FUNDAMENTALS,
        default=["Tiro y Mecánica", "Bote y Manejo de Balón"],
    )

    c_p5, c_p6 = st.columns(2)
    with c_p5:
        total_minutes = st.select_slider(
            "Duración (min)", options=[30, 45, 60, 75, 90], value=60
        )
    with c_p6:
        mode = st.radio("Modalidad", options=["Solo", "Con compañero"], horizontal=True)

    equipment = st.multiselect(
        "Materiales disponibles",
        options=["Aro", "Conos", "Pelota de tenis"],
        default=["Aro", "Conos"],
        help="El balón de básquet se asume siempre disponible.",
    )

    generate_clicked = st.button("🚀 Armar nuevo entrenamiento", type="primary", use_container_width=True)

    if is_gsheets_configured():
        st.caption(f"🟢 Sincronización activa · [Abrir Google Sheets]({SPREADSHEET_URL})")
    else:
        st.caption("🟡 Modo local (CSV) · Configurá Secrets para sincronizar con Google Sheets")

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

cat_meta = CATEGORIES[category_label]
st.markdown(
    f"""
    <div class="cat-box">
        <strong>Enfoque {cat_meta['code']}:</strong> {cat_meta['focus']}<br>
        <span style="color:#475569; font-size:0.9rem;">💡 <em>Tip:</em> {cat_meta['tips']}</span>
    </div>
    """,
    unsafe_allow_html=True,
)

NAV_ITEMS = [
    ("rutina", "📋 Rutina", "Tu plan en 4 bloques según tu categoría"),
    ("tiro", "🎯 Tiro", "Cancha en vivo y carga rápida de convertidos"),
    ("drills", "📚 Drills", "100 ejercicios por técnica y nivel"),
    ("videos", "🎥 Videos", "19 ejemplos públicos de técnica"),
    ("movimientos", "🏃 Movimientos", "28 clips e imágenes de tu Drive"),
    ("panel", "📊 Panel", "Progreso, totales y evolución"),
]

if "active_nav" not in st.session_state:
    st.session_state.active_nav = "rutina"

with st.container(key="quick_nav"):
    row1 = st.columns(3)
    for col, (nav_id, nav_label, _) in zip(row1, NAV_ITEMS[:3]):
        is_active = st.session_state.active_nav == nav_id
        if col.button(
            nav_label,
            key=f"nav_btn_{nav_id}",
            type="primary" if is_active else "secondary",
            use_container_width=True,
        ):
            st.session_state.active_nav = nav_id
            st.rerun()

    row2 = st.columns(3)
    for col, (nav_id, nav_label, _) in zip(row2, NAV_ITEMS[3:]):
        is_active = st.session_state.active_nav == nav_id
        if col.button(
            nav_label,
            key=f"nav_btn_{nav_id}",
            type="primary" if is_active else "secondary",
            use_container_width=True,
        ):
            st.session_state.active_nav = nav_id
            st.rerun()

_cur_meta = next((item for item in NAV_ITEMS if item[0] == st.session_state.active_nav), NAV_ITEMS[0])
st.markdown(
    f"<div class='nav-active-banner'><span><span class='nav-dot'></span><strong>{_cur_meta[1]}</strong> · {_cur_meta[2]}</span></div>",
    unsafe_allow_html=True,
)

# ==============================================================================
# TAB 1: PLAN DE ENTRENAMIENTO
# ==============================================================================
if st.session_state.active_nav == "rutina":
    plan = st.session_state.workout_plan
    if not plan:
        st.warning("No se encontraron ejercicios con esa combinación. Probá sumar 'Aro' o cambiar el fundamento.")
    else:
        m1, m2 = st.columns(2)
        m1.metric("Duración total", f"{sum(d['assigned_minutes'] for d in plan)} min")
        m2.metric("Ejercicios", len(plan))
        m3, m4 = st.columns(2)
        m3.metric("Categoría", cat_meta["code"])
        m4.metric("Modalidad", mode)

        completed_count = sum(
            1 for i, drill in enumerate(plan) if st.session_state.get(f"done_{i}_{drill['id']}", False)
        )
        st.progress(
            completed_count / len(plan),
            text=f"Progreso en cancha: {completed_count} de {len(plan)} completados",
        )

        for idx, drill in enumerate(plan):
            with st.container(border=True):
                st.markdown(
                    f"<span class='block-badge'>{drill['block']} · {drill['assigned_minutes']} min</span>",
                    unsafe_allow_html=True,
                )
                st.subheader(f"{idx + 1}. {drill['name']}")

                c_done, c_swap = st.columns(2)
                with c_done:
                    st.checkbox("✅ Hecho", key=f"done_{idx}_{drill['id']}")
                with c_swap:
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
                            st.toast("No hay más ejercicios alternativos en este bloque.")

                st.write(f"**Series / Repeticiones:** {drill['reps']}")
                st.write(drill["description"])

                with st.expander("💡 Puntos clave y progresión"):
                    st.info(f"**Puntos clave:** {drill['coaching_points']}")
                    st.success(f"**Variante / Progresión:** {drill['progression']}")

        st.divider()
        if st.button("💾 Guardar entrenamiento en historial", type="primary", use_container_width=True):
            if not player_name.strip():
                st.error("Ingresá el nombre del jugador/a arriba en 'Jugador y configuración' antes de guardar.")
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
        col_dl1, col_dl2 = st.columns(2)
        with col_dl1:
            st.download_button(
                label="⬇️ Descargar (.md)",
                data=export_md,
                file_name=f"entrenamiento_{cat_meta['code'].lower()}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with col_dl2:
            st.download_button(
                label="📄 Descargar (.txt)",
                data=export_md.replace("# ", "").replace("## ", "").replace("### ", "").replace("**", ""),
                file_name=f"entrenamiento_{cat_meta['code'].lower()}.txt",
                mime="text/plain",
                use_container_width=True,
            )

# ==============================================================================
# TAB 2: MAPA DE TIRO Y REGISTRO DIARIO POR POSICIÓN (MOBILE-FIRST)
# ==============================================================================
if st.session_state.active_nav == "tiro":
    st.subheader("🎯 Carga rápida de tiros (13 Posiciones)")
    routine_name = st.selectbox("Rutina / Rango de tiro", options=list(SHOOTING_ROUTINES.keys()))

    col_r2, col_r3 = st.columns(2)
    with col_r2:
        shoot_date = st.date_input("Fecha", value=datetime.date.today())
    with col_r3:
        default_att = SHOOTING_ROUTINES[routine_name]["default_attempts"]
        attempts_per_spot = st.number_input(
            "Tiros por posición", min_value=1, max_value=100, value=default_att, step=1
        )

    routine_info = SHOOTING_ROUTINES[routine_name]
    active_ids: list[int] = routine_info["spot_ids"]
    st.caption(f"🎯 {routine_info['description']}")

    # Pre-armar estado actual desde session_state para mostrar la cancha ANTES de cargar
    preview_stats: dict[int, tuple[int, int]] = {}
    for s in SHOOTING_SPOTS:
        sid = s["id"]
        if sid in active_ids:
            saved_c = int(st.session_state.get(f"conv_{sid}", 0))
            if saved_c > int(attempts_per_spot):
                saved_c = int(attempts_per_spot)
                st.session_state[f"conv_{sid}"] = saved_c
            preview_stats[sid] = (saved_c, int(attempts_per_spot))
        else:
            preview_stats[sid] = (0, 0)

    map_mode = st.radio(
        "Vista del mapa de calor",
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
            spot_stats=preview_stats,
            active_ids=active_ids,
            title=f"Mapa de Tiro — {shoot_date.strftime('%d/%m/%Y')}",
        )

    st.pyplot(fig_map, use_container_width=True)
    plt.close(fig_map)
    st.caption("Colores: 🟢 ≥ 70% | 🟡 45%–69% | 🔴 < 45% | ⚪ Sin tiros registrados")

    st.divider()
    st.markdown(f"**Cargá solo los convertidos** (sobre **{int(attempts_per_spot)}** intentos por estación):")

    spot_stats: dict[int, tuple[int, int]] = {}
    zone_tabs = st.tabs(["Pintura (1–3)", "Media (4–8)", "Triples (9–13)"])
    zones_order = ["Pintura", "Media Distancia", "Triple"]

    for z_tab, z_name in zip(zone_tabs, zones_order):
        with z_tab:
            z_spots = [s for s in SHOOTING_SPOTS if s["zone"] == z_name]
            for spot in z_spots:
                sid = spot["id"]
                is_active = sid in active_ids
                if is_active:
                    st.markdown(
                        f"<div class='spot-header'>🟢 Posición {sid} — {spot['name']}</div>",
                        unsafe_allow_html=True,
                    )
                    conv = st.number_input(
                        f"Convertidos (de {int(attempts_per_spot)})",
                        min_value=0,
                        max_value=int(attempts_per_spot),
                        value=0,
                        step=1,
                        key=f"conv_{sid}",
                    )
                    spot_stats[sid] = (int(conv), int(attempts_per_spot))
                else:
                    st.caption(f"⚪ Posición {sid} — {spot['name']} (no incluida en esta rutina)")
                    spot_stats[sid] = (0, 0)

    cur_conv = sum(v[0] for v in spot_stats.values())
    cur_int = sum(v[1] for v in spot_stats.values())
    cur_pct = (cur_conv / cur_int * 100.0) if cur_int > 0 else 0.0

    best_spot_txt = "—"
    scored_spots = [(sid, c / a * 100.0) for sid, (c, a) in spot_stats.items() if a > 0]
    if scored_spots:
        best_sid, best_pct = max(scored_spots, key=lambda x: x[1])
        best_spot_txt = f"Pos. {best_sid} ({best_pct:.0f}%)"

    st.divider()
    sm1, sm2 = st.columns(2)
    sm1.metric("Convertidos hoy", cur_conv)
    sm2.metric("Intentos hoy", cur_int)
    sm3, sm4 = st.columns(2)
    sm3.metric("Efectividad hoy", f"{cur_pct:.1f}%")
    sm4.metric("Mejor posición hoy", best_spot_txt)

    if st.button("💾 Guardar registro de tiro", type="primary", use_container_width=True):
        if not player_name.strip():
            st.error("Ingresá el nombre del jugador/a arriba en 'Jugador y configuración' antes de guardar.")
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
            summary_txt = f"{msg} ({new_row['total_convertidos']}/{new_row['total_intentos']} - {new_row['efectividad_pct']})"
            if ok:
                st.success(summary_txt)
            else:
                st.info(summary_txt)

# ==============================================================================
# TAB 3: PANEL DEL ENTRENADOR (QUÉ HACE CADA JUGADOR)
# ==============================================================================
if st.session_state.active_nav == "panel":
    st.subheader("📊 Panel del Entrenador")
    if st.button("🔄 Actualizar datos desde Google Sheets", use_container_width=True):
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

    cm1, cm2 = st.columns(2)
    cm1.metric("Sesiones entrenadas", tot_sessions)
    cm2.metric("Minutos totales", f"{tot_minutes} min")
    cm3, cm4 = st.columns(2)
    cm3.metric("Convertidos / Intentos", f"{tot_made} / {tot_att}")
    cm4.metric("Efectividad acumulada", f"{global_pct:.1f}%")

    st.markdown("#### 🏋️ Historial de Entrenamientos")
    if df_train_view.empty:
        st.info("Todavía no hay sesiones de entrenamiento registradas.")
    else:
        st.dataframe(df_train_view.sort_values("fecha", ascending=False), use_container_width=True, hide_index=True)

    st.markdown("#### 🎯 Historial Diario de Tiros")
    if df_shoot_view.empty:
        st.info("Todavía no hay registros de tiro guardados.")
    else:
        display_df = df_shoot_view.copy()
        if "total_convertidos" in display_df.columns and "total_intentos" in display_df.columns:
            conv_num = pd.to_numeric(display_df["total_convertidos"], errors="coerce").fillna(0)
            att_num = pd.to_numeric(display_df["total_intentos"], errors="coerce").fillna(0)
            pct_calc = (conv_num / att_num.where(att_num > 0, 1) * 100.0).where(att_num > 0, 0.0)
            display_df["efectividad_num"] = pct_calc
            display_df["efectividad_pct"] = pct_calc.map(lambda x: f"{x:.1f}%")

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

        if "fecha" in display_df.columns and "efectividad_num" in display_df.columns:
            st.markdown("##### Evolución de efectividad (%)")
            chart_df = (
                display_df.groupby("fecha", as_index=False)["efectividad_num"]
                .mean()
                .sort_values("fecha")
            )
            fig_prog = draw_progress_area_chart(
                chart_df["fecha"].astype(str).tolist(),
                chart_df["efectividad_num"].astype(float).tolist(),
            )
            st.pyplot(fig_prog, use_container_width=True)
            plt.close(fig_prog)
            st.markdown(
                "<span class='sync-pill sync-ok'>✓ Progreso sincronizado</span>",
                unsafe_allow_html=True,
            )

# ==============================================================================
# TAB 4: BIBLIOTECA DE EJERCICIOS
# ==============================================================================
if st.session_state.active_nav == "drills":
    st.subheader("📚 Biblioteca de Ejercicios")
    search_q = st.text_input("Buscar ejercicio", placeholder="Ej: close-out, bandeja, 2 balones, shell...")
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        lib_fund = st.selectbox("Fundamento", options=["Todos"] + FUNDAMENTALS)
    with col_f2:
        lib_lvl = st.selectbox("Nivel", options=["Todos", "Inicial", "Intermedio", "Avanzado"])
    with col_f3:
        lib_cat = st.selectbox(
            "Categoría", options=["Todas"] + [c["code"] for c in CATEGORIES.values()]
        )

    filtered_lib = DRILLS
    if lib_fund != "Todos":
        filtered_lib = [d for d in filtered_lib if lib_fund in d["fundamentals"]]
    if lib_lvl != "Todos":
        filtered_lib = [d for d in filtered_lib if lib_lvl in d["levels"]]
    if lib_cat != "Todas":
        filtered_lib = [d for d in filtered_lib if lib_cat in d["categories"]]
    if search_q.strip():
        q_low = search_q.strip().lower()
        filtered_lib = [
            d
            for d in filtered_lib
            if q_low in d["name"].lower()
            or q_low in d["description"].lower()
            or q_low in d["coaching_points"].lower()
        ]

    st.write(f"Mostrando **{len(filtered_lib)}** ejercicios:")
    for d in filtered_lib:
        with st.expander(f"[{d['block']}] {d['name']}"):
            st.write(
                f"**Nivel:** {', '.join(d['levels'])} | **Categorías:** {', '.join(d['categories'])} | "
                f"**Modalidad:** {', '.join(d['mode'])} | **Material:** {', '.join(d['equipment'])}"
            )
            st.write(f"**Series:** {d['reps']}")
            st.write(d["description"])
            st.caption(f"Puntos clave: {d['coaching_points']}")
            if st.button("➕ Agregar a mi entrenamiento", key=f"add_lib_{d['id']}", use_container_width=True):
                added = dict(d)
                added["assigned_minutes"] = d["base_minutes"]
                st.session_state.workout_plan.append(added)
                st.toast(f"Se agregó '{d['name']}' a tu entrenamiento.")
# ==============================================================================
# TAB 5: VIDEOS DE TÉCNICA INDIVIDUAL (PÚBLICOS DE EJEMPLO)
# ==============================================================================
if st.session_state.active_nav == "videos":
    st.subheader("🎥 Videos de Técnica Individual")
    st.caption("Ejemplos públicos en YouTube para mirar antes de entrenar o mostrar en cancha.")

    col_v1, col_v2 = st.columns(2)
    with col_v1:
        vid_fund = st.selectbox(
            "Fundamento",
            options=["Todos"] + FUNDAMENTALS,
            key="vid_filter_fund",
        )
    with col_v2:
        vid_level = st.selectbox(
            "Nivel",
            options=["Todos", "Inicial", "Intermedio", "Avanzado"],
            key="vid_filter_level",
        )

    vid_search = st.text_input(
        "Buscar video",
        placeholder="Ej: bandeja, bote, close-out, tiro, pivote...",
        key="vid_search_input",
    )

    filtered_videos = TECHNIQUE_VIDEOS
    if vid_fund != "Todos":
        filtered_videos = [v for v in filtered_videos if v["fundamental"] == vid_fund]
    if vid_level != "Todos":
        filtered_videos = [v for v in filtered_videos if v["level"] == vid_level]
    if vid_search.strip():
        vq = vid_search.strip().lower()
        filtered_videos = [
            v
            for v in filtered_videos
            if vq in v["title"].lower()
            or vq in v["focus"].lower()
            or vq in v["channel"].lower()
        ]

    if not filtered_videos:
        st.info("No hay videos con esa combinación de filtros. Probá elegir 'Todos'.")
    else:
        if "active_video_id" not in st.session_state or not any(
            v["id"] == st.session_state.active_video_id for v in filtered_videos
        ):
            st.session_state.active_video_id = filtered_videos[0]["id"]

        active_video = next(
            (v for v in filtered_videos if v["id"] == st.session_state.active_video_id),
            filtered_videos[0],
        )

        with st.container(border=True):
            st.markdown(
                f"<span class='block-badge'>{active_video['fundamental']} · {active_video['level']} · {active_video['duration']}</span>",
                unsafe_allow_html=True,
            )
            st.markdown(f"**{active_video['title']}**")
            st.video(active_video["url"])
            st.caption(f"🎯 **Qué observar:** {active_video['focus']}")
            st.markdown(f"📺 Canal: **{active_video['channel']}** · [Abrir en YouTube]({active_video['url']})")

        st.write(f"Mostrando **{len(filtered_videos)}** videos disponibles:")
        for v in filtered_videos:
            is_selected = v["id"] == active_video["id"]
            with st.container(border=True):
                st.markdown(
                    f"**{v['title']}**<br>"
                    f"<span style='font-size:0.85rem; color:#475569;'>{v['fundamental']} · {v['level']} · {v['duration']} · {v['channel']}</span>",
                    unsafe_allow_html=True,
                )
                st.caption(v["focus"])
                c_play, c_yt = st.columns(2)
                with c_play:
                    btn_label = "✅ Reproduciendo" if is_selected else "▶️ Ver video"
                    if st.button(
                        btn_label,
                        key=f"play_{v['id']}",
                        use_container_width=True,
                        disabled=is_selected,
                    ):
                        st.session_state.active_video_id = v["id"]
                        st.rerun()
                with c_yt:
                    st.link_button("🔗 YouTube", v["url"], use_container_width=True)
# ==============================================================================
# TAB 6: MOVIMIENTO (CARPETA "MOVIMIENTOS" DE GOOGLE DRIVE)
# ==============================================================================
if st.session_state.active_nav == "movimientos":
    st.subheader("🏃 Movimiento — Biblioteca de tu Drive")
    st.caption("Clips e imágenes de la carpeta **movimientos** de tu Google Drive (del 1 al 28).")

    mov_items = list_movimientos_drive()
    if not mov_items:
        st.info("No se encontraron archivos en la carpeta movimientos.")
    else:
        if "active_mov_id" not in st.session_state or not any(
            m["id"] == st.session_state.active_mov_id for m in mov_items
        ):
            st.session_state.active_mov_id = mov_items[0]["id"]

        active_mov = next(
            (m for m in mov_items if m["id"] == st.session_state.active_mov_id),
            mov_items[0],
        )
        mov_view_url = f"https://drive.google.com/file/d/{active_mov['id']}/view?usp=drivesdk"

        with st.container(border=True):
            st.markdown(
                f"<span class='block-badge'>Movimiento #{active_mov['num']} · {active_mov['title']}</span>",
                unsafe_allow_html=True,
            )
            media_bytes = fetch_drive_media_bytes(active_mov["id"])
            if media_bytes is not None:
                if active_mov["mime"].startswith("image/"):
                    st.image(media_bytes, use_container_width=True)
                else:
                    st.video(media_bytes)
            else:
                components.iframe(
                    f"https://drive.google.com/file/d/{active_mov['id']}/preview",
                    height=380,
                )
                st.caption(
                    "💡 Si no se ve directo en el celular, compartí la carpeta `movimientos` en Drive con el bot "
                    "(`basketlab-bot@sincere-beacon-517619-f3.iam.gserviceaccount.com`) o usá el botón de abajo."
                )
            c_m1, c_m2 = st.columns(2)
            with c_m1:
                st.link_button("🔗 Abrir archivo", mov_view_url, use_container_width=True)
            with c_m2:
                st.link_button("📁 Abrir carpeta Drive", MOVIMIENTOS_FOLDER_URL, use_container_width=True)

        st.write(f"Elegí un movimiento (**{len(mov_items)}** disponibles):")
        cols_per_row = 4
        for row_start in range(0, len(mov_items), cols_per_row):
            row_cols = st.columns(cols_per_row)
            for col, item in zip(row_cols, mov_items[row_start : row_start + cols_per_row]):
                is_cur = item["id"] == active_mov["id"]
                icon = "🖼️" if item["mime"].startswith("image/") else "▶️"
                lbl = f"✅ #{item['num']}" if is_cur else f"{icon} #{item['num']}"
                if col.button(lbl, key=f"mov_btn_{item['id']}", use_container_width=True, disabled=is_cur):
                    st.session_state.active_mov_id = item["id"]
                    st.rerun()