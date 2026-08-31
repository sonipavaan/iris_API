from fastapi import APIRouter, Depends, HTTPException
from app.core.models import RobotRegisterRequest, RobotRegisterResponse
from app.auth.deps import require_admin
from app.knowledge.bootstrap import bootstrap_robot
from app.knowledge.robot_kb import facts_for_robot

router = APIRouter(prefix="/robots", tags=["robot-knowledge"], dependencies=[Depends(require_admin)])


@router.post("/register", response_model=RobotRegisterResponse)
async def register_robot(req: RobotRegisterRequest):
    existing = facts_for_robot(req.robot_id)
    if existing:
        return RobotRegisterResponse(
            robot_id=req.robot_id, facts_learned=0, used_resource_url=bool(req.resource_url),
            facts={"note": f"Already has {len(existing)} facts."},
        )
    try:
        result = await bootstrap_robot(req.robot_id, req.name, req.resource_url)
    except RuntimeError as e:
        raise HTTPException(502, str(e))
    return RobotRegisterResponse(**result)


@router.get("/{robot_id}/facts")
def get_robot_facts(robot_id: str):
    return {"robot_id": robot_id, "facts": facts_for_robot(robot_id)}
