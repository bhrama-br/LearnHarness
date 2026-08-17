import asyncio
import websockets
import json
import base64
import sounddevice as sd
import soundfile as sf
import io
import os
import time

# Configurações do Áudio do Microfone
CHANNELS = 1
RATE = 16000 # 16kHz é o padrão de áudio do Whisper e Telefonia
CHUNK = 1024
PING_INTERVAL = 30
PING_TIMEOUT = 120
VOICE_THRESHOLD = float(os.getenv("VOICE_THRESHOLD", "450"))
START_VOICE_CHUNKS = int(os.getenv("START_VOICE_CHUNKS", "2"))
END_SILENCE_SECONDS = float(os.getenv("END_SILENCE_SECONDS", "0.9"))
MAX_TURN_SECONDS = float(os.getenv("MAX_TURN_SECONDS", "20"))
MANUAL_PUSH_TO_TALK = os.getenv("MANUAL_PUSH_TO_TALK", "0").lower() in {"1", "true", "yes", "on"}

def audio_level(data: bytes) -> float:
    if not data:
        return 0.0
    samples = memoryview(data).cast("h")
    if not samples:
        return 0.0
    return sum(abs(sample) for sample in samples) / len(samples)

def play_audio_payload(audio_payload):
    audio_bytes = base64.b64decode(audio_payload)
    audio_data, sample_rate = sf.read(io.BytesIO(audio_bytes), dtype="int16", always_2d=True)
    sd.play(audio_data, sample_rate)
    sd.wait()

async def receive_agent_response(websocket):
    response = await websocket.recv()
    data = json.loads(response)

    if data.get("event") == "agent_response":
        print(f"\n🔊 Resposta recebida da IA: {data['text']}")
        if data.get("audio_payload"):
            await asyncio.to_thread(play_audio_payload, data["audio_payload"])
        elif data.get("tts_error"):
            print(f"⚠️ Áudio offline indisponível: {data['tts_error']}")

    return data

async def record_turn_automatically(websocket):
    print("\n🎧 Ouvindo... fale quando quiser. Ctrl+C para sair.")
    speaking = False
    voiced_chunks = 0
    last_voice_at = None
    turn_started_at = None

    with sd.RawInputStream(samplerate=RATE, channels=CHANNELS, dtype="int16", blocksize=CHUNK) as stream:
        while True:
            data, overflowed = await asyncio.to_thread(stream.read, CHUNK)
            audio_bytes = bytes(data)
            if overflowed:
                print("⚠️ Alguns frames de áudio foram perdidos durante a gravação.")

            level = audio_level(audio_bytes)
            has_voice = level >= VOICE_THRESHOLD
            now = time.monotonic()

            if has_voice:
                voiced_chunks += 1
                last_voice_at = now
            else:
                voiced_chunks = 0 if not speaking else voiced_chunks

            if not speaking:
                if voiced_chunks >= START_VOICE_CHUNKS:
                    speaking = True
                    turn_started_at = now
                    print("🔴 Voz detectada. Gravando...")
                else:
                    await asyncio.sleep(0.01)
                    continue

            payload = {
                "event": "media",
                "media": {"payload": base64.b64encode(audio_bytes).decode("utf-8")},
            }
            await websocket.send(json.dumps(payload))

            silence_elapsed = (now - last_voice_at) if last_voice_at else 0
            turn_elapsed = (now - turn_started_at) if turn_started_at else 0
            if speaking and (silence_elapsed >= END_SILENCE_SECONDS or turn_elapsed >= MAX_TURN_SECONDS):
                print("⏹️ Silêncio detectado. Enviando fala para a IA...")
                await websocket.send(json.dumps({"event": "stop_speaking"}))
                return

            await asyncio.sleep(0.01)

async def record_turn_manually(websocket):
    input("\n[Pressione ENTER para falar ou Ctrl+C para sair]...")
    print("🔴 Gravando... Fale agora! (Pressione ENTER novamente para parar)")

    recording = True

    def stop_check():
        input()
        nonlocal recording
        recording = False

    asyncio.create_task(asyncio.to_thread(stop_check))

    with sd.RawInputStream(samplerate=RATE, channels=CHANNELS, dtype="int16", blocksize=CHUNK) as stream:
        while recording:
            data, overflowed = await asyncio.to_thread(stream.read, CHUNK)
            if overflowed:
                print("⚠️ Alguns frames de áudio foram perdidos durante a gravação.")

            payload = {
                "event": "media",
                "media": {"payload": base64.b64encode(bytes(data)).decode("utf-8")}
            }
            await websocket.send(json.dumps(payload))
            await asyncio.sleep(0.01)

    print("⏹️ Gravação finalizada. Enviando sinal de término...")
    await websocket.send(json.dumps({"event": "stop_speaking"}))

async def test_call():
    uri = "ws://127.0.0.1:8000/ws/call"
    
    async with websockets.connect(uri, ping_interval=PING_INTERVAL, ping_timeout=PING_TIMEOUT) as websocket:
        print("✅ Conectado ao Servidor do Agente via WebSocket!")
        initial_response = await receive_agent_response(websocket)
        if initial_response.get("end_call"):
            return

        while True:
            if MANUAL_PUSH_TO_TALK:
                await record_turn_manually(websocket)
            else:
                await record_turn_automatically(websocket)

            # Aguarda a resposta do servidor FastAPI (Agente)
            agent_response = await receive_agent_response(websocket)
            if agent_response.get("end_call"):
                print("Ligação finalizada.")
                return

if __name__ == "__main__":
    try:
        asyncio.run(test_call())
    except KeyboardInterrupt:
        print("\nSessão de teste finalizada.")
    except websockets.exceptions.ConnectionClosedError as error:
        print(f"\nConexão encerrada pelo servidor: {error}")
    except websockets.exceptions.ConnectionClosedOK:
        print("\nLigação finalizada.")