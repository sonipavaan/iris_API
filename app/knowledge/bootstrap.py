import json
import httpx
from app.core.config import settings
from app.knowledge.robot_kb import learn_facts_bulk

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_RESOURCE_CHARS = 15000


async def _fetch_resource_text(url: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.text[:MAX_RESOURCE_CHARS]
    except Exception as e:
        return f"[Could not fetch resource: {e}]"


async def _research_and_distill(robot_name: str, resource_text: str | None) -> dict:
    if not settings.openrouter_api_key:
        raise RuntimeError("OPENROUTER_API_KEY not set — bootstrap research requires it.")

    resource_block = (
        f"\n\nHere is a resource document provided about it:\n{resource_text}\n"
        if resource_text else "\n\nNo resource document was provided — rely on your web search only.\n"
    )
    prompt = (
        f"Research the robot/device: \"{robot_name}\".\n{resource_block}\n"
        "Use web search to confirm and supplement this. Cross-check the provided resource (if any) "
        "against what you find online. If they agree, state the fact plainly. If they conflict, note both briefly.\n\n"
        "Give precise, specific facts — exact numbers, not vague ranges or hedges (e.g. '6 axes', never "
        "'4 to 6 axes' or 'typically has several'). If a figure genuinely varies by model variant, name the "
        "specific variant it applies to rather than averaging into a range.\n\n"
        "Return ONLY a JSON object (no markdown, no commentary) mapping short question strings to short "
        "factual answer strings. Cover: what it is, key specs, communication protocol if applicable, and "
        "any commonly known error codes or quirks. Keep each answer under 40 words. Aim for 5-15 facts."
    )

    # The ":online" suffix turns on OpenRouter's built-in web search plugin for this request.
    model = settings.openrouter_model
    if not model.endswith(":online"):
        model = model + ":online"

    headers = {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1500,
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(OPENROUTER_URL, headers=headers, json=payload)
        if resp.status_code != 200:
            # Surface OpenRouter's actual error body — much more useful than a bare status code.
            raise RuntimeError(f"OpenRouter error {resp.status_code}: {resp.text}")
        data = resp.json()

    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise RuntimeError(f"Unexpected OpenRouter response shape: {data}")

    cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        facts = json.loads(cleaned)
    except json.JSONDecodeError:
        raise RuntimeError(f"Could not parse facts as JSON. Raw response:\n{text}")
    if not isinstance(facts, dict):
        raise RuntimeError(f"Expected a JSON object of facts, got: {type(facts)}")
    return facts


async def bootstrap_robot(robot_id: str, robot_name: str, resource_url: str | None) -> dict:
    resource_text = await _fetch_resource_text(resource_url) if resource_url else None
    facts = await _research_and_distill(robot_name, resource_text)
    saved_count = learn_facts_bulk(facts, robot_id)
    return {"robot_id": robot_id, "facts_learned": saved_count, "used_resource_url": bool(resource_url), "facts": facts}
