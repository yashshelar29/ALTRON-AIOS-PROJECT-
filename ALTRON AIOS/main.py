import asyncio
import threading
import json
import sys
import time
import traceback
from pathlib import Path

# PyQt and Floating HUD
from PyQt6.QtWidgets import QApplication

import sounddevice as sd
from google import genai
from google.genai import types
from ui import JarvisUI
from memory.memory_manager import (
    load_memory, update_memory, format_memory_for_prompt,
    should_extract_memory, extract_memory
)

# Optional RAG memory import
try:
    from memory.rag_memory import recall_memory
except ImportError:
    def recall_memory(query: str, top_k: int = 3) -> str:
        return ""

# Voice worker module
from voice_worker import VoiceWorker

# Action modules
from actions.file_processor    import file_processor
from actions.flight_finder     import flight_finder
from actions.open_app          import open_app
from actions.weather_report    import weather_action
from actions.send_message      import send_message
from actions.reminder          import reminder
from actions.computer_settings import computer_settings
from actions.youtube_video     import youtube_video
from actions.desktop           import desktop_control
from actions.browser_control   import browser_control
from actions.file_controller   import file_controller
from actions.code_helper       import code_helper
from actions.dev_agent         import dev_agent
from actions.web_search        import web_search as web_search_action
from actions.computer_control  import computer_control
from actions.game_updater      import game_updater
from actions.screen_processor import screen_process



def get_base_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR        = get_base_dir()
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"
PROMPT_PATH     = BASE_DIR / "core" / "prompt.txt"

LIVE_MODEL          = "gemini-2.5-flash-native-audio-preview-12-2025"
CHANNELS            = 1
SEND_SAMPLE_RATE    = 16000
RECEIVE_SAMPLE_RATE = 24000
CHUNK_SIZE          = 512


def _get_api_key() -> str:
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)["gemini_api_key"]


def _load_system_prompt() -> str:
    try:
        prompt_text = PROMPT_PATH.read_text(encoding="utf-8")
        prompt_text = prompt_text.replace("JARVIS", "ALTRON").replace("Jarvis", "ALTRON")
        return prompt_text
    except Exception:
        return (
            "You are ALTRON, an advanced, autonomous AI system. "
            "Your name is ALTRON. Always identify yourself as ALTRON. "
            "Be concise, direct, and always use provided tools when necessary."
        )


_last_memory_input = ""


def _update_memory_async(user_text: str, jarvis_text: str) -> None:
    global _last_memory_input

    user_text   = (user_text   or "").strip()
    jarvis_text = (jarvis_text or "").strip()

    if len(user_text) < 5 or user_text == _last_memory_input:
        return
    _last_memory_input = user_text

    try:
        api_key = _get_api_key()
        if not should_extract_memory(user_text, jarvis_text, api_key):
            return
        data = extract_memory(user_text, jarvis_text, api_key)
        if data:
            update_memory(data)
            print(f"[Memory] ✅ {list(data.keys())}")
    except Exception as e:
        if "429" not in str(e):
            print(f"[Memory] ⚠️ {e}")


