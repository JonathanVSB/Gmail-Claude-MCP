# src/contacts_tools.py
import asyncio # Para asyncio.to_thread

# Asumimos que gmail_utils.py se importa y tiene un atributo 'people_service'
# que se establece después de la autenticación.
import utils.gmail_utils as gmail_utils
from googleapiclient.errors import HttpError

# --- Helper Function (privada al módulo) ---
def _extract_contact_info_from_person(person_data: dict) -> dict:
    """
    Extrae y formatea la información de contacto desde el objeto 'person' de la API.
    """
    names = person_data.get('names', [])
    emails = person_data.get('emailAddresses', [])
    phones = person_data.get('phoneNumbers', [])
    
    contact_info = {
        "resource_name": person_data.get('resourceName'), # Importante para obtener detalles completos o actualizar
        "name": "N/A", 
        "emails": [], 
        "phones": []
    }

    if names:
        contact_info["name"] = names[0].get('displayName', "N/A")
    
    if emails:
        contact_info["emails"] = [email.get('value') for email in emails if email.get('value')]

    if phones:
        contact_info["phones"] = [phone.get('value') for phone in phones if phone.get('value')]
    
    return contact_info

# --- Funciones de la API de Contactos ---

async def list_google_contacts(args: dict) -> dict:
    """
    Lista los contactos del usuario.
    Args:
        args (dict): Un diccionario que puede contener:
            - count (int, opcional): Número de contactos a listar (por defecto 10).
    Returns:
        dict: Resultado con estado, mensaje y lista de contactos.
    """
    count = args.get('count', 10)
    
    if not hasattr(gmail_utils, 'people_service') or gmail_utils.people_service is None:
        return {"status": "error", "message": "Servicio de Google People API no inicializado en gmail_utils."}
    
    people_service = gmail_utils.people_service
    
    print(f"\nListando los primeros {count} contactos de Google...")
    try:
        def _api_call():
            return people_service.people().connections().list(
                resourceName='people/me',
                pageSize=count,
                personFields='names,emailAddresses,phoneNumbers' # resourceName ya viene implícito
            ).execute()

        results = await asyncio.to_thread(_api_call)
        connections = results.get('connections', [])

        if not connections:
            print("No se encontraron contactos.")
            return {"status": "success", "contacts": [], "message": "No se encontraron contactos."}
        
        contact_list = []
        for person_data in connections:
            contact_info = _extract_contact_info_from_person(person_data)
            contact_list.append(contact_info)
            print(f"- Nombre: {contact_info['name']}, Emails: {contact_info['emails']}, Teléfonos: {contact_info['phones']}")
        return {"status": "success", "contacts": contact_list, "message": f"Se listaron {len(contact_list)} contactos."}
    
    except HttpError as err:
        message = f"Error de API al listar contactos: {err}"
        print(message)
        return {"status": "error", "message": message}
    except Exception as e:
        message = f"Error inesperado al listar contactos: {e}"
        print(message)
        return {"status": "error", "message": message}


async def search_google_contacts(args: dict) -> dict:
    """
    Busca contactos de Google basado en una cadena de consulta.
    Args:
        args (dict): Un diccionario con las siguientes claves:
            - query (str): La cadena de texto para buscar (nombre, email, teléfono, etc.).
            - count (int, opcional): Número máximo de resultados (por defecto 10).
    Returns:
        dict: Resultado con estado, mensaje y lista de contactos encontrados.
    """
    query_string = args.get("query")
    count = args.get('count', 10)

    if not query_string:
        return {"status": "error", "message": "El parámetro 'query' es requerido para la búsqueda."}

    if not hasattr(gmail_utils, 'people_service') or gmail_utils.people_service is None:
        return {"status": "error", "message": "Servicio de Google People API no inicializado en gmail_utils."}
    
    people_service = gmail_utils.people_service

    print(f"\nBuscando contactos de Google con consulta: '{query_string}'...")
    try:
        def _api_call():
            return people_service.people().searchContacts(
                query=query_string,
                pageSize=count,
                readMask='names,emailAddresses,phoneNumbers' # resourceName ya viene implícito en 'person'
            ).execute()
        
        results = await asyncio.to_thread(_api_call)
        search_results_raw = results.get('results', [])
        
        if not search_results_raw:
            print("No se encontraron resultados para la búsqueda.")
            return {"status": "success", "contacts": [], "message": f"No se encontraron contactos para '{query_string}'."}

        contact_list = []
        for item in search_results_raw:
            person_data = item.get('person', {})
            contact_info = _extract_contact_info_from_person(person_data)
            contact_list.append(contact_info)
            print(f"- Hallado: Nombre: {contact_info['name']}, Emails: {contact_info['emails']}, Teléfonos: {contact_info['phones']}")
        return {"status": "success", "contacts": contact_list, "message": f"Se encontraron {len(contact_list)} contactos para '{query_string}'."}
    
    except HttpError as err:
        message = f"Error de API en la búsqueda de contactos: {err}"
        print(message)
        return {"status": "error", "message": message}
    except Exception as e:
        message = f"Error inesperado en la búsqueda de contactos: {e}"
        print(message)
        return {"status": "error", "message": message}


