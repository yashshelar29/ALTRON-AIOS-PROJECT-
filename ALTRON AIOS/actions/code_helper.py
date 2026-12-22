import os
import sys
import json
import re
import time
from pathlib import Path


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE_DIR         = get_base_dir()
API_CONFIG_PATH  = BASE_DIR / "config" / "api_keys.json"
PROJECTS_DIR     = Path.home() / "Desktop" / "JarvisProjects"
MODEL_NAME = "gemini-3.6-flash"


def _get_api_key() -> str:
    if API_CONFIG_PATH.exists():
        try:
            with open(API_CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                key = data.get("gemini_api_key", "").strip()
                if key:
                    return key
        except Exception:
            pass
    return os.getenv("GEMINI_API_KEY", "").strip()


def _get_model():
    import google.generativeai as genai
    api_key = _get_api_key()
    if not api_key:
        raise ValueError("Gemini API key is missing from config/api_keys.json")
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(MODEL_NAME)


def _strip_fences(text: str) -> str:
    """Smartly extracts code blocks from inside markdown formatting."""
    text = text.strip()
    # Search for content specifically inside triple backticks
    match = re.search(r"```[a-zA-Z]*\n(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    
    # Fallback: just strip raw backticks from the edges if regex missed
    text = re.sub(r"^```[a-zA-Z]*\r?\n?", "", text)
    text = re.sub(r"\r?\n?```\s*$", "", text)
    return text.strip()


def _save_generated_code(code: str, filename: str = "generated_code.py") -> Path:
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    file_path = PROJECTS_DIR / filename
    file_path.write_text(code, encoding="utf-8")
    return file_path


def _write_code_action(prompt: str, language: str = "python", file_name: str = "") -> str:
    try:
        model = _get_model()
        sys_prompt = (
            f"You are ALTRON, an expert software developer. Write clean, complete, production-ready "
            f"code in {language}. Output ONLY valid code without conversational filler."
        )
        response = model.generate_content(f"{sys_prompt}\n\nRequest: {prompt}")
        code = _strip_fences(response.text)

        ext = ".c" if "c" in language.lower() else (".cpp" if "c++" in language.lower() else ".py")
        out_name = file_name or f"code_{int(time.time())}{ext}"
        saved_path = _save_generated_code(code, out_name)

        return f"Code generated successfully and saved to {saved_path}.\n\nCode snippet ready."
    except Exception as e:
        return f"Failed to generate code: {e}"


def code_helper(*args, **kwargs) -> str:
    payload = {}
    if args and isinstance(args[0], dict):
        payload.update(args[0])
    payload.update(kwargs)

    if "parameters" in payload and isinstance(payload["parameters"], dict):
        payload.update(payload.pop("parameters"))

    prompt = str(payload.get("prompt") or payload.get("description") or payload.get("query") or "").strip()
    language = str(payload.get("language") or "python").strip()
    file_name = str(payload.get("output_path") or "").strip()

    if not prompt:
        for arg in args:
            if isinstance(arg, str) and arg.strip():
                prompt = arg.strip()
                break

    user_query = prompt or "Write a sample python program"
    return _write_code_action(prompt=user_query, language=language, file_name=file_name)