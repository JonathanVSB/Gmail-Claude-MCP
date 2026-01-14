# memory_tools.py - Sistema de Memoria Contextual para MCP
#
# Permite guardar, leer, actualizar y eliminar información contextual del proyecto
# con organización por secciones, tags y prioridades

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# === CONFIGURACIÓN ===
CREDENTIALS_DIR = Path("credentials")
MEMORY_FILE = CREDENTIALS_DIR / "context_memory.json"

# === ESTRUCTURA DE MEMORIA ===
def get_default_memory_structure():
    """Estructura base de la memoria contextual"""
    return {
        "metadata": {
            "created": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "total_entries": 0,
            "version": "1.0.0"
        },
        "sections": {},
        "entries": []
    }

# === UTILIDADES BÁSICAS ===
def load_memory() -> Dict:
    """Carga la memoria desde el archivo JSON"""
    try:
        if not MEMORY_FILE.exists():
            return get_default_memory_structure()
        
        with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Error cargando memoria: {e}")
        return get_default_memory_structure()

def save_memory(memory_data: Dict) -> bool:
    """Guarda la memoria al archivo JSON"""
    try:
        # Asegurar que el directorio credentials existe
        CREDENTIALS_DIR.mkdir(exist_ok=True)
        
        # Actualizar metadata
        memory_data["metadata"]["last_updated"] = datetime.now().isoformat()
        memory_data["metadata"]["total_entries"] = len(memory_data["entries"])
        
        with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(memory_data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"❌ Error guardando memoria: {e}")
        return False

def generate_entry_id() -> str:
    """Genera un ID único para una entrada"""
    return str(uuid.uuid4())[:8]

def format_status_emoji(status: str) -> str:
    """Convierte status a emoji"""
    status_map = {
        "active": "🟢",
        "completed": "✅", 
        "pending": "🟡",
        "cancelled": "🔴",
        "paused": "⚪",
        "review": "🔍"
    }
    return status_map.get(status.lower(), "⚪")

def format_priority_emoji(priority: str) -> str:
    """Convierte prioridad a emoji"""
    priority_map = {
        "high": "🔴",
        "medium": "🟡", 
        "low": "🟢",
        "critical": "🚨"
    }
    return priority_map.get(priority.lower(), "⚪")

# === FUNCIONES MCP ===

