import os
import sys
from celery import Celery

sys.path.append("/libs")

celery_app = Celery(
    "worker",
    broker=f"redis://{os.getenv('REDIS_HOST', 'redis')}:{os.getenv('REDIS_PORT', '6379')}/0",
    backend=f"redis://{os.getenv('REDIS_HOST', 'redis')}:{os.getenv('REDIS_PORT', '6379')}/1",
)

celery_app.conf.task_routes = {"worker.tasks.run_agent": {"queue": os.getenv("TASK_QUEUE", "agent_runs")}}
