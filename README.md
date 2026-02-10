# MVP Asistente Operativo de Decisiones

Proyecto base para un asistente de priorización operativa estilo chat, dirigido a pequeños negocios en Argentina.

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

Variables de entorno (ver `.env.example`):
- `DATABASE_URL` — URL de conexión a la base de datos (por defecto SQLite `dev.db`).
- `JWT_SECRET_KEY` — Clave secreta para tokens JWT.
- `ENVIRONMENT` — `development`, `staging` o `production`.
- `CORS_ORIGINS` — Orígenes permitidos separados por coma.

## Frontend
```bash
cd frontend
npm install
npm run dev
```

Variables opcionales:
- `VITE_API_BASE` (por defecto `http://localhost:8000`).

## Docker (recomendado)
```bash
docker compose up --build
```

Esto levanta backend, frontend, PostgreSQL y Redis automáticamente.

## Migraciones de base de datos
```bash
cd backend
# Generar una nueva migración
alembic revision --autogenerate -m "descripcion del cambio"
# Aplicar migraciones
alembic upgrade head
```

## Conexión
1. Levantá el backend en `http://localhost:8000`.
2. Levantá el frontend en `http://localhost:5173`.
3. Si el backend está en otra URL, definí `VITE_API_BASE`.

## Notas
- El registro usa email como identificador principal, con verificación por email y teléfono.
- El motor de decisión aplica reglas simples con un catálogo de 79 decisiones.
- El chat guarda mensajes y decisiones en la base local.
- Guardia regulatoria para derivar temas de AFIP, legales e inversiones.
