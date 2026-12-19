import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from app.config import OLLAMA_BASE_URL, OLLAMA_MODEL

class OllamaError(RuntimeError):
    pass

def chat(messages: list[dict], model: str = OLLAMA_MODEL) -> str:
    """Send a chat request to the local Ollama server; no cloud fallback."""
    payload = json.dumps({"model":model,"messages":messages,"stream":False}).encode()
    request = Request(f"{OLLAMA_BASE_URL.rstrip('/')}/api/chat", data=payload,
                      headers={"Content-Type":"application/json"}, method="POST")
    try:
        with urlopen(request, timeout=180) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (URLError, HTTPError, TimeoutError, OSError) as exc:
        raise OllamaError("Cannot reach local Ollama. Start Ollama and pull a model first.") from exc
    except (ValueError, KeyError) as exc:
        raise OllamaError("Ollama returned an invalid response.") from exc
    content = data.get("message", {}).get("content")
    if not isinstance(content, str):
        raise OllamaError("Ollama response did not contain message content.")
    return content
