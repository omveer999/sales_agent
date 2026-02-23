"""Campaign background worker — handles asynchronous campaign execution.

This module is a placeholder for future Celery/ARQ integration.
Currently, campaign execution is handled via FastAPI BackgroundTasks
in the outreach router.
"""

# Future: Replace with Celery tasks for multi-worker scaling
# from celery import Celery
# celery_app = Celery("leadforge", broker=settings.REDIS_URL)
