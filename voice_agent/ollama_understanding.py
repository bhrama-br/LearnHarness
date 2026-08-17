import json
import re

from voice_agent.config import OLLAMA_MODEL, OLLAMA_URL
from voice_agent.http_client import fetch_json


def extract_json_object(text: str):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None

    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


class OllamaUnderstandingAdapter:
    def __init__(self, model=OLLAMA_MODEL, url=OLLAMA_URL):
        self.model = model
        self.url = url

    def understand(self, *, text: str, language_code: str, current_action, fields: list, values: dict):
        field_descriptions = [
            {
                "field_key": field.get("field_key"),
                "endpoint_key": field.get("endpoint_key") or field.get("field_key"),
                "field_type": field.get("field_type") or "text",
                "label": field.get("label") or field.get("field_key"),
                "required": field.get("required", True),
            }
            for field in fields
        ]
        missing_fields = [
            field.get("endpoint_key") or field.get("field_key")
            for field in fields
            if field.get("required", True) and not values.get(field.get("endpoint_key") or field.get("field_key"))
        ]

        system_prompt = (
            "You are an understanding layer for a phone reservation harness. "
            "Return only valid JSON. Do not answer the customer. "
            "Extract intent and field values from noisy speech transcription. "
            "Use ISO date YYYY-MM-DD and time HH:MM when possible. "
            "Map fields using the exact endpoint_key when possible. "
            "Handle relative dates, spoken email, spoken phone numbers, and time periods like evening or afternoon. "
            "Never invent values that are not present or strongly implied. "
            "If the user is correcting a previous answer, extract only the corrected fields."
        )
        user_prompt = {
            "speech_transcription": text,
            "language_code": language_code,
            "current_action": current_action,
            "known_values": values,
            "missing_fields": missing_fields,
            "available_fields": field_descriptions,
            "allowed_intents": ["booking", "cancel", "repeat_code", "end_call", "unknown"],
            "required_response_shape": {
                "intent": "booking|cancel|repeat_code|end_call|unknown",
                "fields": {"field_key_or_endpoint_key": "extracted value"},
                "confidence": 0.0,
                "needs_clarification": False,
                "clarification_question": "short question when needed",
                "corrected_transcription": "optional cleaned transcription",
            },
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_prompt, ensure_ascii=False)},
            ],
            "format": "json",
            "stream": False,
        }

        try:
            response = fetch_json(self.url, method="POST", payload=payload)
            content = ((response or {}).get("message") or {}).get("content", "")
            parsed = extract_json_object(content)
        except Exception as error:
            print(f"⚠️ Ollama indisponível para entendimento: {error}")
            return None

        if not isinstance(parsed, dict):
            return None
        fields_payload = parsed.get("fields")
        parsed["fields"] = fields_payload if isinstance(fields_payload, dict) else {}
        try:
            parsed["confidence"] = float(parsed.get("confidence", 0))
        except (TypeError, ValueError):
            parsed["confidence"] = 0.0
        return parsed
