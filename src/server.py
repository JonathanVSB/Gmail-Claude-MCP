

# src/server.py

import os
from pathlib import Path

# Importación centralizada de todas las herramientas desde el agregador tools.py
# Ya no necesitas importar cada función individualmente.
from tools import ALL_TOOLS

# Importaciones de tu framework MCP y utilidades de Gmail
from mcp.server.fastmcp import FastMCP
import utils.gmail_utils as gmail_utils

# --- Configuración (Estas partes deben ser las que ya tienes) ---
BASE_DIR = Path(__file__).resolve().parent.parent
CREDENTIALS_DIR = BASE_DIR / "credentials"
OAUTH_KEYS = os.getenv("GMAIL_OAUTH_PATH", str(CREDENTIALS_DIR / "client_secret_gmail_oauth.json"))
CRED_PATH = os.getenv("GMAIL_CREDENTIALS_PATH", str(CREDENTIALS_DIR / "credentials.json"))
SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


def create_server() -> FastMCP:
    """
    Creación del servidor MCP y registro de herramientas.
    Ahora itera sobre el diccionario ALL_TOOLS para registrar todas las funciones.
    """
    server = FastMCP("gmail", version="1.0.1")

    # Registro de herramientas:
    # Recorremos el diccionario ALL_TOOLS (definido en src/tools.py)
    # y registramos cada función.
    for tool_name, tool_function in ALL_TOOLS.items():
        
        
        # Una comprobación para asegurar que no registras funciones auxiliares
        # (aunque si ALL_TOOLS está bien definido, no debería ser necesario este 'if')
        if tool_name == "_create_mime_message_with_attachments":
             continue # _create_mime_message_with_attachments es una función interna, no una herramienta AI

        server.tool()(tool_function) # Registra la función como una herramienta del servidor

    return server

def init_gmail_credentials():
    """Realiza la autenticación de Gmail utilizando la utilidad."""
    gmail_utils.load_credentials(
        config_path=BASE_DIR,
        cred_path=CRED_PATH,
        oauth_path=OAUTH_KEYS,

    )
