"""
MELFA RV-4FRL adapter, controlled via Path D (CC-Link IE Field Basic).
Defaults to simulate mode until CFE8 / Path D networking is confirmed
working outside this API — flip `simulate = False` only then, and fill
in `_send_real_command()`.
"""

import asyncio
from app.robots.base import RobotAdapter, RobotStatus
from app.core.config import settings


class MelfaRV4FRLAdapter(RobotAdapter):
    robot_id = "melfa_rv4frl"
    display_name = "MELFA RV-4FRL Arm"
    capabilities = ["move", "grip", "release", "home", "status"]

    def __init__(self):
        self.simulate = True
        self.connected = False
        self.fx5u_ip = settings.fx5u_ip
        self.robot_ip = settings.robot_ip
        self._last_state = "unknown"

    async def connect(self) -> bool:
        if self.simulate:
            self.connected = True
            self._last_state = "idle"
            return True
        raise NotImplementedError("Real hardware connection not yet wired in.")

    async def status(self) -> RobotStatus:
        if not self.connected:
            await self.connect()
        return RobotStatus(
            robot_id=self.robot_id,
            online=self.connected,
            state=self._last_state,
            detail={"mode": "simulate" if self.simulate else "live", "fx5u_ip": self.fx5u_ip, "robot_ip": self.robot_ip},
        )

    async def execute(self, action: str, params: dict) -> dict:
        if action not in self.capabilities:
            raise ValueError(f"Unsupported action '{action}' for {self.robot_id}")

        if self.simulate:
            await asyncio.sleep(0.1)
            self._last_state = {
                "move": "moving", "grip": "gripping", "release": "releasing", "home": "homed", "status": self._last_state,
            }.get(action, self._last_state)
            return {"simulated": True, "action": action, "params": params,
                    "message": f"(simulated) {self.display_name} would perform '{action}' with {params}"}

        return await self._send_real_command(action, params)

    async def _send_real_command(self, action: str, params: dict) -> dict:
        raise NotImplementedError("Real hardware command path not yet wired in.")
