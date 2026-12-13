# 🏀 BasketLab — Armador de Entrenamientos y Mapa de Tiro (con Google Sheets)

Aplicación web en **Python + Streamlit** para que jugadores de todas las edades armen su sesión de entrenamiento, registren sus lanzamientos por posición en el mapa de cancha y sincronicen todo automáticamente con **Google Sheets**.

## ✨ Funcionalidades
- **Armador de entrenamientos:** Según edad (U11 a Mayores), fundamento, duración, nivel y materiales. Permite guardar cada sesión realizada en Google Sheets.
- **Mapa de Tiro (13 posiciones) y Registro Diario:** Carga de convertidos/intentos por espacio, mapa de calor diario e histórico acumulado.
- **Panel del Entrenador:** Vista filtrable por jugador para controlar sesiones completadas, minutos entrenados y evolución de tiro.

## 🔗 Conexión con Google Sheets (en Streamlit Cloud)

1. Creá una **Cuenta de Servicio (Service Account)** en [Google Cloud Console](https://console.cloud.google.com/) con las APIs **Google Sheets API** y **Google Drive API** habilitadas, y descargá su clave en formato **JSON**.
2. Abrí tu planilla **BasketLab - Historial de Entrenamientos y Tiro** en Google Sheets, tocá **Compartir** y agregá el correo `client_email` de la cuenta de servicio como **Editor**.
3. En **Streamlit Community Cloud** → **App Settings** → **Secrets**, pegá las credenciales con este formato:

```toml
[gsheets]
spreadsheet_id = "1MxcSDku_04zL-RqbqJW_K1FvOYiialZFwKndy9bD1vk"

[gcp_service_account]
type = "service_account"
project_id = "tu-project-id"
private_key_id = "tu-private-key-id"
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "tu-service-account@tu-project-id.iam.gserviceaccount.com"
client_id = "123456789"
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.google.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "https://www.googleapis.com/robot/v1/metadata/x509/..."
```

> Si todavía no configuraste `Secrets`, la app funciona igual en **modo local (CSV)** sin dar errores.
