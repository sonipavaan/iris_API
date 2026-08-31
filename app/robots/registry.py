"""
Central registry of all robots the API knows about.
To add a new robot: write an adapter implementing RobotAdapter, import
it here, add one line to REGISTRY. Nothing else needs to change.
"""

from app.robots.base import RobotAdapter
from app.robots.melfa import MelfaRV4FRLAdapter

REGISTRY: dict[str, RobotAdapter] = {
    "melfa_rv4frl": MelfaRV4FRLAdapter(),
}


def get_robot(robot_id: str) -> RobotAdapter:
    if robot_id not in REGISTRY:
        raise KeyError(f"Unknown robot_id '{robot_id}'. Known robots: {list(REGISTRY.keys())}")
    return REGISTRY[robot_id]


def list_robots() -> list[dict]:
    return [r.describe() for r in REGISTRY.values()]
