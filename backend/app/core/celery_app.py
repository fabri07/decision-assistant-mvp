"""
Celery Application Configuration.
Task queue for heavy ETL operations: OCR, PDF parsing, audio transcription.
"""
import os
from celery import Celery

# Redis URL desde env o default local
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "automation",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery_app.conf.update(
    # Serialización
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    
    # Timeouts
    task_soft_time_limit=300,  # 5 min soft limit
    task_time_limit=600,       # 10 min hard limit
    
    # Retry
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    
    # Concurrency (ajustar según server)
    worker_concurrency=4,
    worker_prefetch_multiplier=1,
    
    # Rate limits por default
    task_default_rate_limit="10/m",
    
    # Result expiry
    result_expires=3600,  # 1 hora
    
    # Queues
    task_routes={
        "app.tasks.etl.*": {"queue": "etl"},
        "app.tasks.ml.*": {"queue": "ml"},
        "app.tasks.notifications.*": {"queue": "notifications"},
    },
)

# Auto-discover tasks
celery_app.autodiscover_tasks(["app.tasks"])
