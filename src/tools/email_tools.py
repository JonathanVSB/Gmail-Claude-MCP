from typing import Dict, Any, List, Optional, Tuple
import utils.gmail_utils as gmail_utils
import base64, mimetypes, os
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email import encoders
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
import json
#from googleapiclient.errors import HttpError

from utils.label_manager import (
    create_label, update_label, delete_label,
    list_labels, find_label_by_name, get_or_create_label
)
import utils.gmail_utils as gmail_utils
from utils.utils import decode_base64url


# --- Herramientas: Operaciones de Correo Electrónico ---
def _create_mime_message_with_attachments(
    to: List[str],
    subject: str,
    body: str,
    cc: Optional[List[str]] = None,
    bcc: Optional[List[str]] = None,
    in_reply_to: Optional[str] = None,
    attachments: Optional[List[str]] = None, # <-- Nuevo parámetro para adjuntos
) -> bytes:
    """
    Crea un mensaje MIME que puede incluir texto y archivos adjuntos.
    Esta función reemplaza la lógica de gmail_utils.create_email_message para adjuntos.
    """
    message = MIMEMultipart("mixed") # 'mixed' es el tipo MIME para mensajes con diferentes tipos de contenido, como texto y adjuntos.
    
    # Encabezados del correo
    message["to"] = ", ".join(to)
    message["subject"] = subject
    if cc:
        message["cc"] = ", ".join(cc)
    if bcc:
        message["bcc"] = ", ".join(bcc)
    if in_reply_to:
        message["In-Reply-To"] = in_reply_to

    # Parte del cuerpo (texto plano)
    # Se usa 'alternative' para poder añadir HTML más tarde si se desea, pero por ahora solo texto.
    msg_alternative = MIMEMultipart('alternative')
    msg_alternative.attach(MIMEText(body, "plain"))
    message.attach(msg_alternative)

    # Añadir adjuntos
    if attachments:
        for file_path in attachments:
            if not os.path.exists(file_path):
                print(f"Advertencia: Archivo adjunto no encontrado, saltando: {file_path}")
                continue # Saltar si el archivo no existe

            content_type, encoding = mimetypes.guess_type(file_path)
            if content_type is None or encoding is not None:
                # Si no se puede adivinar el tipo o está codificado, usar tipo genérico binario
                content_type = 'application/octet-stream'
            
            main_type, sub_type = content_type.split('/', 1)
            
            try:
                with open(file_path, 'rb') as f:
                    part = MIMEBase(main_type, sub_type)
                    part.set_payload(f.read())
                
                encoders.encode_base64(part) # Codificar el contenido del archivo en Base64
                
                filename = os.path.basename(file_path)
                part.add_header('Content-Disposition', 'attachment', filename=filename)
                message.attach(part)
            except Exception as e:
                print(f"Error al adjuntar el archivo {file_path}: {e}")
                continue # Continuar con los demás adjuntos si uno falla

    return message.as_bytes() # Devuelve el mensaje completo como bytes



# --- Función send_email ---
async def send_email(args: Dict[str, Any]) -> str:
    """
    Envía un correo electrónico con los parámetros especificados, incluyendo archivos adjuntos.

    Args:
        args (Dict[str, Any]): Un diccionario con las siguientes claves:
            - to (List[str]): Lista de direcciones de correo electrónico de los destinatarios.
            - subject (str): Asunto del correo electrónico.
            - body (str): Cuerpo del correo electrónico.
            - cc (List[str], opcional): Lista de direcciones de CC.
            - bcc (List[str], opcional): Lista de direcciones de BCC.
            - attachments (List[str], opcional): Lista de rutas de archivos locales a adjuntar.
                                                    Estos archivos deben ser accesibles por el MCP.
            - in_reply_to (str, opcional): ID del mensaje al que se responde.
            - threadid (str, opcional): ID del hilo.

    Returns:
        str: Mensaje del resultado del envío (Ej: "Email sent: ID_DEL_MENSAJE").
    """
    # Usar la nueva función auxiliar para crear el mensaje MIME con adjuntos
    msg_bytes = _create_mime_message_with_attachments(
        to=args["to"],
        subject=args["subject"],
        body=args["body"],
        cc=args.get("cc"),
        bcc=args.get("bcc"),
        in_reply_to=args.get("in_reply_to"),
        attachments=args.get("attachments"), 
    )
    
    # Codifica el mensaje completo en Base64 para la API de Gmail
    raw = base64.urlsafe_b64encode(msg_bytes).decode().rstrip("=")
    
    payload: Dict[str, Any] = {"raw": raw}
    if "threadid" in args:
        payload["threadId"] = args["threadid"]
    
    
    resp = gmail_utils.gmail_service.users().messages().send(userId="me", body=payload).execute()
    return f"Email sent: {resp.get('id')}"


