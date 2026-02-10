"""
Datos de entrenamiento para el clasificador de intenciones.
Expresiones en español argentino para el Asistente Operativo.
"""

# Datos de entrenamiento: (texto, {categoría: score})
# Score 1.0 = categoría positiva, 0.0 = categoría negativa

CATEGORIES = [
    "caja", "stock", "precios", "operacion", "ventas", "costos",
    "integraciones", "atencion", "marketing", "logistica", "procesos", "informacion"
]


def make_cats(positive_category: str) -> dict:
    """Crea diccionario de categorías con una positiva."""
    return {cat: 1.0 if cat == positive_category else 0.0 for cat in CATEGORIES}


TRAINING_DATA = [
    # ========== CAJA (prioridad 1 - supervivencia) ==========
    ("ando corto de plata", make_cats("caja")),
    ("no me alcanza la guita", make_cats("caja")),
    ("tengo poca caja", make_cats("caja")),
    ("necesito efectivo urgente", make_cats("caja")),
    ("no llego a fin de mes", make_cats("caja")),
    ("estoy ajustado con los pagos", make_cats("caja")),
    ("me falta plata para pagar", make_cats("caja")),
    ("cómo hago para estirar la caja", make_cats("caja")),
    ("cuánta plata tengo disponible", make_cats("caja")),
    ("puedo pagar el alquiler", make_cats("caja")),
    ("me están apretando las deudas", make_cats("caja")),
    ("tengo que hacer un retiro", make_cats("caja")),
    ("cuánto me queda en caja", make_cats("caja")),
    ("no sé si me da la plata", make_cats("caja")),
    ("me prestás guita", make_cats("caja")),
    ("necesito un crédito", make_cats("caja")),
    ("los gastos me comen", make_cats("caja")),
    ("vendí pero no tengo efectivo", make_cats("caja")),
    
    # ========== STOCK (prioridad 2 - continuidad) ==========
    ("me queda poca mercadería", make_cats("stock")),
    ("tengo que reponer productos", make_cats("stock")),
    ("se me está acabando el stock", make_cats("stock")),
    ("qué productos me faltan", make_cats("stock")),
    ("cuándo repongo mercadería", make_cats("stock")),
    ("tengo productos vencidos", make_cats("stock")),
    ("hay cosas que no se venden", make_cats("stock")),
    ("el stock está parado", make_cats("stock")),
    ("tengo que llamar al proveedor", make_cats("stock")),
    ("cuánto stock tengo", make_cats("stock")),
    ("me quedé sin producto", make_cats("stock")),
    ("necesito hacer inventario", make_cats("stock")),
    ("hay mercadería vieja", make_cats("stock")),
    ("qué compro primero", make_cats("stock")),
    ("el proveedor me quiere cobrar más", make_cats("stock")),
    
    # ========== PRECIOS (prioridad 2-3 - margen) ==========
    ("tengo que subir los precios", make_cats("precios")),
    ("el margen está muy bajo", make_cats("precios")),
    ("los costos me comieron el margen", make_cats("precios")),
    ("cuánto tengo que cobrar", make_cats("precios")),
    ("la competencia vende más barato", make_cats("precios")),
    ("no sé si está bien el precio", make_cats("precios")),
    ("tengo que remarcar", make_cats("precios")),
    ("actualizo los precios", make_cats("precios")),
    ("estoy vendiendo sin ganar", make_cats("precios")),
    ("el costo subió mucho", make_cats("precios")),
    ("cómo calculo el precio", make_cats("precios")),
    ("puedo bajar un poco el precio", make_cats("precios")),
    
    # ========== OPERACIÓN (prioridad 2-3) ==========
    ("cómo organizo los turnos", make_cats("operacion")),
    ("el empleado no vino", make_cats("operacion")),
    ("tengo problemas con el personal", make_cats("operacion")),
    ("a qué hora abro el negocio", make_cats("operacion")),
    ("cuándo cierro", make_cats("operacion")),
    ("no doy abasto en hora pico", make_cats("operacion")),
    ("necesito más gente", make_cats("operacion")),
    ("el local está desordenado", make_cats("operacion")),
    ("quién abre mañana", make_cats("operacion")),
    ("cómo distribuyo las tareas", make_cats("operacion")),
    ("el equipo no rinde", make_cats("operacion")),
    
    # ========== VENTAS (prioridad 3-4) ==========
    ("cómo vendo más", make_cats("ventas")),
    ("las ventas están flojas", make_cats("ventas")),
    ("quiero facturar más", make_cats("ventas")),
    ("cómo aumento el ticket promedio", make_cats("ventas")),
    ("los clientes no compran", make_cats("ventas")),
    ("necesito más clientes", make_cats("ventas")),
    ("cómo mejoro las ventas", make_cats("ventas")),
    ("la gente no entra al local", make_cats("ventas")),
    ("se vendió poco hoy", make_cats("ventas")),
    ("qué puedo hacer para vender", make_cats("ventas")),
    ("cómo recupero clientes", make_cats("ventas")),
    
    # ========== COSTOS (prioridad 3-4) ==========
    ("la luz está muy cara", make_cats("costos")),
    ("el alquiler me mata", make_cats("costos")),
    ("los servicios subieron mucho", make_cats("costos")),
    ("tengo que bajar los gastos", make_cats("costos")),
    ("cómo ahorro en costos", make_cats("costos")),
    ("el internet es carísimo", make_cats("costos")),
    ("gasto mucho en agua", make_cats("costos")),
    ("los impuestos me comen", make_cats("costos")),
    ("cuánto gasto por mes", make_cats("costos")),
    ("tengo que reducir gastos fijos", make_cats("costos")),
    
    # ========== INTEGRACIONES ==========
    ("quiero conectar whatsapp", make_cats("integraciones")),
    ("cómo integro mercadolibre", make_cats("integraciones")),
    ("necesito un sistema de cobro", make_cats("integraciones")),
    ("quiero automatizar el pos", make_cats("integraciones")),
    ("conectar con google sheets", make_cats("integraciones")),
    ("integrar el correo", make_cats("integraciones")),
    ("quiero sincronizar con drive", make_cats("integraciones")),
    ("monitorear proveedores web", make_cats("integraciones")),
    ("conectar la caja con el sistema", make_cats("integraciones")),
    
    # ========== ATENCIÓN AL CLIENTE ==========
    ("cómo mejoro la atención", make_cats("atencion")),
    ("los clientes se quejan", make_cats("atencion")),
    ("necesito responder más rápido", make_cats("atencion")),
    ("quiero plantillas de mensaje", make_cats("atencion")),
    ("cómo hago las faq", make_cats("atencion")),
    ("mejorar el chat con clientes", make_cats("atencion")),
    ("autorespuesta para mensajes", make_cats("atencion")),
    ("el cliente está enojado", make_cats("atencion")),
    
    # ========== MARKETING ==========
    ("quiero hacer una promo", make_cats("marketing")),
    ("necesito publicidad", make_cats("marketing")),
    ("cómo publico en instagram", make_cats("marketing")),
    ("hacer un cartel promocional", make_cats("marketing")),
    ("armar un combo", make_cats("marketing")),
    ("las reseñas están mal", make_cats("marketing")),
    ("quiero más visibilidad", make_cats("marketing")),
    ("promocionar en redes", make_cats("marketing")),
    
    # ========== LOGÍSTICA ==========
    ("cómo organizo los envíos", make_cats("logistica")),
    ("el delivery tarda mucho", make_cats("logistica")),
    ("problemas con entrega", make_cats("logistica")),
    ("definir zonas de entrega", make_cats("logistica")),
    ("optimizar rutas", make_cats("logistica")),
    ("empaquetado de productos", make_cats("logistica")),
    
    # ========== PROCESOS ==========
    ("necesito un procedimiento", make_cats("procesos")),
    ("quiero un paso a paso", make_cats("procesos")),
    ("armar un checklist", make_cats("procesos")),
    ("documentar el proceso", make_cats("procesos")),
    ("crear un sop", make_cats("procesos")),
    
    # ========== INFORMACIÓN ECONÓMICA ==========
    ("cuál es la inflación", make_cats("informacion")),
    ("a cuánto está el dólar", make_cats("informacion")),
    ("cómo viene la economía", make_cats("informacion")),
    ("dato económico actual", make_cats("informacion")),
    ("tasa de interés hoy", make_cats("informacion")),
    ("cuánto subió el dólar", make_cats("informacion")),
]

# Para evaluación del modelo
EVAL_DATA = [
    ("me queda poca plata en caja", make_cats("caja")),
    ("hay productos sin vender hace tiempo", make_cats("stock")),
    ("tengo que actualizar los precios", make_cats("precios")),
    ("organizar el horario del local", make_cats("operacion")),
    ("quiero vender más este mes", make_cats("ventas")),
]
