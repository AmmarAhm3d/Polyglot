import os
import sys
import json
import time
import redis
from worker.celery_app import celery_app
from core_shared.constants import RESULT_CHANNEL_PREFIX
from core_shared.schemas import AgentTaskRequest, AgentTaskResult

sys.path.append("/libs")

redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    decode_responses=True,
)


@celery_app.task(name="worker.tasks.run_agent")
def run_agent(payload: dict):
    request = AgentTaskRequest(**payload)
    channel = f"{RESULT_CHANNEL_PREFIX}:{request.job_id}"

    def publish(status: str, output: dict | None = None, error: str | None = None):
        message = AgentTaskResult(job_id=request.job_id, status=status, output=output, error=error)
        redis_client.publish(channel, message.model_dump_json())

    publish("RUNNING", {"message": "agent started"})
    try:
        for step in range(3):
            time.sleep(1)
            publish("RUNNING", {"chunk": f"partial-{step}"})
        publish("COMPLETED", {"result": "success"})
    except Exception as exc:  # pragma: no cover - placeholder error path
        publish("FAILED", error=str(exc))
        raise
