# Backend - Decision Assistant MVP

## Estructura
- `app/main.py`: inicializa FastAPI y registra routers.
- `app/database.py`: conexión SQLAlchemy y sesión.
- `app/models.py`: modelos base del MVP (usuarios, negocios, decisiones, etc.).
- `app/schemas.py`: contratos de entrada/salida.
- `app/crud.py`: helpers para operaciones básicas.
- `app/routers/`: endpoints de auth, chat y decisiones.
- `app/services/decision_engine.py`: reglas simples para decisiones.
- `app/services/llm.py`: formatea la respuesta del agente.
- `app/core/config.py`: configuración del entorno.
- `app/connectors/`: conectores por canal (WhatsApp, Gmail, Google Drive, etc.).

## Correr en local
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Por defecto usa SQLite (`dev.db`). Para Postgres, setear `DATABASE_URL`.

## Notas
- El registro requiere teléfono (email opcional).
- Los modelos usan UUID en string para compatibilidad con SQLite.
- La memoria diaria y hechos del negocio quedan en tablas dedicadas.