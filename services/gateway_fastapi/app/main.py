import os
import sys
import json
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException
from jose import jwt, JWTError
from celery import Celery
import redis
from prometheus_fastapi_instrumentator import Instrumentator
sys.path.append("/libs")
from core_shared.schemas import AgentTaskRequest, AgentTaskResult
from core_shared.constants import TASK_QUEUE_NAME, RESULT_CHANNEL_PREFIX

app = FastAPI(title="Polyglot AI-Ops Gateway")

celery_app = Celery(
    "gateway",
    broker=f"redis://{os.getenv('REDIS_HOST', 'redis')}:{os.getenv('REDIS_PORT', '6379')}/0",
)

redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    decode_responses=True,
)

JWT_SIGNING_KEY = os.getenv("JWT_SIGNING_KEY", "dev-signing-key")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")


Instrumentator().instrument(app).expose(app)


def verify_jwt(token: str):
    try:
        return jwt.decode(token, JWT_SIGNING_KEY, algorithms=[JWT_ALGORITHM])
    except JWTError as exc:  # pragma: no cover - minimal auth check
        raise HTTPException(status_code=401, detail="Invalid token") from exc


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/tasks")
def enqueue_task(request: AgentTaskRequest, token: str = Depends(verify_jwt)):
    task_payload = request.model_dump()
    celery_app.send_task("worker.tasks.run_agent", args=[task_payload], queue=TASK_QUEUE_NAME)
    return {"queued": True, "job_id": request.job_id}


@app.websocket("/ws/agents/{job_id}")
async def stream_results(websocket: WebSocket, job_id: str):
    await websocket.accept()
    channel = f"{RESULT_CHANNEL_PREFIX}:{job_id}"
    pubsub = redis_client.pubsub()
    pubsub.subscribe(channel)
    try:
        while True:
            message = pubsub.get_message()
            if message and message.get("type") == "message":
                data = json.loads(message.get("data"))
                await websocket.send_json(data)
            await asyncio.sleep(0.1)
    except WebSocketDisconnect:
        pubsub.close()
    finally:
        pubsub.close()