TOOL_DECLARATIONS = [
    {
        "name": "open_app",
        "description": "Opens any application on the Windows computer.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "app_name": {"type": "STRING", "description": "Exact name of the application"}
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "web_search",
        "description": "Searches the web for any information.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query":  {"type": "STRING", "description": "Search query"},
                "mode":   {"type": "STRING", "description": "search (default) or compare"},
                "items":  {"type": "ARRAY", "items": {"type": "STRING"}, "description": "Items to compare"},
                "aspect": {"type": "STRING", "description": "price | specs | reviews"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "weather_report",
        "description": "Gives the weather report to user",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "city": {"type": "STRING", "description": "City name"}
            },
            "required": ["city"]
        }
    },
    {
        "name": "send_message",
        "description": "Sends a text message via messaging platform.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "receiver":     {"type": "STRING", "description": "Recipient contact name"},
                "message_text": {"type": "STRING", "description": "The message to send"},
                "platform":     {"type": "STRING", "description": "Platform: WhatsApp, Telegram, etc."}
            },
            "required": ["receiver", "message_text", "platform"]
        }
    },
    {
        "name": "reminder",
        "description": "Sets a timed reminder using Windows Task Scheduler.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "date":    {"type": "STRING", "description": "Date in YYYY-MM-DD format"},
                "time":    {"type": "STRING", "description": "Time in HH:MM format (24h)"},
                "message": {"type": "STRING", "description": "Reminder message text"}
            },
            "required": ["date", "time", "message"]
        }
    },
    {
        "name": "youtube_video",
        "description": "Controls YouTube.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "play | summarize | get_info | trending"},
                "query":  {"type": "STRING", "description": "Search query"},
                "save":   {"type": "BOOLEAN", "description": "Save summary to Notepad"},
                "region": {"type": "STRING", "description": "Country code"},
                "url":    {"type": "STRING", "description": "Video URL"},
            },
            "required": []
        }
    },
    {
        "name": "screen_process",
        "description": "Captures and analyzes the screen or webcam image.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "angle": {"type": "STRING", "description": "'screen' or 'camera'"},
                "text":  {"type": "STRING", "description": "Question about the image"}
            },
            "required": ["text"]
        }
    },
    {
        "name": "computer_settings",
        "description": "Controls computer settings and volume/brightness.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "Action to perform"},
                "description": {"type": "STRING", "description": "Description"},
                "value":       {"type": "STRING", "description": "Value"}
            },
            "required": []
        }
    },
    {
        "name": "browser_control",
        "description": "Controls the web browser.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":   {"type": "STRING", "description": "go_to | search | click | type | scroll | close"},
                "url":      {"type": "STRING", "description": "URL"},
                "query":    {"type": "STRING", "description": "Query"},
                "selector": {"type": "STRING", "description": "CSS selector"},
                "text":     {"type": "STRING", "description": "Text"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "file_controller",
        "description": "Manages files and folders.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "Action type"},
                "path":        {"type": "STRING", "description": "Path"},
                "destination": {"type": "STRING", "description": "Destination"},
                "new_name":    {"type": "STRING", "description": "New name"},
                "content":     {"type": "STRING", "description": "Content"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "code_helper",
        "description": "Writes, edits, explains, or runs code.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "write | edit | explain | run"},
                "description": {"type": "STRING", "description": "Description"},
                "language":    {"type": "STRING", "description": "Language"},
                "output_path": {"type": "STRING", "description": "Output path"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "dev_agent",
        "description": "Builds complete projects from scratch.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "description":  {"type": "STRING", "description": "Project description"},
                "language":     {"type": "STRING", "description": "Language"},
                "project_name": {"type": "STRING", "description": "Optional project folder name"},
                "timeout":      {"type": "INTEGER", "description": "Execution timeout in seconds"},
            },
            "required": ["description"]
        }
    },
    {
        "name": "computer_control",
        "description": "Direct computer control.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "Action"},
                "text":        {"type": "STRING", "description": "Text"},
                "x":           {"type": "INTEGER", "description": "X coordinate"},
                "y":           {"type": "INTEGER", "description": "Y coordinate"},
                "button":      {"type": "STRING", "description": "Mouse button"},
                "keys":        {"type": "STRING", "description": "Hotkey combination"},
                "key":         {"type": "STRING", "description": "Single key"},
                "direction":   {"type": "STRING", "description": "Scroll direction"},
                "amount":      {"type": "INTEGER", "description": "Scroll amount"},
                "title":       {"type": "STRING", "description": "Window title"},
                "description": {"type": "STRING", "description": "Element description"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "game_updater",
        "description": "Handles Steam or Epic Games requests.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":    {"type": "STRING", "description": "Action"},
                "platform":  {"type": "STRING", "description": "Platform"},
                "game_name": {"type": "STRING", "description": "Game name"},
            },
            "required": []
        }
    },
    {
        "name": "flight_finder",
        "description": "Searches Google Flights.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "origin":      {"type": "STRING", "description": "Origin"},
                "destination": {"type": "STRING", "description": "Destination"},
                "date":        {"type": "STRING", "description": "Date"},
            },
            "required": ["origin", "destination", "date"]
        }
    },
    {
        "name": "file_processor",
        "description": "Processes uploaded files.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "file_path": {"type": "STRING", "description": "File path"},
                "action":    {"type": "STRING", "description": "Action"},
            },
            "required": []
        }
    },
    {
        "name": "shutdown_jarvis",
        "description": "Shuts down the assistant completely.",
        "parameters": {
            "type": "OBJECT",
            "properties": {},
        }
    },
    {
        "name": "save_memory",
        "description": "Save a personal fact to long-term memory.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "category": {"type": "STRING", "description": "Category"},
                "key":      {"type": "STRING", "description": "Key"},
                "value":    {"type": "STRING", "description": "Value"},
            },
            "required": ["category", "key", "value"]
        }
    },
]


