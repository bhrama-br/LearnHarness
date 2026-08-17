from voice_agent.config import OLLAMA_MIN_CONFIDENCE, REQUIRE_BOOKING_CONFIRMATION
from voice_agent.http_client import append_query_params, fetch_json, response_reservation_code, response_slots
from voice_agent.parsers import (
    is_affirmative_response,
    is_negative_response,
    is_repeat_reservation_code_request,
    normalize_text,
    parse_date,
    parse_email,
    parse_party_size,
    parse_phone,
    parse_reservation_code,
    parse_time,
    spell_reservation_code,
)
from voice_agent.turn_response import AgentTurnResponse


class ConfigurableBookingHarness:
    def __init__(self, config: dict, fallback_language_code="pt_br", understanding_adapter=None):
        self.config = config
        self.agent = config.get("agent", {})
        self.fields = sorted(config.get("fields", []), key=lambda field: field.get("sort_order", 0))
        self.booking_fields = [field for field in self.fields if field.get("flow", "booking") == "booking"]
        self.cancel_fields = [field for field in self.fields if field.get("flow") == "cancel"]
        self.endpoints = config.get("endpoints") or {}
        self.language_code = self.agent.get("language") or fallback_language_code
        self.understanding_adapter = understanding_adapter
        self.action = None
        self.should_end_call_after_response = False
        self.last_reservation_code = None
        self.last_understanding = None
        self.pending_booking_confirmation = False
        self.awaiting_booking_correction = False
        self.booking = {self.field_key(field): None for field in self.booking_fields if field.get("required", True)}
        self.cancel = {self.field_key(field): None for field in self.cancel_fields if field.get("required", True)}

    def endpoint_headers(self):
        header_name = (self.endpoints.get("auth_header_name") or "").strip()
        header_value = (self.endpoints.get("auth_header_value") or "").strip()
        return {header_name: header_value} if header_name and header_value else {}

    def reply(self, key: str, **kwargs) -> str:
        message_keys = {
            "ask_time": "ask_time_message",
            "no_slots": "no_slots_message",
            "created": "confirmation_message",
            "ask_cancel_key": "cancel_missing_message",
            "cancelled": "cancel_success_message",
            "repeat_code": "repeat_code_message",
            "no_code_to_repeat": "no_code_to_repeat_message",
            "error": "error_message",
        }
        message_key = message_keys[key]
        template = self.agent.get(f"{message_key}_{self.language_code}") or self.agent.get(message_key)
        if not template:
            raise RuntimeError(f"Mensagem {message_key} não configurada para o idioma {self.language_code}.")
        return template.format(**kwargs)

    def turn_response(self, text: str, action_type="message", field=None, allow_interruption=True, end_call=False) -> AgentTurnResponse:
        return AgentTurnResponse(
            text=text,
            action_type=action_type,
            field_key=self.field_key(field) if field else None,
            known_values={**self.booking, **self.cancel},
            allow_interruption=allow_interruption,
            end_call=end_call,
            raw_template=text,
        )

    def field_key(self, field: dict) -> str:
        return field.get("endpoint_key") or field.get("field_key")

    def field_question(self, field: dict) -> str:
        question = field.get(f"question_{self.language_code}") or field.get("question")
        if not question:
            raise RuntimeError(f"Pergunta não configurada para o campo {self.field_key(field)}.")
        return question

    def parse_field_value(self, field: dict, text: str, current_values: dict):
        field_type = field.get("field_type") or "text"
        if field_type == "email":
            return parse_email(text)
        if field_type == "phone":
            return parse_phone(text)
        if field_type == "party_size":
            return parse_party_size(text, allow_bare_number=True)
        if field_type == "date":
            return parse_date(text)
        if field_type == "time":
            return parse_time(text, allow_bare_hour=True)
        if field_type == "reservation_code":
            return parse_reservation_code(text)
        if field_type == "name":
            normalized = normalize_text(text)
            ignored_terms = [
                "reserv", "mesa", "marcar", "marcac", "agend", "book", "table",
                "cancel", "desmarcar", "quero", "queria", "preciso", "gostaria",
            ]
            if any(term in normalized for term in ignored_terms):
                return None
            return text.strip().title() if len(text.split()) <= 8 else None
        return text.strip() or None

    def understand_with_ollama(self, text: str):
        if not self.understanding_adapter:
            return None

        active_fields = self.cancel_fields if self.action == "cancel" else self.booking_fields + self.cancel_fields
        active_values = {**self.booking, **self.cancel}
        self.last_understanding = self.understanding_adapter.understand(
            text=text,
            language_code=self.language_code,
            current_action=self.action,
            fields=active_fields,
            values=active_values,
        )
        return self.last_understanding

    def apply_understanding_fields(self, understanding: dict, fields: list, values: dict, overwrite=False):
        extracted_fields = understanding.get("fields") if isinstance(understanding, dict) else None
        if not isinstance(extracted_fields, dict):
            return

        if float(understanding.get("confidence", 1.0) or 0.0) < OLLAMA_MIN_CONFIDENCE:
            return

        for field in fields:
            field_key = self.field_key(field)
            raw_value = extracted_fields.get(field_key)
            if raw_value is None and field.get("field_key") != field_key:
                raw_value = extracted_fields.get(field.get("field_key"))
            if raw_value is None or (values.get(field_key) and not overwrite):
                continue

            parsed_value = self.parse_field_value(field, str(raw_value), values)
            if parsed_value:
                values[field_key] = parsed_value

    def booking_confirmation_question(self) -> str:
        date_field = self.field_by_type(self.booking_fields, "date")
        time_field = self.field_by_type(self.booking_fields, "time")
        party_size_field = self.field_by_type(self.booking_fields, "party_size")
        name_field = self.field_by_type(self.booking_fields, "name")
        parts = []

        if name_field:
            parts.append(f"nome {self.booking.get(self.field_key(name_field))}")
        if party_size_field:
            parts.append(f"{self.booking.get(self.field_key(party_size_field))} pessoas")
        if date_field:
            parts.append(f"dia {self.booking.get(self.field_key(date_field))}")
        if time_field:
            parts.append(f"às {self.booking.get(self.field_key(time_field))}")

        summary = ", ".join(part for part in parts if part and "None" not in part)
        return f"Confirmando: reserva para {summary}. Posso confirmar?"

    def process_speech_text(self, text: str) -> str:
        normalized = normalize_text(text)
        understanding = self.understand_with_ollama(text)
        understood_intent = (understanding or {}).get("intent")

        if self.pending_booking_confirmation:
            if is_affirmative_response(text):
                self.pending_booking_confirmation = False
                return self.finalize_booking()
            if is_negative_response(text):
                self.pending_booking_confirmation = False
                self.awaiting_booking_correction = True
                return self.turn_response("Sem problema. Diga o dado que deseja corrigir: nome, telefone, email, quantidade, data ou horário.", action_type="correction_request")
            return self.turn_response("Desculpe, preciso confirmar antes de criar a reserva. Posso confirmar?", action_type="confirm_booking")

        if self.awaiting_booking_correction:
            self.action = "booking"
            self.apply_understanding_fields(understanding or {}, self.booking_fields, self.booking, overwrite=True)
            self.awaiting_booking_correction = False
            return self.handle_booking(text, skip_text_update=True)

        if understood_intent == "repeat_code" or is_repeat_reservation_code_request(text):
            if self.last_reservation_code:
                return self.turn_response(self.reply("repeat_code", code=spell_reservation_code(str(self.last_reservation_code))), action_type="repeat_code")
            return self.turn_response(self.reply("no_code_to_repeat"), action_type="repeat_code")

        if self.action == "cancel" or understood_intent == "cancel" or any(term in normalized for term in ["cancel", "desmarcar", "cancelar"]):
            self.action = "cancel"
            self.apply_understanding_fields(understanding or {}, self.cancel_fields, self.cancel)
            return self.handle_cancel(text)

        self.action = "booking"
        self.apply_understanding_fields(understanding or {}, self.booking_fields, self.booking)
        return self.handle_booking(text)

    def update_values_from_text(self, text: str, fields: list, values: dict):
        next_field = next((field for field in fields if field.get("required", True) and not values.get(self.field_key(field))), None)
        if not next_field:
            return

        value = self.parse_field_value(next_field, text, values)
        if value:
            values[self.field_key(next_field)] = value

    def field_by_type(self, fields: list, field_type: str):
        return next((field for field in fields if field.get("field_type") == field_type), None)

    def value_by_type(self, values: dict, fields: list, field_type: str):
        field = self.field_by_type(fields, field_type)
        return values.get(self.field_key(field)) if field else None

    def get_available_times(self):
        availability_url = self.endpoints.get("availability_url")
        if not availability_url:
            raise RuntimeError("Endpoint de disponibilidade não configurado.")

        date_text = self.value_by_type(self.booking, self.booking_fields, "date")
        party_size = self.value_by_type(self.booking, self.booking_fields, "party_size") or 1
        date_param = self.endpoints.get("availability_date_param") or self.field_key(self.field_by_type(self.booking_fields, "date"))
        party_size_field = self.field_by_type(self.booking_fields, "party_size")
        party_size_param = self.endpoints.get("availability_party_size_param") or (self.field_key(party_size_field) if party_size_field else "party_size")
        url = append_query_params(availability_url, {date_param: date_text, party_size_param: party_size})
        payload = fetch_json(url, headers=self.endpoint_headers())
        return [slot.get("time") for slot in response_slots(payload) if isinstance(slot, dict) and slot.get("available") and slot.get("time")]

    def create_reservation(self):
        create_url = self.endpoints.get("create_reservation_url")
        if not create_url:
            raise RuntimeError("Endpoint de criação de reserva não configurado.")

        payload = fetch_json(create_url, method="POST", payload=self.booking, headers=self.endpoint_headers())
        code = response_reservation_code(payload)
        return str(code) if code else None

    def cancel_reservation(self):
        cancel_url = self.endpoints.get("cancel_reservation_url")
        if not cancel_url:
            raise RuntimeError("Endpoint de cancelamento não configurado.")

        payload = {key: value for key, value in self.cancel.items() if value}
        return fetch_json(cancel_url, method="POST", payload=payload, headers=self.endpoint_headers())

    def handle_booking(self, text: str, skip_text_update=False) -> str:
        if not skip_text_update:
            self.update_values_from_text(text, self.booking_fields, self.booking)

        for field in self.booking_fields:
            field_key = self.field_key(field)
            if field.get("required", True) and field_key in self.booking and not self.booking.get(field_key):
                if field.get("field_type") == "time" and self.value_by_type(self.booking, self.booking_fields, "date") and self.value_by_type(self.booking, self.booking_fields, "party_size"):
                    available_times = self.get_available_times()
                    if not available_times:
                        date_field = self.field_by_type(self.booking_fields, "date")
                        if date_field:
                            self.booking[self.field_key(date_field)] = None
                        return self.turn_response(self.reply("no_slots"), action_type="no_slots")
                    return self.turn_response(self.reply("ask_time", times=", ".join(available_times[:8])), action_type="ask_field", field=field)
                return self.turn_response(self.field_question(field), action_type="ask_field", field=field)

        if REQUIRE_BOOKING_CONFIRMATION:
            self.pending_booking_confirmation = True
            return self.turn_response(self.booking_confirmation_question(), action_type="confirm_booking", allow_interruption=True)

        return self.finalize_booking()

    def finalize_booking(self) -> str:
        try:
            code = self.create_reservation()
        except Exception as error:
            if "reservation_time" in self.booking:
                self.booking["reservation_time"] = None
            self.pending_booking_confirmation = False
            return self.turn_response(self.reply("error", message=str(error)), action_type="error")

        if code:
            self.last_reservation_code = code

        date_field = self.field_by_type(self.booking_fields, "date")
        time_field = self.field_by_type(self.booking_fields, "time")
        party_size_field = self.field_by_type(self.booking_fields, "party_size")
        confirmation_template = self.agent.get(f"confirmation_message_{self.language_code}") or self.agent.get("confirmation_message") or ""
        response = self.reply(
            "created",
            date=self.booking.get(self.field_key(date_field)) if date_field else "",
            time=self.booking.get(self.field_key(time_field)) if time_field else "",
            party=self.booking.get(self.field_key(party_size_field)) if party_size_field else "",
            code=spell_reservation_code(str(code)) if code else "",
        )
        if code and "{code}" not in confirmation_template:
            response = f"{response} {self.reply('repeat_code', code=spell_reservation_code(str(code)))}"
        goodbye = self.agent.get(f"end_call_message_{self.language_code}") or self.agent.get("end_call_message")
        if not goodbye:
            raise RuntimeError(f"Mensagem end_call_message não configurada para o idioma {self.language_code}.")
        response = f"{response} {goodbye}"
        self.action = None
        self.should_end_call_after_response = True
        self.pending_booking_confirmation = False
        self.awaiting_booking_correction = False
        self.booking = {key: None for key in self.booking}
        return self.turn_response(response, action_type="final", allow_interruption=False, end_call=True)

    def handle_cancel(self, text: str) -> str:
        self.update_values_from_text(text, self.cancel_fields, self.cancel)

        for field in self.cancel_fields:
            field_key = self.field_key(field)
            if field.get("required", True) and field_key in self.cancel and not self.cancel.get(field_key):
                return self.turn_response(self.field_question(field), action_type="ask_field", field=field)

        if not self.cancel:
            return self.turn_response(self.reply("ask_cancel_key"), action_type="ask_field")

        try:
            self.cancel_reservation()
        except Exception as error:
            return self.turn_response(self.reply("error", message=str(error)), action_type="error")

        self.action = None
        self.cancel = {key: None for key in self.cancel}
        return self.turn_response(self.reply("cancelled"), action_type="final", allow_interruption=False)
