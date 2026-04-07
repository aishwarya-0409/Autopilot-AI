from app.config import settings


def parse_instruction_to_workflow(instruction: str) -> dict:
    # Local deterministic fallback keeps MVP runnable without API keys.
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

    if settings.openai_api_key:
        # Placeholder for OpenAI integration point. Keep fallback as default for local runs.
        return base

    return base
