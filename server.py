# -*- coding: utf-8 -*-
import asyncio
import base64
import copy
import json

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from voice_agent.audio import send_agent_response, transcribe_audio_async
from voice_agent.config import (
    LANGUAGE_CONFIGS,
    LANGUAGE_SELECTION_MESSAGE,
    OLLAMA_MODEL,
    USE_OLLAMA_UNDERSTANDING,
    WHITELABEL_AGENT_CONFIG_URL,
    WS_PING_INTERVAL,
    WS_PING_TIMEOUT,
)
from voice_agent.dialogue import DialogueComposer
from voice_agent.harness import ConfigurableBookingHarness
from voice_agent.http_client import fetch_whitelabel_agent_config
from voice_agent.ollama_understanding import OllamaUnderstandingAdapter
from voice_agent.parsers import (
    detect_language_choice,
    end_call_message,
    is_end_call_request,
    parse_party_size,
    parse_time,
)
from voice_agent.transcript_log import TranscriptLogger
from voice_agent.turn_response import ensure_turn_response

app = FastAPI()


async def process_harness_async(harness, user_text: str) -> str:
    return await asyncio.to_thread(harness.process_speech_text, user_text)


@app.websocket("/ws/call")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("📞 Chamada iniciada (Cliente Conectado via WebSocket)")
    transcript_logger = TranscriptLogger()
    transcript_logger.event("call_started", config_url=WHITELABEL_AGENT_CONFIG_URL)
    dialogue_composer = DialogueComposer()

    selected_language = None
    language_config = LANGUAGE_CONFIGS["pt_br"]
    harness = None
    await send_agent_response(websocket, LANGUAGE_SELECTION_MESSAGE, language_config["piper_model_path"])
    audio_buffer = bytearray()

    try:
        while True:
            data_str = await websocket.receive_text()
            data = json.loads(data_str)

            if data.get("event") == "media":
                chunk = base64.b64decode(data["media"]["payload"])
                audio_buffer.extend(chunk)

            elif data.get("event") == "stop_speaking":
                try:
                    if len(audio_buffer) == 0:
                        continue

                    print("\n🎙️ Processando áudio do usuário...")

                    pcm_data = np.frombuffer(audio_buffer, dtype=np.int16).astype(np.float32) / 32768.0
                    audio_buffer.clear()

                    transcribe_language = language_config["whisper_language"] if selected_language else None
                    user_text = await transcribe_audio_async(pcm_data, transcribe_language)

                    if not user_text:
                        continue

                    print(f"👤 Usuário falou: \"{user_text}\"")

                    if is_end_call_request(user_text):
                        language_code = selected_language or "pt_br"
                        configured_agent = getattr(harness, "agent", {}) if harness else {}
                        final_message = configured_agent.get(f"end_call_message_{language_code}") or configured_agent.get("end_call_message") or end_call_message(language_code)
                        await send_agent_response(websocket, final_message, language_config["piper_model_path"], end_call=True)
                        transcript_logger.turn(
                            user_text=user_text,
                            agent_response=final_message,
                            stage="end_call_request",
                            end_call=True,
                        )
                        transcript_logger.finish("ended_by_user")
                        await websocket.close(code=1000)
                        print("☎️ Chamada finalizada pelo usuário")
                        return

                    if not selected_language:
                        selected_language = detect_language_choice(user_text)
                        if not selected_language:
                            retry_message = "Não consegui identificar. Por favor, diga: Português do Brasil, Português de Portugal ou Inglês."
                            await send_agent_response(websocket, retry_message, language_config["piper_model_path"])
                            transcript_logger.turn(
                                user_text=user_text,
                                agent_response=retry_message,
                                stage="language_selection_retry",
                            )
                            continue

                        language_config = LANGUAGE_CONFIGS[selected_language]
                        transcript_logger.set_language(selected_language)
                        whitelabel_config = None
                        try:
                            whitelabel_config = fetch_whitelabel_agent_config()
                        except Exception as error:
                            print(f"⚠️ Não foi possível carregar configuração white-label: {error}")
                            transcript_logger.event("config_load_error", message=str(error))

                        if whitelabel_config:
                            understanding_adapter = OllamaUnderstandingAdapter() if USE_OLLAMA_UNDERSTANDING else None
                            harness = ConfigurableBookingHarness(whitelabel_config, selected_language, understanding_adapter)
                            transcript_logger.set_agent(harness.agent)
                            initial_message = harness.agent.get(f"initial_message_{selected_language}") or harness.agent.get("initial_message")
                            if not initial_message:
                                raise RuntimeError(f"Mensagem initial_message não configurada para o idioma {selected_language}.")
                            print(f"⚙️ Harness white-label carregado: {harness.agent.get('name', 'sem nome')}")
                            if understanding_adapter:
                                print(f"🧠 Entendimento Ollama ativo: {OLLAMA_MODEL}")
                        else:
                            error_message = "Configuração do agente não encontrada. Configure o white-label e tente novamente."
                            await send_agent_response(websocket, error_message, language_config["piper_model_path"], end_call=True)
                            transcript_logger.turn(
                                user_text=user_text,
                                agent_response=error_message,
                                stage="missing_config",
                                end_call=True,
                            )
                            transcript_logger.finish("missing_config")
                            await websocket.close(code=1000)
                            print("⚠️ Chamada encerrada sem configuração white-label")
                            return

                        print(f"🌐 Idioma selecionado: {language_config['name']}")
                        await send_agent_response(websocket, initial_message, language_config["piper_model_path"])
                        transcript_logger.turn(
                            user_text=user_text,
                            agent_response=initial_message,
                            stage="language_selected",
                        )
                        continue

                    raw_turn_response = ensure_turn_response(await process_harness_async(harness, user_text))
                    turn_response = dialogue_composer.compose(
                        raw_turn_response,
                        user_text=user_text,
                        language_code=selected_language or "pt_br",
                        agent=getattr(harness, "agent", {}),
                    )
                    ai_response = turn_response.text
                    print(f"🤖 Agente respondeu: \"{ai_response}\"")
                    should_end_call = bool(getattr(harness, "should_end_call_after_response", False))
                    transcript_logger.turn(
                        user_text=user_text,
                        agent_response=ai_response,
                        raw_harness_response=raw_turn_response.raw_template or raw_turn_response.text,
                        action_type=turn_response.action_type,
                        field_key=turn_response.field_key,
                        stage="conversation",
                        ollama_understanding=copy.deepcopy(getattr(harness, "last_understanding", None)),
                        booking_state=copy.deepcopy(getattr(harness, "booking", None)),
                        cancel_state=copy.deepcopy(getattr(harness, "cancel", None)),
                        pending_booking_confirmation=getattr(harness, "pending_booking_confirmation", False),
                        end_call=should_end_call,
                    )

                    await send_agent_response(websocket, ai_response, language_config["piper_model_path"], end_call=should_end_call)
                    if should_end_call:
                        transcript_logger.finish("completed")
                        await websocket.close(code=1000)
                        print("☎️ Chamada finalizada após reserva confirmada")
                        return
                except Exception as e:
                    audio_buffer.clear()
                    print(f"⚠️ Erro ao processar fala: {e}")
                    transcript_logger.event("turn_error", message=str(e))
                    error_message = "Desculpe, tive um problema ao processar essa resposta. Pode repetir, por favor?"
                    await send_agent_response(websocket, error_message, language_config["piper_model_path"])

    except WebSocketDisconnect:
        transcript_logger.finish("disconnected")
        print("❌ Chamada encerrada")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        ws_ping_interval=WS_PING_INTERVAL,
        ws_ping_timeout=WS_PING_TIMEOUT,
    )
