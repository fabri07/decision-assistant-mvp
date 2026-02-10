"""
JSON y XML Parsers - Para integraciones con ERPs y sistemas contables.
"""
import json
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Intentar import de xml
try:
    import xml.etree.ElementTree as ET
    XML_AVAILABLE = True
except ImportError:
    XML_AVAILABLE = False


def parse_json(file_path: Path) -> Dict[str, Any]:
    """
    Parsea archivo JSON.
    Soporta array de objetos o objeto único.
    """
    result = {
        "rows": [],
        "metadata": {},
    }
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        if isinstance(data, list):
            # Array de objetos
            result["rows"] = data
        elif isinstance(data, dict):
            # Objeto único - buscar array interno
            for key, value in data.items():
                if isinstance(value, list) and value and isinstance(value[0], dict):
                    result["rows"] = value
                    result["metadata"]["source_key"] = key
                    break
            
            # Si no hay array, el objeto es un único registro
            if not result["rows"]:
                result["rows"] = [data]
        
        result["metadata"]["count"] = len(result["rows"])
        
    except Exception as e:
        logger.error(f"Error parsing JSON: {e}")
        result["error"] = str(e)
    
    return result


def parse_xml(file_path: Path) -> Dict[str, Any]:
    """
    Parsea archivo XML.
    Convierte elementos a diccionarios.
    """
    result = {
        "rows": [],
        "metadata": {},
    }
    
    if not XML_AVAILABLE:
        result["error"] = "XML parsing not available"
        return result
    
    try:
        tree = ET.parse(str(file_path))
        root = tree.getroot()
        
        result["metadata"]["root_tag"] = root.tag
        
        # Buscar elementos repetidos (probables registros)
        child_tags = [child.tag for child in root]
        from collections import Counter
        tag_counts = Counter(child_tags)
        
        # El tag más común que se repite es probablemente el registro
        if tag_counts:
            most_common_tag = tag_counts.most_common(1)[0][0]
            
            for element in root.findall(f".//{most_common_tag}"):
                row = xml_element_to_dict(element)
                result["rows"].append(row)
        
        result["metadata"]["count"] = len(result["rows"])
        
    except Exception as e:
        logger.error(f"Error parsing XML: {e}")
        result["error"] = str(e)
    
    return result


def xml_element_to_dict(element) -> Dict[str, Any]:
    """
    Convierte un elemento XML a diccionario.
    """
    result = {}
    
    # Atributos
    result.update(element.attrib)
    
    # Texto directo
    if element.text and element.text.strip():
        result["_text"] = element.text.strip()
    
    # Hijos
    for child in element:
        key = child.tag.lower().replace("-", "_").replace(" ", "_")
        
        if child.text and child.text.strip():
            result[key] = child.text.strip()
        elif len(list(child)) > 0:
            # Hijo tiene más hijos
            result[key] = xml_element_to_dict(child)
    
    return result


def detect_data_type_from_structure(rows: List[Dict]) -> str:
    """
    Detecta tipo de dato basado en estructura del JSON/XML.
    """
    if not rows:
        return "unknown"
    
    sample = rows[0]
    keys = set(k.lower() for k in sample.keys())
    
    # Detectar ventas
    if any(k in keys for k in ["venta", "sale", "ticket", "pedido", "order"]):
        return "sale"
    
    # Detectar productos
    if any(k in keys for k in ["producto", "product", "item", "sku", "codigo"]):
        if any(k in keys for k in ["stock", "cantidad", "inventory"]):
            return "product"
    
    # Detectar gastos
    if any(k in keys for k in ["gasto", "expense", "pago", "payment"]):
        return "expense"
    
    # Detectar facturas
    if any(k in keys for k in ["factura", "invoice", "comprobante", "cuit"]):
        return "invoice"
    
    return "unknown"
