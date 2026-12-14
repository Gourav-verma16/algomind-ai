"""Provider-independent access to a language model."""

import time
from collections import defaultdict, deque

import requests

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/"
    "models/{}:generateContent"
)


class AIError(Exception):
    """An AI failure with a message that is safe to show to the user."""

    def __init__(self, message, status=503):
        super().__init__(message)
        self.status = status


def post_json(url, body, timeout, headers=None):
    try:
        response = requests.post(
            url, json=body, headers=headers, timeout=timeout
        )
    except requests.Timeout:
        raise AIError("The AI service took too long to reply. Try again.")
    except requests.RequestException:
        raise AIError("Could not reach the AI service. Check your connection.")

    if response.status_code == 429:
        raise AIError(
            "The AI provider's rate limit was reached. Try again later.", 429
        )
    if response.status_code in (401, 403):
        raise AIError("The AI provider rejected the API key.")
    if response.status_code == 404:
        raise AIError("The configured AI model was not found.")
    if not response.ok:
        raise AIError("The AI provider returned an error.")
    try:
        return response.json()
    except ValueError:
        raise AIError("The AI provider sent an unreadable reply.")


class GeminiProvider:
    def __init__(self, api_key, model, timeout):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.name = f"Gemini ({model})"

    def generate(self, system, messages, json_mode=False):
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [
                {
                    "role": "model" if m["role"] == "assistant" else "user",
                    "parts": [{"text": m["content"]}],
                }
                for m in messages
            ],
        }
        if json_mode:
            body["generationConfig"] = {"responseMimeType": "application/json"}
        data = post_json(
            GEMINI_URL.format(self.model),
            body,
            self.timeout,
            headers={"x-goog-api-key": self.api_key},
        )
        try:
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(
                p.get("text", "") for p in parts if not p.get("thought")
            )
        except (KeyError, IndexError, TypeError, AttributeError):
            raise AIError("The AI provider returned no answer.")


class OllamaProvider:
    def __init__(self, base_url, model, timeout):
        self.url = base_url.rstrip("/") + "/api/chat"
        self.model = model
        self.timeout = timeout
        self.name = f"Ollama ({model})"

    def generate(self, system, messages, json_mode=False):
        body = {
            "model": self.model,
            "stream": False,
            "messages": [{"role": "system", "content": system}, *messages],
        }
        if json_mode:
            body["format"] = "json"
        data = post_json(self.url, body, self.timeout)
        try:
            return str(data["message"]["content"])
        except (KeyError, TypeError):
            raise AIError("Ollama returned no answer.")


class AIService:
    def __init__(self, provider, requests_per_minute=15):
        self.provider = provider
        self.limit = requests_per_minute
        self.recent = defaultdict(deque)

    @property
    def available(self):
        return self.provider is not None

    @property
    def name(self):
        return self.provider.name if self.provider else None

    def check_rate_limit(self, learner_id):
        """Simple in-memory limit that protects a free-tier quota."""
        now = time.monotonic()
        calls = self.recent[learner_id]
        while calls and now - calls[0] > 60:
            calls.popleft()
        if len(calls) >= self.limit:
            raise AIError(
                "Too many AI requests. Wait a minute and try again.", 429
            )
        calls.append(now)

    def generate(self, system, messages, json_mode=False):
        if not self.provider:
            raise AIError(
                "AI is not configured. Add GEMINI_API_KEY to your .env file "
                "or set AI_PROVIDER=ollama, then restart the app."
            )
        text = self.provider.generate(system, messages, json_mode).strip()
        if not text:
            raise AIError("The AI provider returned an empty answer.")
        return text


def create_ai_service(config):
    provider = None
    timeout = config["AI_TIMEOUT_SECONDS"]
    if config["AI_PROVIDER"] == "gemini" and config["GEMINI_API_KEY"]:
        provider = GeminiProvider(
            config["GEMINI_API_KEY"], config["GEMINI_MODEL"], timeout
        )
    elif config["AI_PROVIDER"] == "ollama":
        provider = OllamaProvider(
            config["OLLAMA_URL"], config["OLLAMA_MODEL"], timeout
        )
    return AIService(provider, config["AI_REQUESTS_PER_MINUTE"])
