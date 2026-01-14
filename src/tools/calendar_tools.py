
from typing import Dict, Any, List, Optional
import utils.gmail_utils as gmail_utils 
#from googleapiclient.errors import HttpError
from datetime import datetime, timedelta 


#======================================================
# herramientas para consultar el calendario de google
#======================================================

# --- NUEVA HERRAMIENTA: Crear evento en Google Calendar ---
async def create_calendar_event(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Crea un evento en el calendario de Google y envía invitaciones a los asistentes.

    Args:
        args (Dict[str, Any]): Un diccionario con las siguientes claves:
            - summary (str): El título o resumen del evento.
            - start_datetime (str): Fecha y hora de inicio del evento en formato ISO 8601 (ej: "2025-05-30T10:00:00").
                                    Si no se especifica la hora, el evento se creará para todo el día.
            - end_datetime (str, opcional): Fecha y hora de fin del evento en formato ISO 8601 (ej: "2025-05-30T11:00:00").
                                          Si no se proporciona, se asumirá una duración por defecto (ej: 1 hora).
                                          Para eventos de todo el día, solo la fecha (ej: "2025-05-30").
            - description (str, opcional): Una descripción detallada del evento.
            - location (str, opcional): La ubicación física del evento.
            - attendees (List[str], opcional): Lista de direcciones de correo electrónico de los asistentes.
                                                Se enviará una invitación a cada uno.
            - calendar_id (str, opcional): El ID del calendario donde crear el evento (por defecto: "primary").

    Returns:
        Dict[str, Any]: Un diccionario con el resultado, incluyendo el ID del evento y un mensaje.
                        Ej: {"status": "success", "event_id": "...", "htmlLink": "...", "message": "Evento creado."}
                        O {"status": "error", "message": "Descripción del error."}
    """
    # CAMBIO: Usar gmail_utils.calendar_service para el servicio de calendario
    service = gmail_utils.calendar_service 
    if service is None:
        return {"status": "error", "message": "Servicio de Google Calendar no inicializado. Asegúrate de que las credenciales son válidas y la API está habilitada."}

    summary = args.get("summary")
    start_datetime_str = args.get("start_datetime")
    end_datetime_str = args.get("end_datetime")
    description = args.get("description")
    location = args.get("location")
    attendees_emails = args.get("attendees", [])
    calendar_id = args.get("calendar_id", "primary") # "primary" se refiere al calendario principal del usuario

    if not summary or not start_datetime_str:
        return {"status": "error", "message": "Se requieren 'summary' y 'start_datetime' para crear un evento."}

    event = {
        'summary': summary,
        'description': description,
        'location': location,
        'attendees': [{'email': email} for email in attendees_emails],
        'reminders': {
            'useDefault': False,
            'overrides': [
                {'method': 'email', 'minutes': 24 * 60}, # Recordatorio por correo 24 horas antes
                {'method': 'popup', 'minutes': 10},     # Recordatorio en pantalla 10 minutos antes
            ],
        },
    }

    is_all_day = False
    if 'T' not in start_datetime_str:
        is_all_day = True
        event['start'] = {'date': start_datetime_str}
        if end_datetime_str and 'T' not in end_datetime_str:
            try:
                end_date_obj = datetime.strptime(end_datetime_str, '%Y-%m-%d').date()
                event['end'] = {'date': str(end_date_obj)}
            except ValueError:
                event['end'] = {'date': str(datetime.strptime(start_datetime_str, '%Y-%m-%d').date() + timedelta(days=1))}
        else:
             event['end'] = {'date': str(datetime.strptime(start_datetime_str, '%Y-%m-%d').date() + timedelta(days=1))}
    else:
        event['start'] = {
            'dateTime': start_datetime_str,
            'timeZone': 'Europe/Madrid', # O tu zona horaria preferida
        }
        if end_datetime_str:
            event['end'] = {
                'dateTime': end_datetime_str,
                'timeZone': 'Europe/Madrid',
            }
        else:
            try:
                start_dt_obj = datetime.fromisoformat(start_datetime_str)
                event['end'] = {
                    'dateTime': (start_dt_obj + timedelta(hours=1)).isoformat(),
                    'timeZone': 'Europe/Madrid',
                }
            except ValueError:
                return {"status": "error", "message": "Formato de 'start_datetime' no válido para evento con hora. Use ISO 8601 (ej: 2025-05-30T10:00:00)."}

    try:
        created_event = service.events().insert(
            calendarId=calendar_id,
            body=event,
            sendUpdates='all' # Enviar invitaciones a los asistentes
        ).execute()

        return {
            "status": "success",
            "event_id": created_event.get('id'),
            "htmlLink": created_event.get('htmlLink'),
            "message": f"Evento '{created_event.get('summary')}' creado exitosamente en el calendario."
        }
    except Exception as e:
        print(f"Error al crear el evento de calendario: {e}")
        return {"status": "error", "message": f"No se pudo crear el evento de calendario: {e}"}
    

    # En src/tools.py

# ... (tus otras funciones de herramientas como create_calendar_event) ...

async def get_event_attendee_status(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Obtiene el estado de la convocatoria (asistencia) de los asistentes a un evento de calendario específico.

    Args:
        args (Dict[str, Any]): Un diccionario con las siguientes claves:
            - event_id (str): El ID único del evento de calendario.
            - calendar_id (str, opcional): El ID del calendario donde se encuentra el evento (por defecto: "primary").

    Returns:
        Dict[str, Any]: Un diccionario con el estado, el ID del evento y la lista de asistentes con sus estados.
                        Ej: {"status": "success", "event_id": "...", "attendees": [
                                {"email": "...", "response_status": "accepted"},
                                {"email": "...", "response_status": "needsAction"}
                            ]}
                        O {"status": "error", "message": "Descripción del error."}
    """
    event_id = args.get("event_id")
    calendar_id = args.get("calendar_id", "primary")

    if not event_id:
        return {"status": "error", "message": "El 'event_id' es un parámetro requerido."}

    if gmail_utils.calendar_service is None:
        return {"status": "error", "message": "El servicio de Google Calendar no está inicializado."}

    try:
        event = gmail_utils.calendar_service.events().get(
            calendarId=calendar_id,
            eventId=event_id
        ).execute()

        attendees_status = []
        if 'attendees' in event:
            for attendee in event['attendees']:
                attendees_status.append({
                    "email": attendee.get('email'),
                    "response_status": attendee.get('responseStatus')
                })
        else:
            # Si no hay 'attendees' significa que el evento no tiene invitados externos,
            # o es un evento personal sin respuestas específicas.
            attendees_status.append({"email": event.get('creator', {}).get('email'), "response_status": "accepted"})


        return {
            "status": "success",
            "event_id": event_id,
            "summary": event.get('summary'),
            "start": event.get('start', {}).get('dateTime') or event.get('start', {}).get('date'),
            "end": event.get('end', {}).get('dateTime') or event.get('end', {}).get('date'),
            "attendees": attendees_status,
            "message": f"Estado de la convocatoria para el evento '{event.get('summary', event_id)}' obtenido exitosamente."
        }

    except e as error:
        # Errores comunes: 404 si el evento no existe, 403 si no hay permisos para ese calendario/evento.
        if error.resp.status == 404:
            return {"status": "error", "message": f"Evento no encontrado con ID '{event_id}' en el calendario '{calendar_id}'."}
        elif error.resp.status == 403:
            return {"status": "error", "message": f"Permisos insuficientes para acceder al evento '{event_id}' en el calendario '{calendar_id}'. Asegúrate de que el token tiene el scope correcto y que tienes acceso a este evento."}
        else:
            return {"status": "error", "message": f"No se pudo obtener el estado del evento de calendario: {error}"}
    except Exception as e:
        return {"status": "error", "message": f"Ocurrió un error inesperado al obtener el estado del evento: {e}"}