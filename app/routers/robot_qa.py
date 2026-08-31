import httpx
from fastapi import APIRouter, Depends, HTTPException
from app.core.models import RobotAskRequest, RobotAskResponse
from app.auth.deps import get_current_user
from app.auth.users import log_usage
from app.core.config import settings
from app.knowledge.robot_kb import find_local_answer, learn_answer

router = APIRouter(prefix="/robots", tags=["robot-knowledge"], dependencies=[Depends(get_current_user)])

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
ROBOT_DOMAIN_PREFIX = (
    "You are a robotics and industrial automation assistant specializing in Mitsubishi MELFA robot arms, "
    "FX5U PLCs, and CC-Link IE Field Basic networking. Give a precise, specific answer — an exact number or "
    "fact, not a vague range or hedge (e.g. say '6 axes', never '4 to 6 axes' or 'typically has several'). "
    "If you are genuinely uncertain of the exact figure, say so explicitly rather than guessing a range. "
    "Answer the following question concisely:\n\n"
)


async def ask_gemini(question: str) -> str:
    if not settings.openrouter_api_key:
        raise HTTPException(503, "OPENROUTER_API_KEY not set.")
    headers = {"Authorization": f"Bearer {settings.openrouter_api_key}", "Content-Type": "application/json"}
    payload = {
        "model": settings.openrouter_model,
        "messages": [{"role": "user", "content": ROBOT_DOMAIN_PREFIX + question}],
        "max_tokens": 500,
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(OPENROUTER_URL, headers=headers, json=payload)
        if resp.status_code != 200:
            raise HTTPException(502, f"OpenRouter error {resp.status_code}: {resp.text}")
        data = resp.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise HTTPException(502, f"Unexpected OpenRouter response shape: {data}")


@router.post("/ask", response_model=RobotAskResponse)
async def ask_robot_question(req: RobotAskRequest, user: dict = Depends(get_current_user)):
    log_usage(user["id"], "POST /robots/ask")
    local = find_local_answer(req.question, robot_id=req.robot_id)
    if local:
        return RobotAskResponse(answer=local, handled_by="local_kb", learned=False)

    answer = await ask_gemini(req.question)
    learn_answer(req.question, answer, robot_id=req.robot_id)
    return RobotAskResponse(answer=answer, handled_by="llm", learned=True)
