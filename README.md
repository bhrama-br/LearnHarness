# Voice Reservation AI

This Python project implements a voice-based AI attendant for restaurant reservations. It listens to the user through the microphone, transcribes speech, communicates over WebSocket, checks/creates/cancels reservations, and replies with offline voice using Piper.

## Current Features

- FastAPI WebSocket server in `server.py`.
- Microphone test client in `client.py`.
- Speech transcription with Faster-Whisper.
- Offline TTS with Piper, without relying on a cloud service for speech output.
- Language selection at the beginning of the call:
  - Brazilian Portuguese
  - European Portuguese
  - American English
- Local Piper voices for all three languages in `models/piper/`.
- White-label agent configuration loaded from `booking-whitelabel`.
- Voice-based reservation creation.
- Reservation cancellation by reservation number or email.
- Availability lookup based on table capacity.
- Unique reservation code generation.
- Reservation code spelling, for example: `E D B X A S D 3`.
- Repeating the last reservation code within the same call.
- Natural date and time parsing, for example: `August 7 at 8 PM`.
- Improved parsers for:
  - times such as `20 hours`, `20h`, `21 and 30`, `19h30`;
  - phone numbers dictated with pauses or commas;
  - spoken emails such as `paulo at gmail dot com`;
  - imperfect transcriptions such as `pauloarrobagmail.com` or `pauloarrobaguemeio.com`.

## Main Files

### `server.py`

FastAPI/WebSocket call orchestrator. It:

- exposes the WebSocket endpoint `ws://127.0.0.1:8000/ws/call`;
- receives audio as 16 kHz PCM;
- calls the voice, understanding, and harness modules;
- sends text and audio back to the client.

### `voice_agent/`

Internal agent modules:

- `audio.py`: Faster-Whisper transcription and Piper TTS;
- `config.py`: environment variables and language configuration;
- `dialogue.py`: optional Ollama-powered natural call-center dialogue rewriting;
- `harness.py`: reservation/cancellation flow, confirmation, and endpoint calls;
- `http_client.py`: HTTP calls and endpoint response normalization;
- `ollama_understanding.py`: optional Ollama-based understanding layer;
- `parsers.py`: email, phone, date, time, party size, language, and end-call parsing;
- `transcript_log.py`: structured logs for each call;
- `turn_response.py`: structured turn response object used between harness and server.

### `client.py`

Local client for testing calls through the microphone. It:

- connects to the server WebSocket;
- listens to the microphone;
- automatically detects speech and silence;
- sends audio to the server;
- receives the AI response;
- plays the returned audio.

### `test.py`

Older example file with an idea for a local Ollama agent using tool calls. The current main flow is in `server.py`, `client.py`, and `voice_agent/`.

### `booking-whitelabel/`

Next.js white-label dashboard used to configure the reservation agent, fields, prompts, messages, and external endpoints.

### `restaurant-booking/`

Example Next.js restaurant booking app. It exposes real endpoints for availability, reservation creation, and cancellation.

## Requirements

- macOS, Windows, or Linux
- Python 3
- Piper installed and available in the terminal as `piper`
- Piper models in `models/piper/`
- Working microphone
- Python dependencies installed
- Ollama, if you want the optional understanding/dialogue layers

Python dependencies used by the project:

- `fastapi`
- `uvicorn`
- `faster-whisper`
- `numpy`
- `websockets`
- `sounddevice`
- `soundfile`

## Install Python Dependencies

From the project folder:

```bash
cd /Users/bramante/Documents/IA
python3 -m pip install -r requirements.txt
```

`sounddevice` accesses the microphone and audio output portably across macOS, Windows, and Linux. In most cases, installing via `pip` is enough.

If Linux is missing system audio libraries, install PortAudio and try again:

```bash
sudo apt install portaudio19-dev python3-dev
python3 -m pip install sounddevice
```

On Windows, use:

```powershell
py -m pip install -r requirements.txt
```

## Piper Voice Models

The expected models are organized like this:

```text
models/piper/pt_BR-faber-medium.onnx
models/piper/pt_BR-faber-medium.onnx.json
models/piper/pt_PT-tugao-medium.onnx
models/piper/pt_PT-tugao-medium.onnx.json
models/piper/en_US-lessac-medium.onnx
models/piper/en_US-lessac-medium.onnx.json
```

By default, `server.py` uses these paths. To override them, set environment variables:

```bash
export PIPER_MODEL_PT_BR="models/piper/pt_BR-faber-medium.onnx"
export PIPER_MODEL_PT_PT="models/piper/pt_PT-tugao-medium.onnx"
export PIPER_MODEL_EN_US="models/piper/en_US-lessac-medium.onnx"
```

If the Piper executable is not in your `PATH`, set:

```bash
export PIPER_EXECUTABLE="/path/to/piper"
```

## Ollama Understanding

The server can use Ollama as an optional understanding layer for transcriptions. In this mode, Ollama does not create or cancel reservations directly: it only suggests intent and fields in JSON, and the harness validates everything before calling endpoints.

To enable it:

```bash
export USE_OLLAMA_UNDERSTANDING=1
export OLLAMA_URL="http://localhost:11434/api/chat"
export OLLAMA_MODEL="llama3.2"
export OLLAMA_MIN_CONFIDENCE="0.45"
```

If Ollama is off or returns an error, the server falls back to the harness rule-based understanding.

## Natural Dialogue With Ollama

