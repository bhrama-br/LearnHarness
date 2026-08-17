import asyncio
import base64
import json
import os
import tempfile

import numpy as np
from faster_whisper import WhisperModel

from voice_agent.config import MAX_STT_CONCURRENCY, MAX_TTS_CONCURRENCY, PIPER_EXECUTABLE

print("Carregando Faster-Whisper...")
whisper_model = WhisperModel("small", device="cpu", compute_type="int8")

stt_semaphore = asyncio.Semaphore(MAX_STT_CONCURRENCY)
tts_semaphore = asyncio.Semaphore(MAX_TTS_CONCURRENCY)


async def synthesize_speech(text: str, model_path: str) -> bytes:
    if not os.path.exists(model_path):
        raise RuntimeError(f"Modelo Piper não encontrado: {model_path}")

    output_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    output_path = output_file.name
    output_file.close()

    try:
        process = await asyncio.create_subprocess_exec(
            PIPER_EXECUTABLE,
            "--model",
            model_path,
            "--output_file",
            output_path,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate((text.strip() + "\n").encode("utf-8"))

        if process.returncode != 0:
            error_text = stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"Erro ao gerar voz com Piper: {error_text}")

        with open(output_path, "rb") as audio_file:
            return audio_file.read()
    finally:
        if os.path.exists(output_path):
            os.unlink(output_path)


def transcribe_audio(pcm_data: np.ndarray, language_code=None) -> str:
    segments, _ = whisper_model.transcribe(pcm_data, language=language_code)
    return "".join(segment.text for segment in segments).strip()


async def transcribe_audio_async(pcm_data: np.ndarray, language_code=None) -> str:
    async with stt_semaphore:
        return await asyncio.to_thread(transcribe_audio, pcm_data, language_code)


async def send_agent_response(websocket, text: str, model_path: str, end_call: bool = False):
    audio_payload = None
    tts_error = None
    try:
        async with tts_semaphore:
            audio_bytes = await synthesize_speech(text, model_path)
        audio_payload = base64.b64encode(audio_bytes).decode("utf-8")
    except Exception as e:
        tts_error = str(e)
        print(f"⚠️ TTS offline indisponível: {tts_error}")

    response_payload = {
        "event": "agent_response",
        "text": text,
        "audio_format": "wav",
        "audio_payload": audio_payload,
        "tts_error": tts_error,
        "end_call": end_call,
    }
    await websocket.send_text(json.dumps(response_payload))
    return response_payload