def write_memory_tool(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Escribe una nueva entrada en la memoria contextual
    
    Argumentos:
    - content (str): Contenido de la entrada
    - tags (list): Lista de tags para categorizar
    - section (str): Sección donde guardar (opcional)
    - status (str): Estado de la entrada (active, completed, pending, etc.)
    - priority (str): Prioridad (high, medium, low, critical)
    """
    try:
        # Validar argumentos requeridos
        if not args.get("content"):
            return {"error": "El campo 'content' es requerido"}
        
        content = args["content"]
        tags = args.get("tags", [])
        section = args.get("section", "GENERAL")
        status = args.get("status", "active")
        priority = args.get("priority", "medium")
        
        # Cargar memoria actual
        memory = load_memory()
        
        # Crear nueva entrada
        entry_id = generate_entry_id()
        new_entry = {
            "id": entry_id,
            "content": content,
            "tags": tags if isinstance(tags, list) else [tags],
            "section": section.upper(),
            "status": status.lower(),
            "priority": priority.lower(),
            "created": datetime.now().isoformat(),
            "updated": datetime.now().isoformat()
        }
        
        # Agregar entrada
        memory["entries"].append(new_entry)
        
        # Actualizar sección
        if section.upper() not in memory["sections"]:
            memory["sections"][section.upper()] = {
                "created": datetime.now().isoformat(),
                "entries_count": 0
            }
        memory["sections"][section.upper()]["entries_count"] += 1
        
        # Guardar
        if save_memory(memory):
            status_emoji = format_status_emoji(status)
            priority_emoji = format_priority_emoji(priority)
            
            return {
                "success": True,
                "message": f"✅ Memoria actualizada en sección '{section}' | ID: {entry_id} | Tags: {tags}",
                "entry_id": entry_id,
                "section": section,
                "status": f"{status_emoji} {status}",
                "priority": f"{priority_emoji} {priority}"
            }
        else:
            return {"error": "Error guardando en archivo"}
            
    except Exception as e:
        return {"error": f"Error escribiendo memoria: {str(e)}"}

def read_memory_tool(args: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Lee la memoria contextual completa o filtrada
    
    Argumentos opcionales:
    - section (str): Filtrar por sección específica
    - tags (list): Filtrar por tags
    - status (str): Filtrar por status
    - limit (int): Limitar número de entradas
    """
    try:
        memory = load_memory()
        entries = memory["entries"]
        
        # Aplicar filtros si se proporcionan
        if args:
            section = args.get("section")
            tags_filter = args.get("tags", [])
            status_filter = args.get("status")
            limit = args.get("limit")
            
            if section:
                entries = [e for e in entries if e["section"].upper() == section.upper()]
            
            if tags_filter:
                if isinstance(tags_filter, str):
                    tags_filter = [tags_filter]
                entries = [e for e in entries if any(tag in e["tags"] for tag in tags_filter)]
            
            if status_filter:
                entries = [e for e in entries if e["status"] == status_filter.lower()]
            
            if limit and isinstance(limit, int):
                entries = entries[-limit:]  # Últimas N entradas
        
        # Formatear salida
        result = []
        result.append("📊 **RESUMEN DE MEMORIA**")
        result.append(f"📅 Creada: {memory['metadata']['created']}")
        result.append(f"🔄 Última actualización: {memory['metadata']['last_updated']}")
        result.append(f"📈 Total entradas: {memory['metadata']['total_entries']}")
        result.append("=" * 50)
        
        # Agrupar por sección
        sections_dict = {}
        for entry in entries:
            section = entry["section"]
            if section not in sections_dict:
                sections_dict[section] = []
            sections_dict[section].append(entry)
        
        # Mostrar por sección
        for section_name, section_entries in sections_dict.items():
            result.append(f"\n🗂️ **SECCIÓN: {section_name}**\n")
            
            for entry in section_entries:
                status_emoji = format_status_emoji(entry["status"])
                priority_emoji = format_priority_emoji(entry["priority"])
                
                result.append(f"{status_emoji} {priority_emoji} **ID: {entry['id']}** | {entry['updated']}")
                result.append(f"📝 {entry['content']}")
                result.append(f"🏷️ Tags: {', '.join(entry['tags'])}")
                result.append("-" * 30)
        
        return {
            "success": True,
            "content": "\n".join(result),
            "total_entries": len(entries),
            "sections": list(sections_dict.keys())
        }
        
    except Exception as e:
        return {"error": f"Error leyendo memoria: {str(e)}"}

def update_memory_entry(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Actualiza una entrada existente en la memoria
    
    Argumentos:
    - entry_id (str): ID de la entrada a actualizar
    - content (str): Nuevo contenido (opcional)
    - tags (list): Nuevos tags (opcional)
    - status (str): Nuevo status (opcional)
    - priority (str): Nueva prioridad (opcional)
    """
    try:
        entry_id = args.get("entry_id")
        if not entry_id:
            return {"error": "El campo 'entry_id' es requerido"}
        
        memory = load_memory()
        
        # Buscar entrada
        entry_found = False
        for entry in memory["entries"]:
            if entry["id"] == entry_id:
                entry_found = True
                
                # Actualizar campos proporcionados
                if "content" in args:
                    entry["content"] = args["content"]
                if "tags" in args:
                    entry["tags"] = args["tags"] if isinstance(args["tags"], list) else [args["tags"]]
                if "status" in args:
                    entry["status"] = args["status"].lower()
                if "priority" in args:
                    entry["priority"] = args["priority"].lower()
                
                entry["updated"] = datetime.now().isoformat()
                break
        
        if not entry_found:
            return {"error": f"No se encontró entrada con ID: {entry_id}"}
        
        # Guardar
        if save_memory(memory):
            return {
                "success": True,
                "message": f"✅ Entrada {entry_id} actualizada exitosamente",
                "entry_id": entry_id
            }
        else:
            return {"error": "Error guardando cambios"}
            
    except Exception as e:
        return {"error": f"Error actualizando memoria: {str(e)}"}

def delete_memory_entry(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Elimina una entrada de la memoria
    
    Argumentos:
    - entry_id (str): ID de la entrada a eliminar
    """
    try:
        entry_id = args.get("entry_id")
        if not entry_id:
            return {"error": "El campo 'entry_id' es requerido"}
        
        memory = load_memory()
        original_count = len(memory["entries"])
        
        # Filtrar entrada a eliminar
        memory["entries"] = [e for e in memory["entries"] if e["id"] != entry_id]
        
        if len(memory["entries"]) == original_count:
            return {"error": f"No se encontró entrada con ID: {entry_id}"}
        
        # Guardar
        if save_memory(memory):
            return {
                "success": True,
                "message": f"🗑️ Entrada {entry_id} eliminada exitosamente"
            }
        else:
            return {"error": "Error guardando cambios"}
            
    except Exception as e:
        return {"error": f"Error eliminando entrada: {str(e)}"}

def clear_memory(args: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Limpia toda la memoria (usar con precaución)
    
    Argumentos opcionales:
    - confirm (bool): Confirmación requerida
    """
    try:
        if not args or not args.get("confirm"):
            return {
                "error": "⚠️ Operación peligrosa. Usa {'confirm': True} para confirmar limpieza completa"
            }
        
        # Crear memoria vacía
        empty_memory = get_default_memory_structure()
        
        if save_memory(empty_memory):
            return {
                "success": True,
                "message": "🗑️ Memoria limpiada completamente"
            }
        else:
            return {"error": "Error limpiando memoria"}
            
    except Exception as e:
        return {"error": f"Error limpiando memoria: {str(e)}"}

def search_memory(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Busca en la memoria por contenido
    
    Argumentos:
    - query (str): Texto a buscar
    - case_sensitive (bool): Búsqueda sensible a mayúsculas (opcional)
    """
    try:
        query = args.get("query")
        if not query:
            return {"error": "El campo 'query' es requerido"}
        
        case_sensitive = args.get("case_sensitive", False)
        memory = load_memory()
        
        # Buscar en contenido y tags
        results = []
        search_query = query if case_sensitive else query.lower()
        
        for entry in memory["entries"]:
            content = entry["content"] if case_sensitive else entry["content"].lower()
            tags = entry["tags"] if case_sensitive else [tag.lower() for tag in entry["tags"]]
            
            if search_query in content or any(search_query in tag for tag in tags):
                results.append(entry)
        
        if not results:
            return {
                "success": True,
                "message": f"❌ No se encontraron resultados para: '{query}'",
                "results": []
            }
        
        # Formatear resultados
        result_lines = []
        result_lines.append(f"🔍 **RESULTADOS DE BÚSQUEDA: '{query}'**")
        result_lines.append(f"📈 Encontradas {len(results)} entradas")
        result_lines.append("=" * 40)
        
        for entry in results:
            status_emoji = format_status_emoji(entry["status"])
            priority_emoji = format_priority_emoji(entry["priority"])
            
            result_lines.append(f"\n{status_emoji} {priority_emoji} **ID: {entry['id']}** | {entry['section']}")
            result_lines.append(f"📝 {entry['content'][:100]}..." if len(entry['content']) > 100 else f"📝 {entry['content']}")
            result_lines.append(f"🏷️ Tags: {', '.join(entry['tags'])}")
        
        return {
            "success": True,
            "content": "\n".join(result_lines),
            "results": results,
            "total_found": len(results)
        }
        
    except Exception as e:
        return {"error": f"Error buscando en memoria: {str(e)}"}

def get_memory_statistics() -> Dict[str, Any]:
    """Obtiene estadísticas de la memoria contextual"""
    try:
        memory = load_memory()
        
        # Estadísticas por sección
        section_stats = {}
        status_stats = {}
        priority_stats = {}
        
        for entry in memory["entries"]:
            # Por sección
            section = entry["section"]
            section_stats[section] = section_stats.get(section, 0) + 1
            
            # Por status
            status = entry["status"]
            status_stats[status] = status_stats.get(status, 0) + 1
            
            # Por prioridad
            priority = entry["priority"]
            priority_stats[priority] = priority_stats.get(priority, 0) + 1
        
        return {
            "success": True,
            "metadata": memory["metadata"],
            "sections": section_stats,
            "status_distribution": status_stats,
            "priority_distribution": priority_stats,
            "total_entries": len(memory["entries"])
        }
        
    except Exception as e:
        return {"error": f"Error obteniendo estadísticas: {str(e)}"}

# === INICIALIZACIÓN ===
if __name__ == "__main__":
    print("🧪 Testing memory tools...")
    # Código de test aquí si necesitas
else:
    try:
        # Crear directorio credentials si no existe
        CREDENTIALS_DIR.mkdir(exist_ok=True)
        
        # Inicializar archivo de memoria si no existe
        if not MEMORY_FILE.exists():
            save_memory(get_default_memory_structure())
            print(" Sistema de memoria contextual inicializado")
        
        print(" Memory tools cargadas exitosamente")
    except Exception as e:
        print(f"❌ Error inicializando memory tools: {e}")