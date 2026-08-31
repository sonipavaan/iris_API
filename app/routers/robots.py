"""
Generic robot control routes. Requires login (get_current_user).
Access is checked per-user: robot_access is either "*" (all robots,
admins get this) or a comma-separated list of robot_ids.
"""

from fastapi import APIRouter, Depends, HTTPException
from app.core.models import RobotCommandRequest, RobotCommandResponse
from app.auth.deps import get_current_user
from app.auth.users import log_usage
from app.robots.registry import get_robot, list_robots
from app.robots.base import RobotStatus

router = APIRouter(prefix="/robots", tags=["robots"], dependencies=[Depends(get_current_user)])


def _check_access(user: dict, robot_id: str):
    access = user["robot_access"]
    if access == "*":
        return
    allowed = [r.strip() for r in access.split(",") if r.strip()]
    if robot_id not in allowed:
        raise HTTPException(403, f"You don't have access to robot '{robot_id}'.")


@router.get("")
def list_all_robots(user: dict = Depends(get_current_user)):
    all_robots = list_robots()
    if user["robot_access"] == "*":
        return {"robots": all_robots}
    allowed = [r.strip() for r in user["robot_access"].split(",") if r.strip()]
    return {"robots": [r for r in all_robots if r["robot_id"] in allowed]}


@router.get("/{robot_id}/status", response_model=RobotStatus)
async def robot_status(robot_id: str, user: dict = Depends(get_current_user)):
    _check_access(user, robot_id)
    try:
        robot = get_robot(robot_id)
    except KeyError as e:
        raise HTTPException(404, str(e))
    log_usage(user["id"], f"GET /robots/{robot_id}/status")
    return await robot.status()


@router.post("/{robot_id}/command", response_model=RobotCommandResponse)
async def robot_command(robot_id: str, req: RobotCommandRequest, user: dict = Depends(get_current_user)):
    _check_access(user, robot_id)
    try:
        robot = get_robot(robot_id)
    except KeyError as e:
        raise HTTPException(404, str(e))

    log_usage(user["id"], f"POST /robots/{robot_id}/command:{req.action}")
    try:
        result = await robot.execute(req.action, req.params)
        return RobotCommandResponse(robot_id=robot_id, accepted=True, result=result)
    except ValueError as e:
        return RobotCommandResponse(robot_id=robot_id, accepted=False, error=str(e))
    except NotImplementedError as e:
        raise HTTPException(503, f"Hardware path not connected yet: {e}")
