
## Gmail MCP SERVER

from dotenv import load_dotenv

# Importa las funciones para crear el servidor y manejar las credenciales de Gmail
from server import create_server, init_gmail_credentials

load_dotenv()

def main():

    init_gmail_credentials()
    server = create_server()

    print("[INFO] Starting Gmail MCP server...")
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
