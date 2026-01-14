import re
import os
import base64
from typing import List, Dict, Any, Optional

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build, Resource
from googleapiclient.errors import HttpError


# ========================================================================================
# VARIABLES GLOBALES PARA LOS SERVICIOS DE GOOGLE API
# ========================================================================================
# Ahora tenemos servicios separados para Gmail y Calendar
gmail_service: Optional[Resource] = None # <-- CAMBIO: 'service' ahora es 'gmail_service'
calendar_service: Optional[Resource] = None # <-- ¡NUEVA VARIABLE GLOBAL!
people_service = None


# ========================================================================================
# SCOPES DE AUTENTICACIÓN
# ========================================================================================
# Define los permisos que tu aplicación necesitará.
# Si modificas estos SCOPES, DEBERÁS eliminar el archivo 'token.json'
# y volver a ejecutar tu servidor para que te pida autenticación de nuevo.
SCOPES = [
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/gmail.labels',
    'https://www.googleapis.com/auth/calendar.events', # <-- ¡AÑADIDO: Permiso para Calendar!
    "https://www.googleapis.com/auth/contacts.readonly" # ¡NUEVO!
]



# ========================================================================================
# FUNCIÓN DE CARGA DE CREDENCIALES 
# ========================================================================================
# NOTA: HE ELIMINADO 'scopes: List[str]' DE LOS ARGUMENTOS DE LA FUNCIÓN.
# AHORA USARÁ LA VARIABLE GLOBAL SCOPES QUE ESTÁ DEFINIDA JUSTO ARRIBA.
# src/utils/gmail_utils.py

# ... (tus importaciones y variables globales)

# ========================================================================================
# FUNCIÓN DE CARGA DE CREDENCIALES
# ========================================================================================
def load_credentials(config_path: str, cred_path: str, oauth_path: str) -> None:
    """
    Carga/actualiza las credenciales de OAuth2.0 e inicializa los clientes de las APIs de Gmail, Calendar y People.
    """
    os.makedirs(config_path, exist_ok=True)
    creds = None
    if os.path.exists(cred_path):
        creds = Credentials.from_authorized_user_file(cred_path, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(oauth_path, SCOPES)
            creds = flow.run_local_server(port=9000)
        with open(cred_path, "w") as token:
            token.write(creds.to_json())

    global gmail_service, calendar_service, people_service # ¡Asegúrate de incluir people_service aquí!

    try:
        gmail_service = build("gmail", "v1", credentials=creds)
        print("Servicio de Gmail inicializado exitosamente.")
    except HttpError as error:
        print(f'Ocurrió un error al inicializar el servicio de Gmail: {error}')
        gmail_service = None

    try:
        calendar_service = build("calendar", "v3", credentials=creds)
        print("Servicio de Google Calendar inicializado exitosamente.")
    except HttpError as error:
        print(f'Ocurrió un error al inicializar el servicio de Google Calendar: {error}')
        calendar_service = None

    # --- ¡NUEVA LÍNEA CLAVE PARA INICIALIZAR EL SERVICIO DE PEOPLE API! ---
    try:
        people_service = build("people", "v1", credentials=creds)
        print("Servicio de Google People API inicializado exitosamente.")
    except HttpError as error:
        print(f'Ocurrió un error al inicializar el servicio de Google People API: {error}')
        people_service = None

# ... (el resto de tus funciones)


def encode_email_header(text: str) -> str:
    """
    Codifica un encabezado que contiene caracteres no ASCII en Base64,
    cumpliendo con RFC2047.
    """
    if re.search(r'[^\x00-\x7F]', text):
        encoded = base64.b64encode(text.encode('utf-8')).decode('utf-8')
        return f"=?UTF-8?b?{encoded}?="
    return text


def validate_email(email: str) -> bool:
    """
    Comprueba el formato de una dirección de correo electrónico con una expresión regular simple.
    No es exhaustivo, pero es útil para una validación básica.
    """
    email_regex = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    return bool(email_regex.match(email))


def create_email_message(args: Dict[str, Any]) -> str:
    """
    Construye un mensaje MIME en formato de texto plano que puede ser enviado por SMTP,
    basado en la información de correo electrónico pasada como argumentos.

    Claves de 'args':
        - from: Dirección del remitente (str)
        - to: Lista de destinatarios (List[str])
        - cc: Lista de copia carbón (Optional[List[str]])
        - bcc: Lista de copia carbón oculta (Optional[List[str]])
        - in_reply_to: ID del mensaje (Optional[str])
        - subject: Asunto (str)
        - body: Cuerpo del mensaje (str)

    Returns:
        - Cuerpo del mensaje MIME en formato de texto plano (str)
    """
    subject = encode_email_header(args.get("subject", ""))

    to_list: List[str] = args.get("to", [])
    for addr in to_list:
        if not validate_email(addr):
            raise ValueError(f"Dirección de correo electrónico inválida: {addr}")

    headers: List[str] = []
    headers.append(f"From: {args.get('from', 'me')}")
    headers.append(f"To: {', '.join(to_list)}")
    if args.get("cc"):
        headers.append(f"Cc: {', '.join(args['cc'])}")
    if args.get("bcc"):
        headers.append(f"Bcc: {', '.join(args['bcc'])}")
    headers.append(f"Subject: {subject}")
    if args.get("in_reply_to"):
        headers.append(f"In-Reply-To: {args['in_reply_to']}")
        headers.append(f"References: {args['in_reply_to']}")
    headers.append("MIME-Version: 1.0")
    headers.append("Content-Type: text/plain; charset=UTF-8")
    headers.append("Content-Transfer-Encoding: 7bit")

    message = "\r\n".join(headers) + "\r\n\r\n" + args.get("body", "")
    return message