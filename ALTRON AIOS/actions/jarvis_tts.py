def speak(text: str):
    """Routes speech to the centralized VoiceWorker to prevent overlapping voices."""
    from voice_worker import speak_text
    speak_text(text)

if __name__ == "__main__":
    speak("Good day, sir. All systems are fully operational and online.")