# --- Función create_draft ---
async def create_draft(args: Dict[str, Any]) -> str:
    """
    Crea un borrador de correo electrónico con los parámetros especificados, incluyendo archivos adjuntos.

    Args:
        args (Dict[str, Any]): Un diccionario con las siguientes claves:
            - to (List[str]): Lista de direcciones de destino.
            - subject (str): Asunto.
            - body (str): Cuerpo.
            - cc (List[str], opcional): Destinatarios de CC.
            - bcc (List[str], opcional): Destinatarios de BCC.
            - attachments (List[str], opcional): Lista de rutas de archivos locales a adjuntar.
                                                    Estos archivos deben ser accesibles por el MCP.
            - in_reply_to (str, opcional): ID del mensaje de respuesta.
            - threadid (str, opcional): ID del hilo.

    Returns:
        str: Mensaje del resultado de la creación del borrador (Ej: "Draft created: ID_DEL_BORRADOR").
    """
    # Usar la nueva función auxiliar para crear el mensaje MIME con adjuntos
    msg_bytes = _create_mime_message_with_attachments(
        to=args["to"],
        subject=args["subject"],
        body=args["body"],
        cc=args.get("cc"),
        bcc=args.get("bcc"),
        in_reply_to=args.get("in_reply_to"),
        attachments=args.get("attachments"), # <-- Aquí se pasa el nuevo parámetro
    )
    
    raw = base64.urlsafe_b64encode(msg_bytes).decode().rstrip("=")
    
    # CAMBIO: Usar gmail_utils.gmail_service
    draft = gmail_utils.gmail_service.users().drafts().create(
        userId="me", 
        body={"message": {"raw": raw, "threadId": args.get("threadid")}}
        ).execute()
    return f"Draft created: {draft.get('id')}"


