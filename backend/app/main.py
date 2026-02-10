from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.database import Base, engine
from app.routers import auth, chat, decisions, catalog, economic, nlp_feedback
from app.routers import upload, feedback, ml, webhooks

settings = get_settings()

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core routers
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(decisions.router)
app.include_router(catalog.router)
app.include_router(economic.router)
app.include_router(nlp_feedback.router)

# ETL & Automation routers
app.include_router(upload.router)
app.include_router(feedback.router)
app.include_router(ml.router)
app.include_router(webhooks.router)


@app.get("/")
def read_root():
    return {"status": "ok", "app": settings.app_name}