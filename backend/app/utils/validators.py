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
    Valida y normaliza teléfono argentino (celular o fijo).

    Formatos aceptados (ejemplos):
    - Celular AMBA: 1112345678, 91112345678, 5491112345678
    - Celular provincia 3 dígitos: 3511234567, 93511234567 (Córdoba)
    - Celular provincia 4 dígitos: 3572123456, 93572123456 (San Francisco)
    - Con espacios/guiones: 11 1234-5678, 351-123-4567, 3572 123456
    - Formato internacional: +5491112345678, +543511234567

    Códigos de área Argentina:
    - 2 dígitos: 11 (AMBA)
    - 3 dígitos: 220-299, 341-388 (ciudades grandes)
    - 4 dígitos: 2xxx, 3xxx (ciudades medianas/pequeñas)

    Args:
        telefono: Teléfono a validar

    Returns:
        Tupla (es_válido, mensaje_error, telefono_normalizado)
    """
    if not telefono:
        return False, "Teléfono requerido", ""

    # Remover espacios, guiones, paréntesis
    telefono_limpio = re.sub(r'[\s\-\(\)]', '', telefono)

    # Validar que solo contenga dígitos y opcionalmente +
    if not re.match(r'^\+?[0-9]+$', telefono_limpio):
        return False, "Debe contener solo números", ""

    # Remover el prefijo +54 o 54 si existe
    if telefono_limpio.startswith('+54'):
        telefono_limpio = telefono_limpio[3:]
    elif telefono_limpio.startswith('54'):
        telefono_limpio = telefono_limpio[2:]

    # Remover el 9 de celular si existe al inicio
    tiene_9_celular = False
    if telefono_limpio.startswith('9') and len(telefono_limpio) >= 10:
        telefono_limpio = telefono_limpio[1:]
        tiene_9_celular = True

    # Validar longitud total (debe ser 10 dígitos: código área + número)
    if len(telefono_limpio) < 10:
        return False, "Número incompleto (mínimo 10 dígitos)", ""
    if len(telefono_limpio) > 10:
        return False, "Número demasiado largo (máximo 10 dígitos sin código país)", ""

    # Detectar código de área según los primeros dígitos
    if telefono_limpio.startswith('11'):
        # AMBA - código de área 11 (2 dígitos) + número de 8 dígitos
        codigo_area = telefono_limpio[:2]
        numero = telefono_limpio[2:]
        if len(numero) != 8:
            return False, "Número de AMBA debe tener 8 dígitos después del 11", ""
    elif telefono_limpio[0] in ['2', '3']:
        # Detectar si es código de 3 o 4 dígitos
        # Código de 3 dígitos: 2XX o 3XX donde el tercer dígito está en ciertos rangos
        primer_digito = telefono_limpio[0]
        segundo_digito = int(telefono_limpio[1]) if len(telefono_limpio) > 1 else 0

        # Códigos de área de 3 dígitos más comunes
        if primer_digito == '2' and segundo_digito >= 2:  # 220-299
            codigo_area = telefono_limpio[:3]
            numero = telefono_limpio[3:]
            if len(numero) != 7:
                return False, "Número con código de 3 dígitos debe tener 7 dígitos", ""
        elif primer_digito == '3' and 4 <= segundo_digito <= 8:  # 341-388
            codigo_area = telefono_limpio[:3]
            numero = telefono_limpio[3:]
            if len(numero) != 7:
                return False, "Número con código de 3 dígitos debe tener 7 dígitos", ""
        else:
            # Código de área de 4 dígitos
            codigo_area = telefono_limpio[:4]
            numero = telefono_limpio[4:]
            if len(numero) != 6:
                return False, "Número con código de 4 dígitos debe tener 6 dígitos", ""
    else:
        return False, "Código de área inválido (debe comenzar con 11, 2 o 3)", ""

    # Normalizar a formato internacional +54 9 (código) (número)
    # Para celulares argentinos, siempre incluimos el 9
    normalizado = f"+549{codigo_area}{numero}"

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
