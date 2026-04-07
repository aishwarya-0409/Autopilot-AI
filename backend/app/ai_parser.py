import json

from openai import OpenAI

from app.config import settings


def _fallback_parse(instruction: str) -> dict:
    base = {
        "name": "Generated Workflow",
        "trigger": {"type": "daily_at", "time_utc": "09:00"},
        "action": {"type": "create_log_entry", "payload": {"text": instruction}},
    }

    lower = instruction.lower()
    if "email" in lower:
        base["action"] = {"type": "send_email", "payload": {"to": "example@email.com", "body": instruction}}
    if "9 pm" in lower or "21:00" in lower:
        base["trigger"] = {"type": "daily_at", "time_utc": "21:00"}
    if "9 am" in lower or "09:00" in lower:
        base["trigger"] = {"type": "daily_at", "time_utc": "09:00"}
    return base


def parse_instruction_to_workflow(instruction: str) -> dict:
    if not settings.openai_api_key:
        return _fallback_parse(instruction)

    client = OpenAI(api_key=settings.openai_api_key)
    system_prompt = (
        "Convert the user instruction into workflow JSON with keys: name, trigger, action. "
        "trigger must include type and time_utc (HH:MM). "
        "action must include type and payload object."
    )

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": instruction},
        ],
        temperature=0,
    )
    content = response.choices[0].message.content or "{}"
    parsed = json.loads(content)

    if not isinstance(parsed, dict):
        return _fallback_parse(instruction)
    if not all(key in parsed for key in ("name", "trigger", "action")):
        return _fallback_parse(instruction)
    return parsed
