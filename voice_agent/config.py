import os

PIPER_EXECUTABLE = os.getenv("PIPER_EXECUTABLE", "piper")
MAX_STT_CONCURRENCY = int(os.getenv("MAX_STT_CONCURRENCY", "2"))
MAX_TTS_CONCURRENCY = int(os.getenv("MAX_TTS_CONCURRENCY", "2"))
WS_PING_INTERVAL = int(os.getenv("WS_PING_INTERVAL", "30"))
WS_PING_TIMEOUT = int(os.getenv("WS_PING_TIMEOUT", "120"))
WHITELABEL_AGENT_CONFIG_URL = os.getenv("WHITELABEL_AGENT_CONFIG_URL", "")
USE_OLLAMA_UNDERSTANDING = os.getenv("USE_OLLAMA_UNDERSTANDING", "0").lower() in {"1", "true", "yes", "on"}
USE_OLLAMA_DIALOGUE = os.getenv("USE_OLLAMA_DIALOGUE", "0").lower() in {"1", "true", "yes", "on"}
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
OLLAMA_DIALOGUE_MODEL = os.getenv("OLLAMA_DIALOGUE_MODEL", OLLAMA_MODEL)
OLLAMA_MIN_CONFIDENCE = float(os.getenv("OLLAMA_MIN_CONFIDENCE", "0.45"))
DIALOGUE_STYLE = os.getenv("DIALOGUE_STYLE", "call_center_pt_br")
MAX_DIALOGUE_SENTENCES = int(os.getenv("MAX_DIALOGUE_SENTENCES", "2"))
ENABLE_MICRO_ACKS = os.getenv("ENABLE_MICRO_ACKS", "1").lower() in {"1", "true", "yes", "on"}
REQUIRE_BOOKING_CONFIRMATION = os.getenv("REQUIRE_BOOKING_CONFIRMATION", "1").lower() in {"1", "true", "yes", "on"}
TRANSCRIPT_LOG_DIR = os.getenv("TRANSCRIPT_LOG_DIR", "data/transcripts")
LANGUAGE_SELECTION_MESSAGE = os.getenv(
    "LANGUAGE_SELECTION_MESSAGE",
    "Olá. Antes de começar, prefere falar em Português do Brasil, Português de Portugal ou Inglês?",
)
LANGUAGE_CONFIGS = {
    "pt_br": {
        "name": "Português do Brasil",
        "whisper_language": "pt",
        "piper_model_path": os.getenv("PIPER_MODEL_PT_BR", "models/piper/pt_BR-faber-medium.onnx"),
    },
    "pt_pt": {
        "name": "Português de Portugal",
        "whisper_language": "pt",
        "piper_model_path": os.getenv("PIPER_MODEL_PT_PT", "models/piper/pt_PT-tugao-medium.onnx"),
    },
    "en_us": {
        "name": "American English",
        "whisper_language": "en",
        "piper_model_path": os.getenv("PIPER_MODEL_EN_US", "models/piper/en_US-lessac-medium.onnx"),
    },
}
