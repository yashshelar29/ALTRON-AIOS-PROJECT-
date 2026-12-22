import json
import logging
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional
from actions.screen_processor import screen_process

logger = logging.getLogger("openrouter_client")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(levelname)s] %(name)s: %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


def _get_base_dir() -> Path:
    return Path(__file__).resolve().parent


BASE_DIR = _get_base_dir()
CONFIG_FILE = BASE_DIR / "config" / "api_keys.json"

FREE_MODELS = [
    "openrouter/free",
    "openai/gpt-oss-120b:free",
    "google/gemini-2.0-flash-exp:free",
]


class OpenRouterClient:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or self._load_api_key()
        self.cooldowns: Dict[str, float] = {}

    def _load_api_key(self) -> str:
        if CONFIG_FILE.exists():
            try:
                data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                key = data.get("openrouter_api_key", "").strip()
                if key:
                    return key
            except Exception:
                pass
        return os.getenv("OPENROUTER_API_KEY", "").strip()

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        api_key = self.api_key or self._load_api_key()
        if not api_key:
            return ""

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://pccoer-aios-altron.local",
            "X-Title": "PCCOER AIOS ALTRON",
        }

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        for model in FREE_MODELS:
            payload = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }

            try:
                req = urllib.request.Request(
                    "https://openrouter.ai/api/v1/chat/completions",
                    data=json.dumps(payload).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )

                with urllib.request.urlopen(req, timeout=10) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
                    choices = res_data.get("choices", [])
                    if choices:
                        response_text = choices[0].get("message", {}).get("content", "").strip()
                        return response_text

            except Exception:
                continue

        return ""

    def chat(
        self,
        prompt: str = "",
        messages: Optional[List[Dict[str, str]]] = None,
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> str:
        query_text = prompt
        if messages:
            user_parts = [msg.get("content", "") for msg in messages if msg.get("role", "") == "user"]
            query_text = " ".join(user_parts) if user_parts else prompt

        query_lower = query_text.lower()
        player = kwargs.get("player")

        # Intercept screen and camera commands
        if "what's on my screen" in query_lower or "look at my screen" in query_lower:
            print("[OpenRouterClient] 🖥️ Triggering screen analysis...")
            screen_process({"angle": "screen", "text": query_text}, player=player)
            reply = "Analyzing your screen now, sir."
            return reply

        elif "look at this" in query_lower or "what is this" in query_lower:
            print("[OpenRouterClient] 📷 Triggering camera analysis...")
            screen_process({"angle": "camera", "text": query_text}, player=player)
            reply = "Analyzing camera feed now, sir."
            return reply

        # Default chat flow
        if messages:
            sys_p = system_prompt
            user_parts = []
            for msg in messages:
                role = msg.get("role", "")
                content = msg.get("content", "")
                if role == "system" and not sys_p:
                    sys_p = content
                elif role == "user":
                    user_parts.append(content)
            final_prompt = "\n".join(user_parts) if user_parts else prompt
            return self.generate(prompt=final_prompt, system_prompt=sys_p)

        return self.generate(prompt=prompt, system_prompt=system_prompt)


client = OpenRouterClient()


def query_openrouter(prompt: str, system_prompt: Optional[str] = None) -> str:
    return client.generate(prompt, system_prompt=system_prompt)