async def get_google_contact_details(args: dict) -> dict:
    """
    Obtiene detalles de un contacto específico por su resourceName.
    Args:
        args (dict): Un diccionario con las siguientes claves:
            - resource_name (str): El ID de recurso del contacto (ej: "people/c123456...").
    Returns:
        dict: Resultado con estado, mensaje y detalles del contacto.
    """
    resource_name = args.get("resource_name")

    if not resource_name:
        return {"status": "error", "message": "El parámetro 'resource_name' es requerido."}

    if not hasattr(gmail_utils, 'people_service') or gmail_utils.people_service is None:
        return {"status": "error", "message": "Servicio de Google People API no inicializado en gmail_utils."}
        
    people_service = gmail_utils.people_service

    print(f"\nObteniendo detalles para el contacto de Google: '{resource_name}'...")
    try:
        # Lista más amplia de campos que podríamos querer
        person_fields = 'names,emailAddresses,phoneNumbers,biographies,birthdays,urls,organizations,addresses,photos,memberships,metadata'
        
        def _api_call():
            return people_service.people().get(
                resourceName=resource_name,
                personFields=person_fields
            ).execute()

        person_data = await asyncio.to_thread(_api_call)
        
        # Aquí puedes decidir cuánta información detallada devolver.
        # Por ahora, usaremos el helper y luego añadiremos más si es necesario.
        contact_details = _extract_contact_info_from_person(person_data)
        
        # Opcionalmente, añadir más campos al diccionario contact_details desde person_data:
        contact_details['biographies'] = [bio.get('value') for bio in person_data.get('biographies', []) if bio.get('value')]
        contact_details['birthdays'] = [
            {
                "date": bday.get('date', {}),
                "text": bday.get('text')
            } 
            for bday in person_data.get('birthdays', [])
        ]
        contact_details['organizations'] = [
            {
                "name": org.get('name'),
                "title": org.get('title')
            } 
            for org in person_data.get('organizations', [])
        ]
        # ... y así para otros campos como urls, addresses, photos (devuelve URL), etc.

        print(f"Detalles para {contact_details.get('name', resource_name)} obtenidos.")
        return {"status": "success", "contact_details": contact_details}
            
    except HttpError as err:
        message = f"Error de API al obtener detalles del contacto ({resource_name}): {err}"
        print(message)
        return {"status": "error", "message": message}
    except Exception as e:
        message = f"Error inesperado al obtener detalles ({resource_name}): {e}"
        print(message)
        return {"status": "error", "message": message}


# --- Funciones de búsqueda específicas (delegan en la búsqueda genérica) ---

async def search_google_contacts_by_name(args: dict) -> dict:
    """Busca contactos por nombre."""
    name_query = args.get("name")
    if not name_query:
        return {"status": "error", "message": "El parámetro 'name' es requerido."}
    print(f"\nBuscando por nombre en Google Contacts: {name_query}")
    return await search_google_contacts({"query": name_query, "count": args.get("count", 10)})

async def search_google_contacts_by_email(args: dict) -> dict:
    """Busca contactos por email."""
    email_query = args.get("email")
    if not email_query:
        return {"status": "error", "message": "El parámetro 'email' es requerido."}
    print(f"\nBuscando por email en Google Contacts: {email_query}")
    return await search_google_contacts({"query": email_query, "count": args.get("count", 10)})

async def search_google_contacts_by_phone(args: dict) -> dict:
    """Busca contactos por número de teléfono."""
    phone_query = args.get("phone")
    if not phone_query:
        return {"status": "error", "message": "El parámetro 'phone' es requerido."}
    print(f"\nBuscando por teléfono en Google Contacts: {phone_query}")
    return await search_google_contacts({"query": phone_query, "count": args.get("count", 10)})