from typing import Optional, Any, Literal
from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    username: str
    role: str
    api_key: str


class MeResponse(BaseModel):
    username: str
    role: str
    api_key: str
    robot_access: str
    usage_count: int


class CreateUserRequest(BaseModel):
    username: str
    password: str
    role: Literal["admin", "user"] = "user"
    robot_access: str = ""  # comma-separated robot_ids, or "*" for all


class UserSummary(BaseModel):
    id: int
    username: str
    role: str
    active: bool
    robot_access: str
    created_at: str


class RobotCommandRequest(BaseModel):
    action: str
    params: dict = {}


class RobotCommandResponse(BaseModel):
    robot_id: str
    accepted: bool
    result: Optional[dict] = None
    error: Optional[str] = None


class RobotAskRequest(BaseModel):
    question: str
    robot_id: Optional[str] = None


class RobotAskResponse(BaseModel):
    answer: str
    handled_by: Literal["local_kb", "llm"]
    learned: bool = False


class RobotRegisterRequest(BaseModel):
    robot_id: str
    name: str
    resource_url: Optional[str] = None


class RobotRegisterResponse(BaseModel):
    robot_id: str
    facts_learned: int
    used_resource_url: bool
    facts: dict
