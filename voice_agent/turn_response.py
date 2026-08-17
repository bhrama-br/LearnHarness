from dataclasses import dataclass, field


@dataclass
class AgentTurnResponse:
    text: str
    action_type: str = "message"
    field_key: str | None = None
    known_values: dict = field(default_factory=dict)
    allow_interruption: bool = True
    end_call: bool = False
    raw_template: str | None = None

    def __str__(self):
        return self.text

    def __contains__(self, value):
        return value in self.text

    def __eq__(self, other):
        if isinstance(other, str):
            return self.text == other
        return super().__eq__(other)


def ensure_turn_response(value, **defaults) -> AgentTurnResponse:
    if isinstance(value, AgentTurnResponse):
        return value
    return AgentTurnResponse(text=str(value), **defaults)
