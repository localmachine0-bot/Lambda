from typing import Optional

from pydantic import BaseModel


class TaskCreate(BaseModel):
    task_id: str
    description: str


class SessionInfo(BaseModel):
    session_id: str
    status: str
    current_round: int
    last_updated: Optional[str] = None


class RoundSummary(BaseModel):
    round_number: int
    actor_output: Optional[str] = None
    critic_feedback: Optional[str] = None
    status: str


class LogEntry(BaseModel):
    timestamp: str
    level: str
    message: str
