from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "isp_erp",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Africa/Nairobi",
    enable_utc=True,
)

# Schedule scrapers to run every 12 hours
celery_app.conf.beat_schedule = {
    'scrape-all-suppliers-every-12-hours': {
        'task': 'app.workers.scraper_tasks.scrape_all_suppliers_task',
        'schedule': crontab(hour='*/12'),  # Every 12 hours
    },
    # Scrape suppliers every 12 hours
    'scrape-all-suppliers': {
        'task': 'app.workers.scraper_tasks.scrape_all_suppliers_task',
        'schedule': crontab(hour='*/12'),
    },
    # Calculate KPIs daily at 11 PM
    'calculate-kpis-daily': {
        'task': 'app.workers.kpi_tasks.calculate_all_technician_kpis',
        'schedule': crontab(hour=23, minute=0),
    },
    # Detect variances daily at midnight
    'detect-variances-daily': {
        'task': 'app.workers.kpi_tasks.detect_all_pending_variances',
        'schedule': crontab(hour=0, minute=0),
    },
}

