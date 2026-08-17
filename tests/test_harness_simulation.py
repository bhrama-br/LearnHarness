import sys
import types
import unittest

fake_faster_whisper = types.ModuleType("faster_whisper")

class WhisperModel:
    def __init__(self, *args, **kwargs):
        pass

    def transcribe(self, *args, **kwargs):
        return [], None

fake_faster_whisper.WhisperModel = WhisperModel
sys.modules["faster_whisper"] = fake_faster_whisper

import server
from voice_agent.dialogue import DialogueComposer
from voice_agent.turn_response import AgentTurnResponse

class FakeUnderstandingAdapter:
    def understand(self, **kwargs):
        return {
            "intent": "booking",
            "fields": {
                "customer_name": "Paulo Silva",
                "customer_phone": "912345678",
                "customer_email": "paulo@gmail.com",
                "party_size": "dois adultos e uma crianca",
                "reservation_date": "2026-08-18",
                "reservation_time": "oito da noite",
            },
            "confidence": 0.95,
            "needs_clarification": False,
        }

class TestHarness(server.ConfigurableBookingHarness):
    def create_reservation(self):
        return "ABCD2345"

class HarnessSimulationTest(unittest.TestCase):
    def make_harness(self, understanding_adapter=None):
        config = {
            "agent": {
                "language": "pt_br",
                "ask_time_message": "Tenho estes horarios: {times}. Qual prefere?",
                "no_slots_message": "Nao tenho horarios.",
                "confirmation_message": "Reserva confirmada para {date} as {time}, para {party} pessoas. Codigo {code}.",
                "end_call_message": "Obrigado. Ate breve.",
                "repeat_code_message": "O numero da sua reserva e {code}.",
                "no_code_to_repeat_message": "Ainda nao tenho codigo.",
                "cancel_missing_message": "Preciso do codigo.",
                "cancel_success_message": "Cancelada.",
                "error_message": "Erro: {message}",
            },
            "fields": [
                {"flow": "booking", "field_key": "customer_name", "endpoint_key": "customer_name", "field_type": "name", "question": "Qual e o nome?", "required": True, "sort_order": 1},
                {"flow": "booking", "field_key": "customer_phone", "endpoint_key": "customer_phone", "field_type": "phone", "question": "Qual telefone?", "required": True, "sort_order": 2},
                {"flow": "booking", "field_key": "customer_email", "endpoint_key": "customer_email", "field_type": "email", "question": "Qual email?", "required": True, "sort_order": 3},
                {"flow": "booking", "field_key": "party_size", "endpoint_key": "party_size", "field_type": "party_size", "question": "Quantas pessoas?", "required": True, "sort_order": 4},
                {"flow": "booking", "field_key": "reservation_date", "endpoint_key": "reservation_date", "field_type": "date", "question": "Qual data?", "required": True, "sort_order": 5},
                {"flow": "booking", "field_key": "reservation_time", "endpoint_key": "reservation_time", "field_type": "time", "question": "Qual horario?", "required": True, "sort_order": 6},
            ],
            "endpoints": {},
        }
        return TestHarness(config, "pt_br", understanding_adapter)

    def test_spoken_time_and_party_size(self):
        self.assertEqual(server.parse_time("oito da noite", allow_bare_hour=True), "20:00")
        self.assertEqual(server.parse_time("meio dia", allow_bare_hour=True), "12:00")
        self.assertEqual(server.parse_party_size("dois adultos e uma crianca", allow_bare_number=True), 3)

    def test_booking_intent_is_not_used_as_customer_name(self):
        harness = self.make_harness()
        response = harness.process_speech_text("Marcação.")
        self.assertEqual(response, "Qual e o nome?")
        self.assertIsInstance(response, AgentTurnResponse)
        self.assertEqual(response.action_type, "ask_field")
        self.assertEqual(response.field_key, "customer_name")
        self.assertIsNone(harness.booking["customer_name"])

    def test_dialogue_composer_disabled_returns_original_response(self):
        composer = DialogueComposer(enabled=False)
        response = AgentTurnResponse(text="Qual telefone?", action_type="ask_field", field_key="customer_phone")
        composed = composer.compose(response, user_text="Paulo Silva", language_code="pt_br", agent={"name": "Demo"})
        self.assertEqual(composed.text, "Qual telefone?")
        self.assertEqual(composed.action_type, "ask_field")

    def test_booking_requires_confirmation_before_create(self):
        harness = self.make_harness(FakeUnderstandingAdapter())
        response = harness.process_speech_text("quero reservar para dois adultos e uma crianca amanha as oito da noite")
        self.assertIn("Posso confirmar?", response)
        self.assertTrue(harness.pending_booking_confirmation)
        self.assertFalse(harness.should_end_call_after_response)

        confirmation = harness.process_speech_text("sim pode confirmar")
        self.assertIn("Reserva confirmada", confirmation)
        self.assertIn("A B C D 2 3 4 5", confirmation)
        self.assertTrue(harness.should_end_call_after_response)

if __name__ == "__main__":
    unittest.main()