async def read_email(args: Dict[str, Any]) -> str:
    """
    Obtiene el correo electrónico con el ID de mensaje especificado y extrae el cuerpo.

    Args:
        args (Dict[str, Any]): Diccionario que contiene la siguiente clave:
            - messageid (str): ID del mensaje del correo a obtener.
            - htmlLimit (int, opcional): Número máximo de caracteres del cuerpo HTML. Por defecto 10,000.
            - htmlOffset (int, opcional): Posición de inicio de lectura del cuerpo HTML. Por defecto 0.

    Returns:
        str: Cadena en formato JSON que contiene las siguientes claves:
            - text (str): Cuerpo en texto plano.
            - html (str): Parte del cuerpo HTML (dentro del rango especificado).
            - truncated (bool): Indica si el cuerpo HTML fue truncado.
            - nextOffset (int o None): Siguiente posición de inicio de lectura. None si se obtuvo el texto completo.
    """
    # CAMBIO: Usar gmail_utils.gmail_service
    msg = gmail_utils.gmail_service.users().messages().get(userId="me", id=args["messageid"], format="full").execute()

    def extract_email_body(part: Dict[str, Any]) -> Tuple[str, str]:
        """Obtiene el cuerpo del correo electrónico"""
        text, html = "", ""

        if "data" in part.get("body", {}):
            # Convierte el cuerpo del correo de Base64 URL-safe codificado a una cadena UTF-8
            content = decode_base64url(part["body"]["data"])
            if part.get("mimeType") == "text/plain": text = content
            elif part.get("mimeType") == "text/html": 
                # Analiza el HTML y mantiene solo los elementos que parecen ser el cuerpo
                soup = BeautifulSoup(content, "html.parser")
                main_texts = [p.get_text(strip=True) for p in soup.find_all(["p", "div"])]
                html = "\n".join(main_texts)

        for sub in part.get("parts", []):
            # El cuerpo del correo puede estar anidado, por lo que se obtiene recursivamente
            t, h = extract_email_body(sub); text += t; html += h
        return text, html
    
    text, html = extract_email_body(msg["payload"])

    # Opciones que pueden ser especificadas por el cliente
    limit = args.get("htmlLimit", 10_000)   # Caracteres máximos por fragmento
    offset = args.get("htmlOffset", 0)     # Desde qué carácter leer

    # Divide y devuelve la parte HTML
    html_chunks = html[offset: offset + limit] 
    truncated = len(html) > offset + limit

    return json.dumps({
        "text": text,
        "html": html_chunks,
        "truncated": truncated,     # Indica si hay un siguiente fragmento
        "nextOffset": offset + limit if truncated else None
    }, ensure_ascii=False)


