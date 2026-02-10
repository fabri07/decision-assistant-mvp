<<<<<<< HEAD
# project
helper
# MVP Asistente Operativo de Decisiones

Proyecto base para un asistente de priorización operativa estilo chat.

## Estructura
- `backend/`: API FastAPI + SQLAlchemy.
- `frontend/`: React + TailwindCSS.

## Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Variables opcionales:
- `DATABASE_URL` (por defecto SQLite `dev.db`).

## Frontend
```bash
cd frontend
npm install
npm run dev
```

Variables opcionales:
- `VITE_API_BASE` (por defecto `http://localhost:8000`).

## Conexión
1. Levantá el backend en `http://localhost:8000`.
2. Levantá el frontend en `http://localhost:5173`.
3. Si el backend está en otra URL, definí `VITE_API_BASE`.

## Notas
- El registro usa teléfono como identificador principal.
- El motor de decisión aplica reglas simples, sin IA.
- El chat guarda mensajes y decisiones en la base local.
=======
# decision-assistant-mvp
>>>>>>> 8ab3e8821626c971500fb9d362a88ce95767cb17
