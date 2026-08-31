from fastapi import APIRouter
from app.robots.registry import list_robots

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health")
def health():
    return {"status": "ok", "known_robots": [r["robot_id"] for r in list_robots()]}
