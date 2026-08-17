import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from voice_agent.config import TRANSCRIPT_LOG_DIR


def now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


class TranscriptLogger:
    def __init__(self, log_dir=TRANSCRIPT_LOG_DIR):
        self.call_id = uuid4().hex
        self.log_dir = Path(log_dir)
        self.payload = {
            "call_id": self.call_id,
            "started_at": now_iso(),
            "ended_at": None,
            "language": None,
            "agent": None,
            "result": "in_progress",
            "turns": [],
            "events": [],
        }

    def set_language(self, language_code: str):
        self.payload["language"] = language_code
        self.save()

    def set_agent(self, agent: dict):
        self.payload["agent"] = {
            "id": agent.get("id"),
            "name": agent.get("name"),
            "business_name": agent.get("business_name"),
        }
        self.save()

    def event(self, event_type: str, **details):
        self.payload["events"].append({"at": now_iso(), "type": event_type, **details})
        self.save()

    def turn(self, **details):
        self.payload["turns"].append({"at": now_iso(), **details})
        self.save()

    def finish(self, result: str):
        self.payload["result"] = result
        self.payload["ended_at"] = now_iso()
        self.save()

    def save(self):
        try:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            path = self.log_dir / f"{self.call_id}.json"
            path.write_text(json.dumps(self.payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as error:
            print(f"⚠️ Não foi possível salvar transcrição: {error}")
