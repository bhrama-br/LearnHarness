import requests
import json

OLLAMA_URL = "http://localhost:11434/api/chat"

# Ferramentas locais do seu sistema de agendamento
def verificar_horarios(data: str):
    # Consulta seu banco de dados local (ex: PostgreSQL/SQLite)
    return ["09:00", "14:00", "16:30"]

def agendar_consulta(nome: str, data: str, horario: str):
    # Insere no seu sistema de agendamento
    return {"status": "sucesso", "mensagem": f"Agendado para {nome} dia {data} às {horario}"}

# Definição das ferramentas no formato JSON Schema
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "verificar_horarios",
            "description": "Consulta os horários livres em uma data (YYYY-MM-DD)",
            "parameters": {
                "type": "object",
                "properties": {"data": {"type": "string"}},
                "required": ["data"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "agendar_consulta",
            "description": "Cria um agendamento no sistema",
            "parameters": {
                "type": "object",
                "properties": {
                    "nome": {"type": "string"},
                    "data": {"type": "string"},
                    "horario": {"type": "string"}
                },
                "required": ["nome", "data", "horario"]
            }
        }
    }
]

class LocalAgentHarness:
    def __init__(self):
        self.messages = [
            {
                "role": "system",
                "content": "Você é um atendente de telefone objetivo. Responda em no máximo 2 frases. Use as ferramentas para consultar e agendar."
            }
        ]

    def process_speech_text(self, text: str) -> str:
        self.messages.append({"role": "user", "content": text})

        payload = {
            "model": "llama3.2",
            "messages": self.messages,
            "tools": TOOLS_SCHEMA,
            "stream": False
        }

        response = requests.post(OLLAMA_URL, json=payload).json()
        message = response["message"]

        # Verifica se o Ollama solicitou chamada de função
        if "tool_calls" in message and message["tool_calls"]:
            for tool in message["tool_calls"]:
                fn_name = tool["function"]["name"]
                fn_args = tool["function"]["arguments"]

                if fn_name == "verificar_horarios":
                    res = verificar_horarios(**fn_args)
                elif fn_name == "agendar_consulta":
                    res = agendar_consulta(**fn_args)

                # Registra a execução da tool no histórico
                self.messages.append(message)
                self.messages.append({
                    "role": "tool",
                    "content": json.dumps(res)
                })

                # Faz nova chamada ao Ollama para gerar a resposta final falada
                final_payload = {"model": "llama3.2", "messages": self.messages, "stream": False}
                final_res = requests.post(OLLAMA_URL, json=final_payload).json()
                return final_res["message"]["content"]

        self.messages.append(message)
        return message["content"]