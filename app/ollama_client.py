import hashlib
import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from app.config import (LLM_PROVIDER, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL,
                        OLLAMA_BASE_URL, OLLAMA_MODEL, CACHE_TTL_SECONDS)
from app.store import get_cached_response, save_cached_response

class OllamaError(RuntimeError):
    pass

def chat(messages: list[dict], model: str | None = None) -> str:
    """Chat through a hosted OpenAI-compatible API or optional local Ollama; cache successful replies."""
    selected_model = model or (OLLAMA_MODEL if LLM_PROVIDER == "ollama" else LLM_MODEL)
    cache_material = json.dumps({"provider": LLM_PROVIDER, "base": LLM_BASE_URL if LLM_PROVIDER != "ollama" else OLLAMA_BASE_URL,
                                 "model": selected_model, "messages": messages}, sort_keys=True, ensure_ascii=False)
    cache_key = hashlib.sha256(cache_material.encode("utf-8")).hexdigest()
    cached = get_cached_response(cache_key)
    if cached is not None:
        return cached

    if LLM_PROVIDER == "ollama":
        url = f"{OLLAMA_BASE_URL}/api/chat"
        payload = {"model": selected_model, "messages": messages, "stream": False}
        headers = {"Content-Type": "application/json"}
    elif LLM_PROVIDER in {"openai", "openai-compatible"}:
        if not LLM_API_KEY:
            raise OllamaError("Cloud model API key is not configured. Set LLM_API_KEY in your hosting environment.")
        url = f"{LLM_BASE_URL}/chat/completions"
        payload = {"model": selected_model, "messages": messages, "temperature": 0.4}
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {LLM_API_KEY}"}
    else:
        raise OllamaError("Unsupported LLM_PROVIDER. Use openai or ollama.")

    request = Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urlopen(request, timeout=180) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise OllamaError(f"Model provider returned HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise OllamaError("Cannot reach the configured model provider. Check its URL and network access.") from exc
    except (ValueError, KeyError) as exc:
        raise OllamaError("Model provider returned an invalid response.") from exc

    if LLM_PROVIDER == "ollama":
        content = data.get("message", {}).get("content")
    else:
        choices = data.get("choices") or []
        content = choices[0].get("message", {}).get("content") if choices else None
    if not isinstance(content, str):
        raise OllamaError("Model provider response did not contain message content.")
    save_cached_response(cache_key, content, CACHE_TTL_SECONDS)
    return content
