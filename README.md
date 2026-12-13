# 🏀 BasketLab — Armador de Entrenamientos y Mapa de Tiro

Aplicación web en **Python + Streamlit** para que jugadores de todas las edades armen su sesión de entrenamiento personalizada y lleven un **registro diario de lanzamientos por posición** en un mapa de cancha de 13 espacios.

## ✨ Funcionalidades
- **Armador de entrenamientos por edad y fundamento:** Detección automática de categoría (U11, U13, U15, U17 y Mayores), 4 bloques progresivos, checklist en cancha, cambio de ejercicios y descarga en `.md` / `.txt`.
- **Rutina de lanzamiento con Mapa de Cancha (13 posiciones):**
  - Pintura (1–3), Media Distancia (4–8) y Triples (9–13).
  - Mapa de calor dinámico por efectividad (`🟢 ≥ 70%`, `🟡 45–69%`, `🔴 < 45%`).
  - **Registro diario por posición:** Guardado de convertidos/intentos por cada espacio, vista del promedio histórico acumulado, gráfico de evolución diaria y exportación/importación en `.csv`.
- **Biblioteca de ejercicios:** Explorador filtrable por categoría y fundamento.

## 🚀 Cómo probarla localmente

```bash
pip install -r requirements.txt
streamlit run app.py
```

## ☁️ Cómo subirla a GitHub y publicarla en Streamlit Cloud

1. Creá un repositorio nuevo en **GitHub** (por ejemplo, `basketlab-entrenador`).
2. Subí todos los archivos de esta carpeta al repositorio (incluyendo `.streamlit/config.toml`):
   - `app.py`
   - `drills_db.py`
   - `shooting_map.py`
   - `requirements.txt`
   - `README.md`
   - `.streamlit/config.toml`
3. Entrá a [share.streamlit.io](https://share.streamlit.io/), iniciá sesión con GitHub y hacé clic en **New app**.
4. Seleccioná tu repositorio, rama `main` y archivo principal `app.py`, y presioná **Deploy!**.

> **Nota sobre persistencia en Streamlit Cloud:** Como el servidor gratuito reinicia archivos temporales cuando la app entra en reposo, usá el botón **Descargar historial completo (.csv)** para resguardar tus registros o importarlos cuando quieras.
