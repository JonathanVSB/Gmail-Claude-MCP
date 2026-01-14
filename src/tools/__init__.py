# src/tools.py - Archivo agregador de herramientas

# Importa todas las funciones (herramientas) de los submódulos

# Herramientas de Correo Electrónico
from tools.email_tools import (
    send_email,
    create_draft,
    read_email,
    search_emails,
    delete_email,
    modify_label,
    create_label_tool,
    delete_label_tool,
    list_labels_tool,
    get_or_create_label_tool,
    update_label_tool,
    find_label_by_name_tool,
    check_attachments,
    download_attachments, 
)

# Herramientas de Calendario
from tools.calendar_tools import (
    create_calendar_event,
    get_event_attendee_status,
   
  
)

# Herramientas de Archivos
from tools.file_tools import (
    open_file_location,
    list_downloaded_files,
    list_user_files,
    scan_and_read_documents,
    read_document_content,

)

from .contacts_tools import (
    list_google_contacts,
    search_google_contacts,
    get_google_contact_details,
    search_google_contacts_by_name,
    search_google_contacts_by_email,
    search_google_contacts_by_phone
)

from .memory_tools import (
    write_memory_tool,
    read_memory_tool, 
    update_memory_entry,
    delete_memory_entry,
    clear_memory,
    search_memory,
    get_memory_statistics
)


ALL_TOOLS = {
    
    # Herramientas de Email
    "send_email": send_email,
    "create_draft": create_draft,
    "read_email": read_email,
    "search_emails": search_emails,
    "delete_email": delete_email,
    "modify_label": modify_label,
    "create_label": create_label_tool, # Nota: La herramienta se llama 'create_label', no 'create_label_tool' en la IA
    "delete_label": delete_label_tool,
    "list_labels": list_labels_tool,
    "get_or_create_label": get_or_create_label_tool,
    "update_label": update_label_tool,
    "find_label_by_name": find_label_by_name_tool,

    # Herramientas de Calendario
    "create_calendar_event": create_calendar_event,
    "get_event_attendee_status": get_event_attendee_status,

    # Herramientas de Archivos
    "open_file_location": open_file_location,
    "list_downloaded_files": list_downloaded_files,
    "list_user_files": list_user_files,
    "scan_and_read_documents": scan_and_read_documents,
    "read_document_content": read_document_content,
    "check_attachments": check_attachments,
    "download_attachments": download_attachments,

    # Herramientas de Contacts
    "list_google_contacts": list_google_contacts,
    "search_google_contacts": search_google_contacts,
    "get_google_contact_details": get_google_contact_details,
    "search_google_contacts_by_name": search_google_contacts_by_name,
    "search_google_contacts_by_email": search_google_contacts_by_email,
    "search_google_contacts_by_phone": search_google_contacts_by_phone,

    # Herramientas de memoria
    "write_memory_tool": write_memory_tool,
    "read_memory_tool": read_memory_tool, 
    "update_memory_entry": update_memory_entry,
    "delete_memory_entry": delete_memory_entry,
    "clear_memory": clear_memory,
    "search_memory": search_memory,
    "get_memory_statistics": get_memory_statistics,

}

