import json

from voice_agent.config import (
    DIALOGUE_STYLE,
    ENABLE_MICRO_ACKS,
    MAX_DIALOGUE_SENTENCES,
    OLLAMA_DIALOGUE_MODEL,
    OLLAMA_URL,
    USE_OLLAMA_DIALOGUE,
)
from voice_agent.http_client import fetch_json
from voice_agent.ollama_understanding import extract_json_object
from voice_agent.turn_response import AgentTurnResponse, ensure_turn_response


class DialogueComposer:
    def __init__(self, enabled=USE_OLLAMA_DIALOGUE, model=OLLAMA_DIALOGUE_MODEL, url=OLLAMA_URL):
        self.enabled = enabled
        self.model = model
        self.url = url

    def compose(self, turn_response, *, user_text: str, language_code: str, agent: dict | None = None) -> AgentTurnResponse:
        response = ensure_turn_response(turn_response)
        if not self.enabled:
            return response

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.system_prompt(language_code)},
                {"role": "user", "content": json.dumps(self.user_prompt(response, user_text, language_code, agent or {}), ensure_ascii=False)},
            ],
            "format": "json",
            "stream": False,
        }

        try:
            ollama_response = fetch_json(self.url, method="POST", payload=payload)
            content = ((ollama_response or {}).get("message") or {}).get("content", "")
            parsed = extract_json_object(content)
        except Exception as error:
            print(f"⚠️ Ollama indisponível para diálogo: {error}")
            return response

        if not isinstance(parsed, dict):
            return response

        natural_text = str(parsed.get("text") or "").strip()
        if not natural_text:
            return response

        response.text = natural_text
        return response

    def system_prompt(self, language_code: str) -> str:
        language_instruction = {
            "pt_br": "Responda em português do Brasil.",
            "pt_pt": "Responda em português de Portugal.",
            "en_us": "Respond in American English.",
        }.get(language_code, "Responda no idioma do cliente.")

        return (
            "You rewrite a reservation harness response into natural call-center speech. "
            "You do not decide actions, skip fields, create bookings, cancel bookings, or ask for data not requested by the harness. "
            "Preserve the exact meaning of the harness response. "
            "Keep it concise, warm, and suitable to be spoken over the phone. "
            f"Use at most {MAX_DIALOGUE_SENTENCES} short sentences. "
            f"Style: {DIALOGUE_STYLE}. "
            f"Micro acknowledgments allowed: {ENABLE_MICRO_ACKS}. "
            f"{language_instruction} "
            "Return only JSON with shape {\"text\": \"...\"}."
        )

    def user_prompt(self, response: AgentTurnResponse, user_text: str, language_code: str, agent: dict) -> dict:
        return {
            "customer_said": user_text,
            "language_code": language_code,
            "business_name": agent.get("business_name"),
            "agent_name": agent.get("name"),
            "action_type": response.action_type,
            "field_key": response.field_key,
            "known_values": response.known_values,
            "harness_text": response.text,
            "rules": [
                "Do not add new questions beyond harness_text.",
                "Do not change dates, times, phone numbers, emails, party size, reservation codes, or confirmation meaning.",
                "If action_type is ask_field, ask only for that field.",
                "If action_type is confirm_booking, keep the confirmation request explicit.",
                "If action_type is final, do not invite more conversation unless harness_text does so.",
            ],
        }
