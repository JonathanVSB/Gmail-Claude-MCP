# src/tools/file_tools.py
from typing import Dict, Any, List, Optional, Tuple # Tuple es útil en algunas funciones
import os, subprocess, sys
import mimetypes # Para adivinar tipos MIME de archivos
import base64 # Para decodificar archivos adjuntos en download_attachments
import asyncio
# Para las funciones de lectura/escaneo de documentos
import PyPDF2 # Para PDFs
import docx # Para .docx
import csv # Para .csv
import pandas as pd # Opcional pero muy útil para CSV/XLSX
import json
import xml.etree.ElementTree as ET
from openpyxl import load_workbook # Para .xlsx
from pathlib import Path






#====================================================================
# METODOS PARA PODER LEER DISCO
#====================================================================


async def list_downloaded_files(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Lista los archivos descargados en una carpeta dada, con detalles básicos.

    Args:
        args (Dict[str, Any]):
            - downloadDir (str): Carpeta donde buscar archivos.

    Returns:
        Dict[str, Any]: {
            "files": [
                { "filename": "doc.pdf", "size": 102400, "mimeType": "application/pdf" },
                ...
            ]
        }
    """
    folder = args.get("downloadDir", "attachments")
    if not os.path.isdir(folder):
        return { "files": [], "message": f"La carpeta '{folder}' no existe." }

    files_info = []
    for filename in os.listdir(folder):
        full_path = os.path.join(folder, filename)
        if os.path.isfile(full_path):
            size = os.path.getsize(full_path)
            mime, _ = mimetypes.guess_type(filename)
            files_info.append({
                "filename": filename,
                "size": size,
                "mimeType": mime or "unknown"
            })

    return { "files": files_info }





async def list_user_files(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Lista archivos accesibles desde una carpeta base del usuario.

    Args:
        args (Dict[str, Any]):
            - baseDir (str, opcional): Ruta base (por defecto: "data")
                                        Soporta alias como "Documents", "Desktop", "Downloads".
            - recursive (bool, opcional): Si busca en subdirectorios (por defecto: False)
            - nameFilter (str, opcional): Parte del nombre del archivo a buscar
            - maxResults (int, opcional): Límite de archivos devueltos (por defecto 100)

    Returns:
        Dict[str, Any]: {
            "files": [{ "path": ..., "size": ..., "isDir": ... }],
            "message": str
        }
    """
    aliases = {
        "documentos": Path.home() / "Documents",
        "documents": Path.home() / "Documents",
        "escritorio": Path.home() / "Desktop",
        "desktop": Path.home() / "Desktop",
        "descargas": Path.home() / "Downloads",
        "downloads": Path.home() / "Downloads",
    }

    requested = args.get("baseDir", "data")
    recursive = args.get("recursive", False)
    name_filter = args.get("nameFilter", "").lower()
    max_results = args.get("maxResults", 100)

    base_dir = aliases.get(requested.lower(), Path(os.path.expanduser(requested))).resolve()

    if not base_dir.exists():
        return { "files": [], "message": f"La carpeta '{base_dir}' no existe." }

    result = []
    
    system_dirs_to_skip = {'System Volume Information', '$Recycle.Bin', 'Windows', 
                           'Program Files', 'Program Files (x86)', '$WinREAgent', 
                           'AppData', 'ProgramData', 'Recovery'}

    def explore(path: Path):
        nonlocal result
        try:
            for entry in path.iterdir():
                if len(result) >= max_results:
                    return
                
                if entry.is_dir() and entry.name in system_dirs_to_skip:
                    continue

                try:
                    if name_filter and name_filter not in entry.name.lower():
                        continue
                    
                    if any(sys_dir in str(entry) for sys_dir in ['\\Windows\\', '\\Program Files\\', '\\Program Files (x86)\\', '\\$Recycle.Bin\\']):
                        continue

                    result.append({
                        "path": str(entry),
                        "size": entry.stat().st_size if entry.is_file() else 0,
                        "isDir": entry.is_dir()
                    })
                    if recursive and entry.is_dir():
                        explore(entry)
                except Exception:
                    pass
        except PermissionError:
            pass
        except Exception:
            pass

    explore(base_dir)

    return {
        "files": result,
        "message": f"Se encontraron {len(result)} archivos en '{base_dir}'."
    }


async def read_document_content(file_path: str) -> Optional[str]:
    """
    Lee el contenido de texto de un documento en varios formatos.
    Ahora incluye soporte para código fuente (.py, .js, .html, .css, .json, .vb, etc.)

    Args:
        file_path (str): La ruta completa al archivo del documento.

    Returns:
        Optional[str]: El contenido de texto del documento, o None si el formato no es compatible
                       o si ocurre un error durante la lectura.
    """
    if not os.path.exists(file_path):
        return None

    file_extension = os.path.splitext(file_path)[1].lower()
    content = None

    try:
        # Archivos de texto plano y código fuente
        if file_extension in ['.txt', '.py', '.js', '.html', '.css', '.sql', '.xml', 
                             '.yaml', '.yml', '.md', '.ts', '.jsx', '.tsx', '.vue',
                             '.php', '.rb', '.go', '.rs', '.cpp', '.c', '.h', '.java',
                             '.cs', '.vb', '.vbs', '.ps1', '.sh', '.bat', '.cmd',
                             '.config', '.conf', '.ini', '.log']:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

        # JSON con formateo especial
        elif file_extension == '.json':
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                try:
                    # Intenta parsear y re-formatear el JSON
                    json_data = json.load(f)
                    content = f"=== ARCHIVO JSON: {os.path.basename(file_path)} ===\n"
                    content += json.dumps(json_data, indent=2, ensure_ascii=False)
                except json.JSONDecodeError:
                    # Si no es JSON válido, léelo como texto plano
                    f.seek(0)
                    content = f.read()

        # Archivos de Visual Studio (.vbproj, .csproj, etc.)
        elif file_extension in ['.vbproj', '.csproj', '.vcxproj', '.sln']:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f"=== ARCHIVO DE PROYECTO VS: {os.path.basename(file_path)} ===\n"
                content += f.read()

        # Archivos XML específicos de desarrollo
        elif file_extension in ['.xaml', '.resx', '.config']:
            try:
                tree = ET.parse(file_path)
                root = tree.getroot()
                content = f"=== ARCHIVO XML: {os.path.basename(file_path)} ===\n"
                content += ET.tostring(root, encoding='unicode', method='xml')
            except ET.ParseError:
                # Si falla el parsing XML, léelo como texto plano
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()

        # Mantener el código existente para otros formatos...
        elif file_extension == '.pdf':
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                text = ""
                for page_num in range(len(reader.pages)):
                    text += reader.pages[page_num].extract_text() or ""
                content = text

        elif file_extension == '.docx':
            doc = docx.Document(file_path)
            text = [para.text for para in doc.paragraphs]
            content = "\n".join(text)

        elif file_extension == '.csv':
            df = pd.read_csv(file_path)
            content = df.to_string(index=False)

        elif file_extension == '.xlsx':
            xl = pd.ExcelFile(file_path)
            all_sheets_text = []
            for sheet_name in xl.sheet_names:
                df = xl.parse(sheet_name)
                all_sheets_text.append(f"--- Hoja: {sheet_name} ---\n")
                all_sheets_text.append(df.to_string(index=False, header=True))
                all_sheets_text.append("\n\n")
            content = "\n".join(all_sheets_text)
        else:
            return None

    except FileNotFoundError:
        return None
    except Exception as e:
        print(f"Error inesperado al leer {file_path}: {e}")
        return None

    return content

# També actualitza la llista d'extensions suportades en scan_and_read_documents:

# A la funció scan_and_read_documents, canvia aquesta línia:
# supported_extensions = {'.txt', '.pdf', '.docx', '.csv', '.xlsx'}

# Per aquesta:
supported_extensions = {
    # Documents tradicionals
    '.txt', '.pdf', '.docx', '.csv', '.xlsx',
    # Codi font
    '.py', '.js', '.html', '.css', '.json', '.xml', '.yaml', '.yml', '.md',
    '.ts', '.jsx', '.tsx', '.vue', '.php', '.rb', '.go', '.rs', '.cpp', 
    '.c', '.h', '.java', '.cs', '.vb', '.vbs', '.ps1', '.sh', '.bat', '.cmd',
    # Visual Studio específics
    '.vbproj', '.csproj', '.vcxproj', '.sln', '.xaml', '.resx', '.config',
    # Altres desenvolupament
    '.sql', '.conf', '.ini', '.log'
}

# Nova funció específica per analitzar projectes de desenvolupament:

async def analyze_development_project(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analiza un proyecto de desarrollo identificando estructura, tecnologías y archivos clave.
    
    Args:
        args (Dict[str, Any]):
            - projectPath (str): Ruta al directorio del proyecto
            - includeCode (bool, opcional): Si incluir contenido de archivos de código (por defecto: False)
            - maxFiles (int, opcional): Límite de archivos a analizar (por defecto: 50)
    
    Returns:
        Dict[str, Any]: Análisis completo del proyecto
    """
    project_path = args.get("projectPath", "")
    include_code = args.get("includeCode", False)
    max_files = args.get("maxFiles", 50)
    
    if not os.path.exists(project_path):
        return {"error": f"El directorio del proyecto no existe: {project_path}"}
    
    project_analysis = {
        "project_path": project_path,
        "project_type": "unknown",
        "technologies": [],
        "structure": {},
        "key_files": [],
        "statistics": {
            "total_files": 0,
            "code_files": 0,
            "config_files": 0,
            "doc_files": 0
        }
    }
    
    # Detectar tipo de proyecto basado en archivos clave
    key_indicators = {
        "Python": ["requirements.txt", "setup.py", "pyproject.toml", "Pipfile"],
        "Node.js": ["package.json", "yarn.lock", "npm-shrinkwrap.json"],
        "Visual Studio": [".sln", ".vbproj", ".csproj", ".vcxproj"],
        ".NET": ["*.csproj", "*.vbproj", "*.fsproj", "web.config", "app.config"],
        "Java": ["pom.xml", "build.gradle", "*.java"],
        "PHP": ["composer.json", "*.php"],
        "React": ["package.json", "src/App.js", "src/index.js"],
        "Vue": ["vue.config.js", "*.vue"],
        "Angular": ["angular.json", "*.component.ts"]
    }
    
    code_extensions = {'.py', '.js', '.ts', '.jsx', '.tsx', '.vue', '.php', '.java', '.cs', '.vb', '.cpp', '.c', '.h'}
    config_extensions = {'.json', '.xml', '.yaml', '.yml', '.config', '.ini', '.conf'}
    doc_extensions = {'.md', '.txt', '.rst', '.doc', '.docx'}
    
    files_analyzed = 0
    
    for root, dirs, files in os.walk(project_path):
        # Saltar directorios comunes que no son relevantes
        dirs[:] = [d for d in dirs if d not in {'.git', '__pycache__', 'node_modules', 'bin', 'obj', '.vs', '.vscode'}]
        
        for file in files:
            if files_analyzed >= max_files:
                break
                
            file_path = os.path.join(root, file)
            rel_path = os.path.relpath(file_path, project_path)
            file_ext = os.path.splitext(file)[1].lower()
            
            project_analysis["statistics"]["total_files"] += 1
            
            # Categorizar archivos
            if file_ext in code_extensions:
                project_analysis["statistics"]["code_files"] += 1
            elif file_ext in config_extensions:
                project_analysis["statistics"]["config_files"] += 1
            elif file_ext in doc_extensions:
                project_analysis["statistics"]["doc_files"] += 1
            
            # Detectar tecnologías
            for tech, indicators in key_indicators.items():
                for indicator in indicators:
                    if indicator in file or file.endswith(indicator.replace('*', '')):
                        if tech not in project_analysis["technologies"]:
                            project_analysis["technologies"].append(tech)
            
            # Archivos clave
            if file in ["README.md", "package.json", "requirements.txt", "setup.py", "Dockerfile", ".gitignore"]:
                key_file_info = {
                    "name": file,
                    "path": rel_path,
                    "type": "key_file"
                }
                
                if include_code and file_ext in supported_extensions:
                    content = await read_document_content(file_path)
                    if content:
                        key_file_info["content"] = content[:1000]  # Limitar contenido
                
                project_analysis["key_files"].append(key_file_info)
            
            files_analyzed += 1
    
    # Determinar tipo de proyecto principal
    if "Visual Studio" in project_analysis["technologies"] or ".NET" in project_analysis["technologies"]:
        project_analysis["project_type"] = "Visual Studio/.NET"
    elif "Python" in project_analysis["technologies"]:
        project_analysis["project_type"] = "Python"
    elif "Node.js" in project_analysis["technologies"]:
        project_analysis["project_type"] = "Node.js/JavaScript"
    elif project_analysis["technologies"]:
        project_analysis["project_type"] = project_analysis["technologies"][0]
    
    return project_analysis


async def scan_and_read_documents(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Escanea un directorio (y sus subdirectorios) y lee el contenido de los documentos compatibles.
    Devuelve una lista de documentos encontrados con su contenido textual.

    Args:
        args (Dict[str, Any]):
            - rootDirectory (str): La ruta del directorio raíz a escanear (e.g., "C:\\", "C:\\Users\\TuUsuario\\Documents").
                                    Soporta alias comunes como "Documents", "Desktop", "Downloads".
            - recursive (bool, opcional): Si busca en subdirectorios (por defecto: False)
            - nameFilter (str, opcional): Parte del nombre del archivo a buscar
            - maxResults (int, opcional): Límite de documentos devueltos (por defecto 10).
    Returns:
        Dict[str, Any]: {
            "documents": [
                { "path": "ruta/al/documento.pdf", "content": "Contenido del texto.", "filename": "documento.pdf", "extension": ".pdf" },
                ...
            ],
            "message": str
        }
    """
    aliases = {
        "documentos": Path.home() / "Documents",
        "documents": Path.home() / "Documents",
        "escritorio": Path.home() / "Desktop",
        "desktop": Path.home() / "Desktop",
        "descargas": Path.home() / "Downloads",
        "downloads": Path.home() / "Downloads",
    }

    root_directory_str = args.get("rootDirectory", "data")
    recursive = args.get("recursive", False)
    name_filter = args.get("nameFilter", "").lower()
    max_results = args.get("maxResults", 10)

    # Resuelve la ruta base, usando alias si es necesario
    base_dir_path = aliases.get(root_directory_str.lower(), Path(os.path.expanduser(root_directory_str))).resolve()

    if not base_dir_path.exists():
        return {"documents": [], "message": f"Error: El directorio raíz '{base_dir_path}' no existe."}
    if not base_dir_path.is_dir():
        return {"documents": [], "message": f"Error: La ruta '{base_dir_path}' no es un directorio."}

    all_documents_content = []
    supported_extensions = {'.txt', '.pdf', '.docx', '.csv', '.xlsx'}

    system_dirs_to_skip = {'System Volume Information', '$Recycle.Bin', 'Windows', 
                           'Program Files', 'Program Files (x86)', '$WinREAgent', 
                           'AppData', 'ProgramData', 'Recovery'}

    # Use os.walk for recursive search
    for dirpath, dirnames, filenames in os.walk(base_dir_path):
        # Modify dirnames in place to skip system directories and limit recursion if not recursive
        dirnames[:] = [d for d in dirnames if d not in system_dirs_to_skip]
        if not recursive:
            dirnames[:] = [] # Stop recursion

        try:
            dirpath_str = str(dirpath)
            # Skip system paths even if they weren't in dirnames
            if any(sys_dir in dirpath_str for sys_dir in ['\\Windows\\', '\\Program Files\\', '\\Program Files (x86)\\', '\\$Recycle.Bin\\']):
                continue

            for filename in filenames:
                if len(all_documents_content) >= max_results:
                    return {"documents": all_documents_content, 
                            "message": f"Se leyeron {len(all_documents_content)} documentos. Límite de {max_results} alcanzado. Escaneo de '{base_dir_path}' completado."}

                if name_filter and name_filter not in filename.lower():
                    continue

                file_path = os.path.join(dirpath_str, filename)
                file_extension = os.path.splitext(file_path)[1].lower()

                if file_extension in supported_extensions:
                    content = await read_document_content(file_path)
                    if content:
                        all_documents_content.append({
                            "path": file_path,
                            "content": content,
                            "filename": filename,
                            "extension": file_extension
                        })
        except PermissionError:
            print(f"Advertencia: Permiso denegado para acceder a: {dirpath}. Saltando este directorio y sus subdirectorios.")
            dirnames[:] = []
        except Exception as e:
            print(f"Error inesperado al procesar directorio {dirpath}: {e}")
            
        if not recursive:
            break

    return {
        "documents": all_documents_content,
        "message": f"Escaneo de '{base_dir_path}' completado. Se leyeron {len(all_documents_content)} documentos compatibles."
    }


    
# En src/tools.py

# ... (tus funciones existentes de tools.py) ...

async def open_file_location(args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Abre el explorador de archivos del sistema operativo en la ubicación de un archivo dado
    y, si es posible, lo selecciona. Esta herramienta es útil para que el usuario pueda
    encontrar y abrir el archivo manualmente sin necesidad de copiar la ruta.

    Args:
        args (Dict[str, Any]): Un diccionario con la clave:
            - file_path (str): La ruta completa del archivo que se desea abrir en el explorador.

    Returns:
        Dict[str, Any]: Un diccionario con el estado ("success" o "error") y un mensaje.
    """
    file_path = args.get("file_path")

    if not file_path:
        return {"status": "error", "message": "El 'file_path' es un parámetro requerido."}

    # Normalizar la ruta para asegurar la compatibilidad con diferentes sistemas operativos
    file_path = os.path.abspath(file_path)

    if not os.path.exists(file_path):
        return {"status": "error", "message": f"El archivo o directorio no existe en la ruta: {file_path}"}

    try:
        if sys.platform == "win32":
            # Windows: Abre el explorador y selecciona el archivo
            # El '/select,' es crucial para seleccionar el archivo en la carpeta.
            # Cambiar 'check=True' a 'check=False' para manejar el comportamiento de explorer.exe
            await asyncio.to_thread( # Usar asyncio.to_thread para no bloquear el bucle de eventos
                subprocess.run,
                f'explorer /select,"{file_path}"',
                shell=True,
                check=False # <--- ¡CAMBIO AQUÍ!
            )
        elif sys.platform == "darwin":
            # macOS: Abre Finder y selecciona el archivo
            # '-R' revela el archivo en Finder
            await asyncio.to_thread( # Usar asyncio.to_thread
                subprocess.run,
                ['open', '-R', file_path],
                check=True
            )
        else:
            # Linux: Intenta abrir el directorio que contiene el archivo.
            directory = os.path.dirname(file_path)
            if not directory: # Si el archivo está en el directorio actual, dirname puede devolver cadena vacía
                directory = "." # Usar el directorio actual
            await asyncio.to_thread( # Usar asyncio.to_thread
                subprocess.run,
                ['xdg-open', directory],
                check=True
            )
            # Nota para Linux: La selección directa del archivo dentro del explorador puede requerir
            # comandos específicos del entorno de escritorio (nautilus --select, dolphin --select).
            # xdg-open es más universal pero su comportamiento varía.

        return {"status": "success", "message": f"Se abrió el explorador de archivos en la ubicación de: {file_path}"}
    except subprocess.CalledProcessError as e:
        # Este bloque solo se alcanzará si check=True y hay un error real (no un falso positivo de explorer.exe)
        return {"status": "error", "message": f"Error al ejecutar el comando del sistema operativo para abrir el explorador: {e}. Comando: {e.cmd}"}
    except FileNotFoundError:
        return {"status": "error", "message": "El comando del sistema operativo necesario no fue encontrado (ej. 'explorer' en Windows o 'open' en macOS)."}
    except Exception as e:
        return {"status": "error", "message": f"Ocurrió un error inesperado al intentar abrir la ubicación del archivo: {e}"}