async def search_emails(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Busca correos electrónicos con la API de Gmail y devuelve un resumen de ID y encabezados.

    Args:
        args:
            - query (str, opcional): Consulta de búsqueda de Gmail (ej: "is:unread newer_than:1d")
            - maxResults (int, opcional): Número máximo de resultados a obtener (por defecto 10)
            - pageToken (str, opcional): Token para obtener la siguiente página

    Returns:
        Dict[str, Any]: {
            "messages": [
                {
                    "id": <ID_DEL_CORREO>,
                    "threadId": <ID_DEL_HILO>,
                    "Subject": <ASUNTO>,
                    "From": <REMITENTE>,
                    "Date": <FECHA_Y_HORA>
                },
                ...
            ],
            "nextPageToken": <str>  # None si no hay más páginas
        }
    """
    # CAMBIO: Usar gmail_utils.gmail_service
    service = gmail_utils.gmail_service

    # Formateo de argumentos
    query = args.get("query", "")
    max_results = args.get("maxResults", 10)
    page_token = args.get("pageToken")

    # Llama a la API list
    list_params = {"userId": "me", "maxResults": max_results}
    if query:
        list_params["q"] = query
    if page_token:
        list_params["pageToken"] = page_token

    resp = service.users().messages().list(**list_params).execute()
    ids = [m["id"] for m in resp.get("messages", [])]
    next_token = resp.get("nextPageToken")

    # Solicitud por lotes para obtener solo los metadatos
    results: List[Dict[str, Any]] = []
    if ids:
        batch = service.new_batch_http_request()
        def _collect(request_id, response, exception):
            if exception:
                # Omitir fallos individuales
                return
            hdrs = {h["name"]: h["value"] for h in response["payload"]["headers"]}
            results.append({
                "id": response["id"],
                "threadId": response.get("threadId"),
                "Subject": hdrs.get("Subject", ""),
                "From": hdrs.get("From", ""),
                "Date": hdrs.get("Date", ""),
            })

        for msg_id in ids:
            batch.add(
                service.users().messages().get(
                    userId="me",
                    id=msg_id,
                    format="metadata",
                    metadataHeaders=["Subject", "From", "Date"]
                ),
                callback=_collect
            )
        batch.execute()

    return {
        "messages": results,
        "nextPageToken": next_token
    }


async def delete_email(args: Dict[str, Any]) -> str:
    """
    Elimina el correo electrónico con el ID de mensaje especificado.

    Args:
        args (Dict[str, Any]):
            - messageid (str): ID del mensaje a eliminar.

    Returns:
        str: Mensaje del resultado de la eliminación (Ej: "Email deleted: ID_DEL_MENSAJE").
    """
    # CAMBIO: Usar gmail_utils.gmail_service
    gmail_utils.gmail_service.users().messages().delete(userId="me", id=args["messageid"]).execute()
    return f"Email deleted: {args['messageid']}"


# --- Herramientas: Operaciones de Etiquetas ---
async def modify_label(args: Dict[str, Any]) -> str:
    """
    Recibe un ID de mensaje y añade o elimina etiquetas al correo correspondiente.

    Args:
        args (Dict[str, Any]):
            - messageid (str): ID del mensaje objetivo.
            - addLabelIds (List[str], opcional): Lista de IDs de etiquetas a añadir.
            - removeLabelIds (List[str], opcional): Lista de IDs de etiquetas a eliminar.

    Returns:
        str: Mensaje del resultado de la operación.
    """
    body: Dict[str, Any] = {}
    # Añade dinámicamente solo los parámetros necesarios al cuerpo
    if "addLabelIds" in args: body["addLabelIds"] = args["addLabelIds"]
    if "removeLabelIds" in args: body["removeLabelIds"] = args["removeLabelIds"]
    # Analiza las claves del cuerpo y añade/elimina los IDs de etiquetas especificados
    # CAMBIO: Usar gmail_utils.gmail_service
    gmail_utils.gmail_service.users().messages().modify(
        userId="me",
        id=args["messageid"],
        body=body
    ).execute()
    return f"Label modified: {args['messageid']}"


async def create_label_tool(args: Dict[str, Any]) -> str:
    """
    Crea una nueva etiqueta.

    Args:
        args (Dict[str, Any]):
            - name (str): Nombre de la etiqueta.
            - messageListVisibility (str, opcional): Configuración de visibilidad en la lista de correos.
            - labelListVisibility (str, opcional): Configuración de visibilidad en la lista de etiquetas.

    Returns:
        str: Mensaje del resultado de la creación.
    """
    # CAMBIO: Usar gmail_utils.gmail_service
    lbl = create_label(
        gmail_utils.gmail_service,
        args["name"],
        args.get("messageListVisibility", "show"),
        args.get("labelListVisibility", "labelShow")
    )
    return f"Label created: {lbl['id']}: {lbl['name']}"


async def delete_label_tool(args: Dict[str, Any]) -> str:
    """
    Elimina la etiqueta especificada.

    Args:
        args (Dict[str, Any]):
            - name (str): Nombre de la etiqueta a eliminar.

    Returns:
        str: Mensaje del resultado de la eliminación.
    """
    # CAMBIO: Usar gmail_utils.gmail_service
    label = find_label_by_name(gmail_utils.gmail_service, args["name"])
    if not label:
        raise ValueError(f"Label '{args['name']}' not found")
    
    # CAMBIO: Usar gmail_utils.gmail_service
    result = delete_label(gmail_utils.gmail_service, label.id)
    return result["message"]


async def list_labels_tool() -> str:
    """
    Obtiene una lista de todas las etiquetas y las devuelve como una cadena.

    Args:
        Ninguno

    Returns:
        str: Lista de nombres de etiquetas (ID) y tipos, separados por saltos de línea.
    """
    # CAMBIO: Usar gmail_utils.gmail_service
    lbls = list_labels(gmail_utils.gmail_service)
    lines = [f"{l['name']} (ID: {l['id']}), Type: {l['type']}" for l in lbls["all"]]
    return "\n".join(lines)


async def get_or_create_label_tool(args: Dict[str, Any]) -> str:
    """
    Obtiene la etiqueta especificada o la crea si no existe.

    Args:
        args (Dict[str, Any]):
            - name (str): Nombre de la etiqueta.
            - messageListVisibility (str, opcional)
            - labelListVisibility (str, opcional)

    Returns:
        str: Mensaje de confirmación.
    """
    # CAMBIO: Usar gmail_utils.gmail_service
    lbl = get_or_create_label(
        gmail_utils.gmail_service, args["name"],
        args.get("messageListVisibility", "show"),
        args.get("labelListVisibility", "labelShow")
    )
    return f"Label ready: {lbl.id}: {lbl.name}"


async def update_label_tool(args: Dict[str, Any]) -> str:
    """
    Actualiza la configuración de la etiqueta especificada.

    La etiqueta objetivo se busca por nombre, y los siguientes atributos pueden actualizarse:
    - name: Nombre visible de la etiqueta (requerido)
    - messageListVisibility: Configuración de visibilidad en la lista de correos ("show" / "hide")
    - labelListVisibility: Configuración de visibilidad en la lista de etiquetas ("labelShow" / "labelHide" / "labelShowIfUnread")
    - color: Configuración de color de la etiqueta (diccionario con textColor / backgroundColor)
        - Color de fondo (backgroundColor): 
            #ac2b16, #cc3a21, #eaa041, #f2c960, #16a766, #43d692,
            #3c78d8, #4986e7, #8e63ce, #b99aff, #f691b2, #e07798,
            #616161, #a4c2f4, #d0bcf1, #fbc8d9, #f6c5be, #e4d7f5,
            #fad165, #fef1d1, #c6f3de, #a0eac9, #c9daf8, #b3efd3
        - Color del texto (textColor): 
            #ffffff, #000000

    Args:
        args (Dict[str, Any]):
            - name (str): Nombre de la etiqueta a actualizar (nombre de una etiqueta existente).
            - updates (Dict[str, Any]): Contenido de la actualización (cualquiera de los campos anteriores).
    """
    # 1) Desempaquetar si está anidado
    params = args.get("args", args)

    # 2) Comprobar campos obligatorios
    name = params.get("name")
    if not name:
        raise ValueError("Missing required argument: 'name'")

    # CAMBIO: Usar gmail_utils.gmail_service
    label = find_label_by_name(gmail_utils.gmail_service, name)
    if not label:
        raise ValueError(f"Label '{name}' not found")
    label_id = label.id

    # 3) Extraer actualizaciones
    raw_updates = params.get("updates")
    if not isinstance(raw_updates, dict):
        raise ValueError("Missing or invalid 'updates' argument")

    # 4) Claves de nivel superior permitidas
    allowed_top = {"name", "messageListVisibility", "labelListVisibility", "color"}
    allowed_backgrounds = {
        "#ac2b16","#cc3a21","#eaa041","#f2c960","#16a766","#43d692",
        "#3c78d8","#4986e7","#8e63ce","#b99aff","#f691b2","#e07798",
        "#616161","#a4c2f4","#d0bcf1","#fbc8d9","#f6c5be","#e4d7f5",
        "#fad165","#fef1d1","#c6f3de","#a0eac9","#c9daf8","#b3efd3"
    }
    allowed_texts = {"#ffffff", "#000000"}

    updates: Dict[str, Any] = {}
    for k, v in raw_updates.items():
        if k not in allowed_top:
            continue
        if k == "color":
            if not isinstance(v, dict):
                continue
            color_updates: Dict[str, str] = {}
            if "textColor" in v:
                if v["textColor"] not in allowed_texts:
                    raise ValueError(f"Invalid textColor: {v['textColor']}")
                color_updates["textColor"] = v["textColor"]
            if "backgroundColor" in v:
                if v["backgroundColor"] not in allowed_backgrounds:
                    raise ValueError(f"Invalid backgroundColor: {v['backgroundColor']}")
                color_updates["backgroundColor"] = v["backgroundColor"]
            if color_updates:
                updates["color"] = color_updates
        else:
            updates[k] = v

    if not updates:
        raise ValueError("No valid update fields provided")

    # 5) Realizar la actualización
    try:
        # CAMBIO: Usar gmail_utils.gmail_service
        updated = update_label(gmail_utils.gmail_service, label_id, updates)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise RuntimeError(f"update_label failed. updates={updates!r}, error={e!r}")

    name_display = updated.get("name") or label.name
    return f"Label updated: {updated.get('id', 'unknown')}: {name_display}"


async def find_label_by_name_tool(args: Dict[str, Any]) -> str:
    """
    Obtiene una etiqueta especificada por su nombre.

    Args:
        args (Dict[str, Any]):
            - name (str): Nombre de la etiqueta a buscar.

    Returns:
        str: Mensaje del resultado de la búsqueda.
    """
    # CAMBIO: Usar gmail_utils.gmail_service
    lbl = find_label_by_name(gmail_utils.gmail_service, args["name"])
    return f"Label found: {lbl.id}: {lbl.name}"





async def download_attachments(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Descarga los archivos adjuntos de un correo electrónico dado su ID.

    Args:
        args (Dict[str, Any]):
            - messageid (str): ID del mensaje del correo.
            - downloadDir (str, opcional): Ruta de descarga. Por defecto: la carpeta "Downloads" del usuario.

    Returns:
        Dict[str, Any]: {
            "attachments": [
                { "filename": "doc.pdf", "path": "ruta/doc.pdf" },
                ...
            ]
        }
    """
    message_id = args["messageid"]
    
    # MODIFICACIÓN CLAVE AQUÍ:
    # Obtiene la ruta de la carpeta de Descargas del usuario.
    default_downloads_path = os.path.expanduser('~/Downloads') 
    
    # Si se proporciona downloadDir en los argumentos, úsalo; de lo contrario, usa la carpeta de Descargas.
    download_dir = args.get("downloadDir", default_downloads_path)
    
    os.makedirs(download_dir, exist_ok=True)

    # CAMBIO: Usar gmail_utils.gmail_service
    service = gmail_utils.gmail_service
    msg = service.users().messages().get(userId="me", id=message_id, format="full").execute()

    attachments_info = []

    def extract_attachments(part):
        if part.get("filename") and part.get("body", {}).get("attachmentId"):
            attachment_id = part["body"]["attachmentId"]
            # CAMBIO: Usar gmail_utils.gmail_service
            attachment = service.users().messages().attachments().get(
                userId="me", messageId=message_id, id=attachment_id).execute()
            data = attachment["data"]
            file_data = base64.urlsafe_b64decode(data.encode("UTF-8"))

            filepath = os.path.join(download_dir, part["filename"])
            with open(filepath, "wb") as f:
                f.write(file_data)

            attachments_info.append({
                "filename": part["filename"],
                "path": filepath
            })

        for subpart in part.get("parts", []):
            extract_attachments(subpart)

    extract_attachments(msg["payload"])

    return { "attachments": attachments_info }

async def check_attachments(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Verifica si un correo electrónico tiene archivos adjuntos y lista sus detalles.

    Args:
        args (Dict[str, Any]):
            - messageid (str): ID del mensaje a inspeccionar.

    Returns:
        Dict[str, Any]: {
            "hasAttachments": bool,
            "attachments": [
                {
                    "filename": str,
                    "mimeType": str,
                    "size": int
                },
                ...
            ]
        }
    """
    message_id = args["messageid"]
    # CAMBIO: Usar gmail_utils.gmail_service
    service = gmail_utils.gmail_service

    # Obtiene el mensaje completo
    msg = service.users().messages().get(userId="me", id=message_id, format="full").execute()
    attachments = []

    def extract_attachments(part):
        # Si tiene nombre de archivo y un attachmentId, es un archivo adjunto
        if part.get("filename") and part.get("body", {}).get("attachmentId"):
            attachments.append({
                "filename": part["filename"],
                "mimeType": part.get("mimeType", "unknown"),
                "size": part["body"].get("size", 0)
            })
        # Revisa recursivamente las subpartes
        for subpart in part.get("parts", []):
            extract_attachments(subpart)

    extract_attachments(msg["payload"])

    return {
        "hasAttachments": len(attachments) > 0,
        "attachments": attachments
    }

