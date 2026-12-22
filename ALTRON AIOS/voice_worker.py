import asyncio
import os
import tempfile
import pygame
import edge_tts
import time
import pyttsx3  # Naya offline voice engine

VOICE = "en-GB-RyanNeural"

# Offline Fallback Function
def fallback_offline_speak(text):
    print(f"[VoiceWorker] ⚠️ Internet connection failed! Using offline voice.")
    try:
        engine = pyttsx3.init()
        engine.setProperty('rate', 160) # Normal offline speed
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        pass

async def _generate_audio(text: str, output_file: str):
    communicate = edge_tts.Communicate(text, VOICE, rate="-5%")
    await communicate.save(output_file)

def speak_text(text: str):
    """Generates premium audio, but switches to offline voice if internet fails."""
    text = text.strip()
    if not text:
        return
    
    print(f"[VoiceWorker] 🎙️ Speaking: {text}")
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
        temp_path = fp.name

    try:
        # Agar internet nahi hoga, toh ye fail hokar except block mein chala jayega
        asyncio.run(_generate_audio(text, temp_path))
        
        pygame.mixer.init()
        pygame.mixer.music.load(temp_path)
        pygame.mixer.music.play()
        
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)
            
        pygame.mixer.quit()
    except Exception:
        # NET NAHI HAI -> OFFLINE AWAZ CHALAYEGA
        fallback_offline_speak(text)
    finally:
        if os.path.exists(temp_path):
            time.sleep(0.1) 
            try:
                if hasattr(pygame.mixer.music, 'unload'):
                    pygame.mixer.music.unload()
            except:
                pass
            for _ in range(3):
                try:
                    os.unlink(temp_path)
                    break
                except Exception:
                    time.sleep(0.2)

class VoiceWorker:
    def speak(self, text: str):
        speak_text(text)

def run_speech(text: str):
    speak_text(text)