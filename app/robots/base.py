"""
The generic robot contract. Every robot IRIS controls must implement
this interface — the API never talks to a specific robot brand
directly, only ever to "a RobotAdapter." Adding a new robot later means
writing one new adapter class, not touching the API routes.
"""

from abc import ABC, abstractmethod
from pydantic import BaseModel


class RobotStatus(BaseModel):
    robot_id: str
    online: bool
    state: str
    detail: dict = {}


class RobotAdapter(ABC):
    robot_id: str
    display_name: str
    capabilities: list[str]

    @abstractmethod
    async def connect(self) -> bool: ...

    @abstractmethod
    async def status(self) -> RobotStatus: ...

    @abstractmethod
    async def execute(self, action: str, params: dict) -> dict: ...

    def describe(self) -> dict:
        return {"robot_id": self.robot_id, "display_name": self.display_name, "capabilities": self.capabilities}
