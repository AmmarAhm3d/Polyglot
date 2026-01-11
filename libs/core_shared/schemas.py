from pydantic import BaseModel
from typing import Any, Dict


class AgentTaskRequest(BaseModel):
    job_id: str
    agent_id: str
    payload: Dict[str, Any]
    user_id: str
    trace_id: str | None = None


class AgentTaskResult(BaseModel):
    job_id: str
    status: str
    output: Dict[str, Any] | None = None
    error: str | None = None
