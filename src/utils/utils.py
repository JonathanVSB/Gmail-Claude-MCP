import base64

def decode_base64url(data: str) -> str:
    """
    Convierte una cadena en formato Base64URL a una cadena UTF-8.

    En el formato Base64URL devuelto por la API de Gmail o JWT,
    a menudo se omiten los caracteres de relleno "=" (padding).
    Esta función añade automáticamente los "=" faltantes para ajustar
    la longitud de la cadena Base64 original y decodificarla de forma segura.

    Args:
        data (str): La cadena en formato Base64URL con relleno omitido.

    Returns:
        str: La cadena decodificada en UTF-8 (ej. el cuerpo de un correo electrónico).

    Raises:
        UnicodeDecodeError: Si el resultado de la decodificación no es un UTF-8 válido.
        binascii.Error: Si la entrada no es un Base64 válido.
    """
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding).decode("utf-8")