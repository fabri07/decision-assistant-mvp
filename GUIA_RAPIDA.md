# Guía Rápida de Inicio

## Estado Actual ✅

**Frontend:** Corriendo en `http://localhost:5173`  
**Backend:** Corriendo en `http://localhost:8000`

## Cómo Usar la Aplicación

### 1. Acceder a la Aplicación
Abre tu navegador en: **http://localhost:5173**

### 2. Pantalla de Bienvenida
- Verás el título "Asistente Operativo" con efecto de brillo cyan
- Grid animado en el fondo
- Haz clic en el botón **"Empezar"**

### 3. Login/Registro
- Ingresa tu número de teléfono (ej: +54 11 5555 5555)
- Opcionalmente agrega email y nombre
- Haz clic en **"Ingresar"** o **"Crear cuenta"**

### 4. Chat Operativo
- Escribe tu consulta en el campo de entrada
- El sistema te responderá con sugerencias
- Si hay decisiones Tipo B, verás tarjetas con prioridades:
  - **Prioridad 1** (rojo): Acción más urgente
  - **Prioridad 2** (amarillo): Alternativa importante
- Haz clic en los botones para ejecutar las acciones

## Comandos para Iniciar los Servidores

### Frontend (ya corriendo)
```powershell
cd frontend
npm run dev
```

### Backend (ya corriendo)
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Solución de Problemas

### "Failed to fetch"
- ✅ **Solucionado:** El backend ya está corriendo
- Verifica que ambos servidores estén activos

### Backend no inicia
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend no inicia
```powershell
cd frontend
npm install
npm run dev
```

## Características de la Interfaz

### Diseño Tron Legacy
- ✨ Fondo oscuro con tonos negros y azules
- 💎 Acentos en cyan eléctrico (#00d4ff)
- 🌟 Efectos de brillo neon en elementos interactivos
- 🎨 Animaciones suaves y profesionales

### Componentes Principales
- **Botones:** Varios estilos con efectos de brillo
- **Inputs:** Labels flotantes con glow cyan al enfocar
- **Mensajes:** Burbujas diferenciadas (usuario vs agente)
- **Tarjetas de Decisión:** Codificadas por color según prioridad
- **Badge de Prioridad:** Indicador del sistema actual

## Próximos Pasos

1. **Prueba el flujo completo:** Registro → Chat → Decisión
2. **Personaliza colores:** Edita `tailwind.config.js` si necesitas ajustes
3. **Agrega más reglas:** Modifica el backend para más tipos de decisiones
4. **Deploy:** Cuando estés listo, prepara para producción

## Contacto y Soporte

Si encuentras algún problema:
1. Verifica que ambos servidores estén corriendo
2. Revisa la consola del navegador (F12) para errores
3. Revisa los logs del backend en la terminal

¡Disfruta tu Asistente Operativo! 🚀