class JarvisLive:

    def __init__(self, ui: JarvisUI):
        self.ui = ui
        self.session = None
        self._loop = None
        self._is_speaking = False
        self._speaking_lock = threading.Lock()

        # Initialize VoiceWorker
        self.voice_worker = VoiceWorker()
        self.audio_in_queue = None
        self.out_queue = None

        # Bind UI callbacks
        self.ui.on_text_command = self._on_text_command
        self.ui.on_refresh = self.restart_ALTRON
        if hasattr(self.ui, "window"):
            self.ui.window.on_refresh = self.restart_ALTRON

    def restart_ALTRON(self):
        """Safely resets audio queues and unlocks ALTRON if stuck."""
        print("[SYS] 🔄 Refreshing ALTRON...")
        self.set_speaking(False)

        if self.audio_in_queue:
            while not self.audio_in_queue.empty():
                try:
                    self.audio_in_queue.get_nowait()
                except Exception:
                    break

        if self.out_queue:
            while not self.out_queue.empty():
                try:
                    self.out_queue.get_nowait()
                except Exception:
                    break

        if hasattr(self.ui, "write_log"):
            self.ui.write_log("SYS: System refreshed & queues cleared.")
        elif hasattr(self.ui, "window") and hasattr(self.ui.window, "write_log"):
            self.ui.window.write_log("SYS: System refreshed & queues cleared.")

        print("[SYS] ✅ ALTRON refreshed successfully.")

    async def _safe_send_text(self, text: str):
        """Bulletproof helper to send text across any version of google-genai."""
        if not self.session:
            return
        try:
            await self.session.send_client_content(
                turns=types.Content(role="user", parts=[types.Part.from_text(text=text)]),
                turn_complete=True
            )
        except Exception:
            try:
                await self.session.send_client_content(
                    turns=[{"role": "user", "parts": [{"text": text}]}],
                    turn_complete=True
                )
            except Exception:
                await self.session.send(input=text, end_of_turn=True)

    async def _safe_send_audio(self, pcm_bytes: bytes):
        """Bulletproof helper to stream PCM audio across any version of google-genai."""
        if not self.session:
            return
        blob = types.Blob(data=pcm_bytes, mime_type=f"audio/pcm;rate={SEND_SAMPLE_RATE}")
        try:
            await self.session.send_realtime_input(audio=blob)
        except TypeError:
            try:
                await self.session.send_realtime_input(media=blob)
            except Exception:
                await self.session.send(input={"data": pcm_bytes, "mime_type": "audio/pcm"})
        except Exception:
            pass

    def _on_text_command(self, text: str):
        if not text.strip():
            return

        print(f"[UI] 💬 User text input: {text}")

        if not self._loop or not self.session:
            print("[ALTRON] ⚠️ Session not ready yet.")
            if hasattr(self.ui, "write_log"):
                self.ui.write_log("SYS: Connection not ready yet. Please wait...")
            return

        context = recall_memory(text, top_k=3)
        augmented_text = f"RECALLED MEMORIES:\n{context}\n\nUSER INPUT: {text}" if context else text

        async def _send():
            try:
                self.ui.set_state("THINKING")
                await self._safe_send_text(augmented_text)
            except Exception as e:
                print(f"[ALTRON] ❌ Failed to send text: {e}")
                if hasattr(self.ui, "write_log"):
                    self.ui.write_log(f"ERR: Failed to send text — {e}")

        asyncio.run_coroutine_threadsafe(_send(), self._loop)

    def set_speaking(self, value: bool):
        with self._speaking_lock:
            self._is_speaking = value
        if value:
            self.ui.set_state("SPEAKING")
        elif not getattr(self.ui, "muted", False):
            self.ui.set_state("LISTENING")

    def speak(self, text: str):
        # 1. Screen/UI par text bhejne ke liye (purana system)
        if self._loop and self.session:
            async def _send():
                try:
                    await self._safe_send_text(text)
                except Exception as e:
                    print(f"[ALTRON] ❌ Speak text send failed: {e}")
            asyncio.run_coroutine_threadsafe(_send(), self._loop)

        # 2. Hamari single aur thodi slow aawaz bulane ke liye
        from voice_worker import speak_text
        speak_text(text)

    def speak_error(self, tool_name: str, error: str):
        short = str(error)[:120]
        if hasattr(self.ui, "write_log"):
            self.ui.write_log(f"ERR: {tool_name} — {short}")
        self.speak(f"Sir, {tool_name} encountered an error. {short}")

    def _build_config(self) -> types.LiveConnectConfig:
        from datetime import datetime

        memory = load_memory()
        mem_str = format_memory_for_prompt(memory)
        sys_prompt = _load_system_prompt()

        now = datetime.now()
        time_str = now.strftime("%A, %B %d, %Y — %I:%M %p")
        time_ctx = (
            f"[CURRENT DATE & TIME]\n"
            f"Right now it is: {time_str}\n"
            f"Use this to calculate exact times for reminders.\n\n"
        )

        identity_instruction = (
            "[IDENTITY & LANGUAGE RULE]\n"
            "Your name is ALTRON. You are NOT JARVIS.\n"
            "Whenever asked for your name or identity, you must state that you are ALTRON.\n"
            "Always respond clearly in English unless explicitly asked to speak another language.\n\n"
        )

        parts = [identity_instruction, time_ctx]
        if mem_str:
            parts.append(mem_str)
        parts.append(sys_prompt)

        return types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            output_audio_transcription={},
            input_audio_transcription={},
            system_instruction="\n".join(parts),
            tools=[{"function_declarations": TOOL_DECLARATIONS}],
            session_resumption=types.SessionResumptionConfig(),
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name="Charon"
                    )
                )
            ),
        )

    async def _execute_tool(self, fc) -> types.FunctionResponse:
        name = fc.name
        args = dict(fc.args or {})

        print(f"[ALTRON] 🔧 {name} {args}")
        self.ui.set_state("THINKING")

        if name == "save_memory":
            category = args.get("category", "notes")
            key = args.get("key", "")
            value = args.get("value", "")
            if key and value:
                update_memory({category: {key: {"value": value}}})
                print(f"[Memory] 💾 save_memory: {category}/{key} = {value}")
            if not getattr(self.ui, "muted", False):
                self.ui.set_state("LISTENING")
            return types.FunctionResponse(
                id=fc.id, name=name,
                response={"result": "ok", "silent": True}
            )

        loop = asyncio.get_event_loop()
        result = "Done."

        try:
            if name == "open_app":
                r = await loop.run_in_executor(None, lambda: open_app(parameters=args, response=None, player=self.ui))
                result = r or f"Opened {args.get('app_name')}."

            elif name == "weather_report":
                r = await loop.run_in_executor(None, lambda: weather_action(parameters=args, player=self.ui))
                result = r or "Weather delivered."

            elif name == "browser_control":
                r = await loop.run_in_executor(None, lambda: browser_control(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "file_controller":
                r = await loop.run_in_executor(None, lambda: file_controller(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "send_message":
                r = await loop.run_in_executor(None, lambda: send_message(parameters=args, response=None, player=self.ui, session_memory=None))
                result = r or f"Message sent to {args.get('receiver')}."

            elif name == "reminder":
                r = await loop.run_in_executor(None, lambda: reminder(parameters=args, response=None, player=self.ui))
                result = r or "Reminder set."

            elif name == "youtube_video":
                r = await loop.run_in_executor(None, lambda: youtube_video(parameters=args, response=None, player=self.ui))
                result = r or "Done."

            elif name == "file_processor":
                if not args.get("file_path") and hasattr(self.ui, "current_file") and self.ui.current_file:
                    args["file_path"] = self.ui.current_file
                r = await loop.run_in_executor(
                    None,
                    lambda: file_processor(parameters=args, player=self.ui, speak=self.speak)
                )
                result = r or "Done."

            
            elif name == "screen_process":
                threading.Thread(
                    target=screen_process,
                    kwargs={"parameters": args, "response": None,
                            "player": self.ui, "session_memory": None},
                    daemon=True
                ).start()
                result = "Vision module activated."
            

            elif name == "computer_settings":
                r = await loop.run_in_executor(None, lambda: computer_settings(parameters=args, response=None, player=self.ui))
                result = r or "Done."

            elif name == "desktop_control":
                r = await loop.run_in_executor(None, lambda: desktop_control(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "code_helper":
                r = await loop.run_in_executor(None, lambda: code_helper(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "dev_agent":
                r = await loop.run_in_executor(None, lambda: dev_agent(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "web_search":
                r = await loop.run_in_executor(None, lambda: web_search_action(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "computer_control":
                r = await loop.run_in_executor(None, lambda: computer_control(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "game_updater":
                r = await loop.run_in_executor(None, lambda: game_updater(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "flight_finder":
                r = await loop.run_in_executor(None, lambda: flight_finder(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "shutdown_jarvis":
                if hasattr(self.ui, "write_log"):
                    self.ui.write_log("SYS: Shutdown requested.")
                self.speak("Goodbye, sir.")

                def _shutdown():
                    time.sleep(1)
                    import os
                    os._exit(0)

                threading.Thread(target=_shutdown, daemon=True).start()
            else:
                result = f"Unknown tool: {name}"

        except Exception as e:
            result = f"Tool '{name}' failed: {e}"
            traceback.print_exc()
            self.speak_error(name, e)

        if not getattr(self.ui, "muted", False):
            self.ui.set_state("LISTENING")

        print(f"[ALTRON] 📤 {name} → {str(result)[:80]}")

        return types.FunctionResponse(
            id=fc.id, name=name,
            response={"result": result}
        )

    async def _send_realtime(self):
        """Streams outgoing microphone audio chunks from out_queue to Gemini Live."""
        while True:
            chunk = await self.out_queue.get()
            try:
                await self._safe_send_audio(chunk)
            except Exception as e:
                print(f"[ALTRON] ❌ Audio stream error: {e}")
            finally:
                self.out_queue.task_done()

    async def _keep_alive(self):
        """Sends a microscopic empty audio frame every 25 seconds to keep connection alive."""
        while True:
            await asyncio.sleep(25)
            if self.session and not self._is_speaking and not getattr(self.ui, "muted", False):
                try:
                    empty_audio = b'\x00' * (CHUNK_SIZE * 2)
                    if self.out_queue and not self.out_queue.full():
                        self.out_queue.put_nowait(empty_audio)
                except Exception:
                    pass

    async def _listen_audio(self):
        print("[ALTRON] 🎤 Mic started")
        loop = asyncio.get_event_loop()

        def callback(indata, frames, time_info, status):
            with self._speaking_lock:
                altron_speaking = self._is_speaking
            if not altron_speaking and not getattr(self.ui, "muted", False):
                data = indata.tobytes()
                if self.out_queue and not self.out_queue.full():
                    loop.call_soon_threadsafe(
                        self.out_queue.put_nowait,
                        data
                    )

        try:
            with sd.InputStream(
                samplerate=SEND_SAMPLE_RATE,
                channels=CHANNELS,
                dtype="int16",
                blocksize=CHUNK_SIZE,
                callback=callback,
            ):
                print("[ALTRON] 🎤 Mic stream open")
                while True:
                    await asyncio.sleep(0.1)
        except Exception as e:
            print(f"[ALTRON] ❌ Mic error: {e}")
            raise

    async def _receive_audio(self):
        print("[ALTRON] 👂 Recv started")
        out_buf, in_buf = [], []

        try:
            while True:
                async for response in self.session.receive():

                    if response.server_content:
                        sc = response.server_content

                        if getattr(sc, "interrupted", False):
                            print("[ALTRON] ⚡ User interrupted — flushing audio queue")
                            while not self.audio_in_queue.empty():
                                try:
                                    self.audio_in_queue.get_nowait()
                                    self.audio_in_queue.task_done()
                                except Exception:
                                    break
                            self.set_speaking(False)
                            out_buf = []
                            continue

                        if sc.output_transcription and sc.output_transcription.text:
                            self.set_speaking(True)
                            txt = sc.output_transcription.text.strip()
                            if txt:
                                out_buf.append(txt)

                        if sc.input_transcription and sc.input_transcription.text:
                            txt = sc.input_transcription.text.strip()
                            if txt:
                                in_buf.append(txt)

                        if sc.turn_complete:
                            self.set_speaking(False)

                            full_in = " ".join(in_buf).strip()
                            if full_in and hasattr(self.ui, "write_log"):
                                self.ui.write_log(f"You: {full_in}")
                            in_buf = []

                            full_out = " ".join(out_buf).strip()
                            if full_out and hasattr(self.ui, "write_log"):
                                self.ui.write_log(f"ALTRON: {full_out}")
                            out_buf = []

                            if full_in and len(full_in) > 5:
                                threading.Thread(
                                    target=_update_memory_async,
                                    args=(full_in, full_out),
                                    daemon=True
                                ).start()

                    if response.data:
                        self.audio_in_queue.put_nowait(response.data)

                    if response.tool_call:
                        fn_responses = []
                        for fc in response.tool_call.function_calls:
                            print(f"[ALTRON] 📞 {fc.name}")
                            fr = await self._execute_tool(fc)
                            fn_responses.append(fr)
                        await self.session.send_tool_response(
                            function_responses=fn_responses
                        )

        except Exception as e:
            print(f"[ALTRON] ❌ Recv error: {e}")
            traceback.print_exc()
            raise

    async def _speaking_watchdog(self):
        """Auto-recovers UI state if stuck in SPEAKING mode."""
        last_chunk_time = time.time()
        while True:
            await asyncio.sleep(0.5)
            if self._is_speaking:
                if self.audio_in_queue and self.audio_in_queue.empty() and (time.time() - last_chunk_time > 1.5):
                    print("[ALTRON] ⏱️ Watchdog: Auto-recovering state to LISTENING...")
                    self.set_speaking(False)
            else:
                last_chunk_time = time.time()

    async def _play_audio(self):
        print("[ALTRON] 🔊 Play started")

        stream = sd.RawOutputStream(
            samplerate=RECEIVE_SAMPLE_RATE,
            channels=CHANNELS,
            dtype="int16",
            blocksize=CHUNK_SIZE,
        )
        stream.start()
        try:
            while True:
                chunk = await self.audio_in_queue.get()
                self.set_speaking(True)
                await asyncio.to_thread(stream.write, chunk)
                self.audio_in_queue.task_done()

                if self.audio_in_queue.empty():
                    self.set_speaking(False)

        except Exception as e:
            print(f"[ALTRON] ❌ Play error: {e}")
            raise
        finally:
            self.set_speaking(False)
            stream.stop()
            stream.close()

    async def run(self):
        client = genai.Client(
            api_key=_get_api_key(),
            http_options={"api_version": "v1beta"}
        )

        while True:
            try:
                print("[ALTRON] ⚡ Connecting...")
                self.ui.set_state("THINKING")
                config = self._build_config()

                self._loop = asyncio.get_event_loop()
                self.audio_in_queue = asyncio.Queue()
                self.out_queue = asyncio.Queue(maxsize=30)

                async with (
                    client.aio.live.connect(model=LIVE_MODEL, config=config) as session,
                    asyncio.TaskGroup() as tg,
                ):
                    self.session = session

                    print("[ALTRON] 🟢 Connected!")
                    self.ui.set_state("LISTENING")
                    if hasattr(self.ui, "write_log"):
                        self.ui.write_log("SYS: ALTRON online & listening...")

                    tg.create_task(self._send_realtime())
                    tg.create_task(self._listen_audio())
                    tg.create_task(self._receive_audio())
                    tg.create_task(self._play_audio())
                    tg.create_task(self._speaking_watchdog())
                    tg.create_task(self._keep_alive())

                    # Send boot greeting cleanly after all worker tasks are active
                    await asyncio.sleep(0.3)
                    await self._safe_send_text(
                        "System Boot Sequence Complete. Greet the user briefly by saying: 'Hey, I am ALTRON. How can I assist you?'"
                    )

            except Exception as e:
                print(f"[ALTRON] ⚠️ Connection error: {e}")
                if hasattr(e, "exceptions"):
                    for sub_ex in e.exceptions:
                        print(f"   ↳ TaskGroup Sub-exception: {sub_ex}")

                traceback.print_exc()
                if hasattr(self.ui, "write_log"):
                    self.ui.write_log(f"ERR: Connection error ({e}). Retrying in 3s...")
                
                # --- NAYI LINE: OFFLINE VOICE TRIGGER ---
                self.speak("Sir, internet connection is offline. Retrying.")

            self.session = None
            self.set_speaking(False)
            self.ui.set_state("THINKING")
            print("[ALTRON] 🔄 Reconnecting in 3s...")
            await asyncio.sleep(3)


def main():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)

    ui = JarvisUI("face.png")

    if hasattr(ui, "show"):
        ui.show()
    elif hasattr(ui, "window") and hasattr(ui.window, "show"):
        ui.window.show()

    def runner():
        try:
            print("[SYS] 🚀 Starting ALTRON engine thread...")
            key = _get_api_key()
            if not key and hasattr(ui, "wait_for_api_key"):
                ui.wait_for_api_key()

            jarvis = JarvisLive(ui)
            asyncio.run(jarvis.run())
        except Exception as e:
            print(f"[CRITICAL ERROR] Runner thread crashed: {e}")
            traceback.print_exc()

    threading.Thread(target=runner, daemon=True).start()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()