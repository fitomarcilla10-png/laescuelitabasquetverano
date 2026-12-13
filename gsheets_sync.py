"""Módulo de sincronización entre BasketLab (Streamlit) y Google Sheets."""

from __future__ import annotations

import os
from typing import Any

import gspread
import pandas as pd
import streamlit as st
from google.oauth2.service_account import Credentials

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
            creds_dict["private_key"] = creds_dict["private_key"].replace("\\n", "\n")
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