The server can also use Ollama to rewrite harness responses into more natural call-center speech. This layer does not decide fields, create reservations, or cancel reservations: it only transforms a technical harness response into a more human spoken sentence.

To enable it:

```bash
export USE_OLLAMA_DIALOGUE=1
export OLLAMA_DIALOGUE_MODEL="llama3.2"
export DIALOGUE_STYLE="call_center_pt_br"
export MAX_DIALOGUE_SENTENCES=2
export ENABLE_MICRO_ACKS=1
```

Example: the configured question `What contact phone number should I use?` can become `Perfect. What contact phone number can I write down?`. If Ollama fails, the server uses the original white-label text.

## Confirmation and Transcripts

Before creating a reservation, the harness confirms the interpreted data with the customer. To disable this step in a test environment:

```bash
export REQUIRE_BOOKING_CONFIRMATION=0
```

Each call saves a structured JSON file with language, agent, transcriptions, Ollama understanding, filled fields, raw harness response, natural response, and sent response. By default, files are stored in:

```text
data/transcripts/
```

To change it:

```bash
export TRANSCRIPT_LOG_DIR="data/transcripts"
```

## Simulation Tests

To validate the harness without using the microphone or loading the real Whisper model:

```bash
python3 -m unittest tests/test_harness_simulation.py
```

## How To Run

Start the example restaurant app in one terminal:

```bash
cd /Users/bramante/Documents/IA/restaurant-booking
npm run dev
```

Start the white-label dashboard in another terminal:

```bash
cd /Users/bramante/Documents/IA/booking-whitelabel
npm run dev
```

The white-label dashboard runs on:

```text
http://localhost:3001
```

Start the voice server from the project root:

```bash
cd /Users/bramante/Documents/IA
WHITELABEL_AGENT_CONFIG_URL="http://localhost:3001/api/agents/1/config" python3 server.py
```

With natural Ollama dialogue enabled:

```bash
cd /Users/bramante/Documents/IA
USE_OLLAMA_DIALOGUE=1 \
WHITELABEL_AGENT_CONFIG_URL="http://localhost:3001/api/agents/1/config" \
python3 server.py
```

In another terminal, run the voice client:

```bash
cd /Users/bramante/Documents/IA
python3 client.py
```

The client connects to the server and listens automatically. It starts sending audio when it detects speech and sends `stop_speaking` after a short period of silence.

If the microphone cuts off too early or picks up noise as speech, calibrate it:

```bash
export VOICE_THRESHOLD=450
export END_SILENCE_SECONDS=0.9
export START_VOICE_CHUNKS=2
export MAX_TURN_SECONDS=20
python3 client.py
```

To use the old push-to-talk mode:

```bash
MANUAL_PUSH_TO_TALK=1 python3 client.py
```

## User Flow

1. The server asks for the language.
2. The user answers, for example: `Brazilian Portuguese`.
3. The AI asks whether the user wants to create or cancel a reservation.
4. For a reservation, it asks for the configured white-label fields, usually:
   - name;
   - phone number;
   - email;
   - number of people;
   - date;
   - time.
5. Before creating the reservation, the AI confirms the interpreted data.
6. After confirmation, it creates the reservation and spells the reservation code.
7. If the user asks to repeat the code, it repeats the last code from the same call.
8. For cancellation, the user can provide the configured cancellation fields, usually the reservation code.

## Speech Examples

### Create a Reservation

```text
I want to book a table.
Paulo Silva.
Four people.
August 8.
8 PM.
paulo at gmail dot com.
9, 2, 6, 6, 8, 1, 0, 5, 6.
```

Expected response:

```text
Reservation confirmed for August 8 at 8 PM, for 4 people. Your reservation number is E D B X A S D 3; please keep this number in case you need to cancel.
```

### Repeat Reservation Number

```text
Can you repeat the reservation number?
```

Expected response:

```text
Sure. Your reservation number is E D B X A S D 3.
```

### Cancel a Reservation

```text
I want to cancel a reservation.
E D B X A S D 3.
```

Or, depending on the configured cancellation fields:

```text
I want to cancel a reservation.
paulo at gmail dot com.
```

## Validate Syntax

```bash
python3 -m py_compile client.py server.py voice_agent/*.py
```

## Check Whether Port 8000 Is Free

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
```

If the port is occupied, stop the old process before running `python3 server.py`.

## Important Notes

- The `User said` line in the terminal shows the raw Whisper transcription. Even if it looks like `pauloarrobagmail.com`, the server can normalize it internally to `paulo@gmail.com`.
- The reservation code can only be repeated during the same call in which it was created.
- The white-label configuration controls the questions, fields, language messages, and external endpoints.
- Ollama understanding and Ollama dialogue are optional and have separate responsibilities.
- If Ollama fails, the harness still works with deterministic rules and white-label templates.

## Quick Commands

Server:

```bash
cd /Users/bramante/Documents/IA
WHITELABEL_AGENT_CONFIG_URL="http://localhost:3001/api/agents/1/config" python3 server.py
```

Server with natural dialogue:

```bash
cd /Users/bramante/Documents/IA
USE_OLLAMA_DIALOGUE=1 \
WHITELABEL_AGENT_CONFIG_URL="http://localhost:3001/api/agents/1/config" \
python3 server.py
```

Client:

```bash
cd /Users/bramante/Documents/IA
python3 client.py
```

Validation:

```bash
cd /Users/bramante/Documents/IA
python3 -m py_compile client.py server.py voice_agent/*.py
python3 -m unittest tests/test_harness_simulation.py
```
