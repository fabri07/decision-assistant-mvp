"""
Validadores para email, contraseña y teléfono argentino.
"""
import re
import secrets
from typing import Tuple


def validar_email(email: str) -> Tuple[bool, str]:
    """
    Valida formato de email con detección de typos comunes.
    
    Args:
        email: Email a validar
        
    Returns:
        Tupla (es_válido, mensaje_error)
    """
    if not email or len(email) < 5:
        return False, "Email demasiado corto"
    
    # Regex para email
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "Formato de email inválido"
    
    # Detectar typos comunes en dominios
    dominio = email.split('@')[1].lower()
    typos = {
        'gmial.com': 'gmail.com',
        'gmai.com': 'gmail.com',
        'gmail.co': 'gmail.com',
        'gamil.com': 'gmail.com',
        'hotmial.com': 'hotmail.com',
        'hotmai.com': 'hotmail.com',
        'hotmal.com': 'hotmail.com',
        'outlok.com': 'outlook.com',
        'outloo.com': 'outlook.com',
        'yaho.com': 'yahoo.com',
        'yahooo.com': 'yahoo.com',
    }
    
    if dominio in typos:
        correcto = f"{email.split('@')[0]}@{typos[dominio]}"
        return False, f"¿Quisiste decir {correcto}?"
    
    return True, ""


def validar_password(password: str) -> Tuple[bool, str]:
    """
    Valida fortaleza de contraseña.
    
    Args:
        password: Contraseña a validar
        
    Returns:
        Tupla (es_válido, mensaje_error)
    """
    if not password or len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres"
    
    # Intentar usar zxcvbn si está disponible
    try:
        from zxcvbn import zxcvbn
        resultado = zxcvbn(password)
        
        # Score: 0-4 (0=muy débil, 4=muy fuerte)
        # Exigimos score >= 2 (aceptable)
        if resultado['score'] < 2:
            sugerencias = resultado.get('feedback', {}).get('suggestions', [])
            mensaje = "Contraseña débil. "
            if sugerencias:
                mensaje += sugerencias[0]
            else:
                mensaje += "Usá mayúsculas, minúsculas, números y símbolos."
            return False, mensaje
    except ImportError:
        # Si no está zxcvbn, validaciones básicas
        pass
    
    # Verificaciones obligatorias
    if not re.search(r'[A-Z]', password):
        return False, "Debe contener al menos una mayúscula"
    if not re.search(r'[a-z]', password):
        return False, "Debe contener al menos una minúscula"
    if not re.search(r'[0-9]', password):
        return False, "Debe contener al menos un número"
    
    return True, ""


def validar_telefono_argentina(telefono: str) -> Tuple[bool, str, str]:
    """
    Valida y normaliza teléfono argentino.
    
    Formatos aceptados:
    - 1112345678 -> +5491112345678
    - 91112345678 -> +5491112345678
    - 5491112345678 -> +5491112345678
    - +5491112345678 -> +5491112345678
    
    Args:
        telefono: Teléfono a validar
        
    Returns:
        Tupla (es_válido, mensaje_error, telefono_normalizado)
    """
    if not telefono:
        return False, "Teléfono requerido", ""
    
    # Remover espacios, guiones, paréntesis
    telefono_limpio = re.sub(r'[\s\-\(\)]', '', telefono)
    
    # Normalizar a formato internacional
    if telefono_limpio.startswith('+549'):
        normalizado = telefono_limpio
    elif telefono_limpio.startswith('549'):
        normalizado = '+' + telefono_limpio
    elif telefono_limpio.startswith('9') and len(telefono_limpio) == 11:
        normalizado = '+54' + telefono_limpio
    elif len(telefono_limpio) == 10:
        # Formato: 1112345678 (sin código de área móvil)
        normalizado = '+549' + telefono_limpio
    else:
        return False, "Formato inválido. Ejemplo: 11 1234-5678", ""
    
    # Validar longitud (debe ser +54 9 XX XXXX-XXXX = 13 dígitos)
    if len(normalizado) != 13:
        return False, "Número incompleto", ""
    
    # Validar que todos sean dígitos (excepto el +)
    if not normalizado[1:].isdigit():
        return False, "Debe contener solo números", ""
    
    return True, "", normalizado


def generar_codigo_verificacion(longitud: int = 6) -> str:
    """
    Genera código numérico aleatorio seguro.
    
    Args:
        longitud: Cantidad de dígitos
        
    Returns:
        Código numérico
    """
    return ''.join([str(secrets.randbelow(10)) for _ in range(longitud)])
