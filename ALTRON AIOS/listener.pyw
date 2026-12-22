import os
import sys
import gc
import time
import subprocess
import threading
import ctypes
from pathlib import Path
import sounddevice as sd
import numpy as np  # <-- NAYA: Sound wave generate karne ke liye
from openwakeword.model import Model
import traceback

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

if getattr(sys, "frozen", False):
    os.chdir(os.path.dirname(sys.executable))
else:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

kernel32 = ctypes.windll.kernel32
mutex = kernel32.CreateMutexW(None, True, "Global_ALTRON_Unique_Gateway_Service_Mutex_777")
if kernel32.GetLastError() == 183:
    sys.exit(0)

# ==========================================
# STRICT SSD PATH CONFIGURATION
# ==========================================
SSD_WORKSPACE = Path("C:/Users/yashs/Altron AIOS/ALTRON AIOS")
PYTHON_EXE = "C:\\Users\\yashs\\AppData\\Local\\Microsoft\\WindowsApps\\python.exe"
MAIN_SCRIPT = str(SSD_WORKSPACE / "main.py")
# ==========================================

WAKE_WORD_MODEL = "hey_jarvis"
WAKE_CONFIDENCE = 0.85
CHUNK_SIZE = 1280

oww_model = Model(wakeword_models=[WAKE_WORD_MODEL], inference_framework="onnx")

while True:
    wake_detected = threading.Event()

    def callback(indata, frames, time_info, status):
        if wake_detected.is_set():
            return
        audio_frame = indata[:, 0]
        try:
            prediction = oww_model.predict(audio_frame)
            if prediction.get(WAKE_WORD_MODEL, 0) > WAKE_CONFIDENCE:
                wake_detected.set()
        except Exception:
            pass

    try:
        with sd.InputStream(samplerate=16000, channels=1, dtype="int16", blocksize=CHUNK_SIZE, callback=callback):
            while not wake_detected.is_set():
                time.sleep(0.02)
    except Exception:
        time.sleep(1.0)
        continue

    oww_model.reset()

    # --- 100% GUARANTEED SCI-FI BEEP ---
    # Ye tumhare main speakers se khud ki frequency generate karega (Iron Man Style)
    try:
        fs = 44100  # Sample rate
        t1 = np.linspace(0, 0.1, int(fs * 0.1), False)
        t2 = np.linspace(0, 0.15, int(fs * 0.15), False)
        
        # 1000Hz aur 1500Hz ki futuristic frequency
        tone1 = np.sin(1000.0 * t1 * 2 * np.pi) * 0.3
        tone2 = np.sin(1500.0 * t2 * 2 * np.pi) * 0.3
        gap = np.zeros(int(fs * 0.05)) # Beech mein 0.05 sec ka gap
        
        full_tone = np.concatenate((tone1, gap, tone2))
        sd.play(full_tone, samplerate=fs)
        sd.wait() # Jab tak beep baj nahi jati, aage nahi badhega
    except Exception as e:
        pass
    # -----------------------------------

    try:
        kill_cmd = 'wmic process where "name=\'python.exe\' and commandline like \'%main.py%\'" delete'
        subprocess.run(kill_cmd, shell=True, creationflags=subprocess.CREATE_NO_WINDOW)
        
        process = subprocess.Popen(
            [PYTHON_EXE, MAIN_SCRIPT], 
            cwd=str(SSD_WORKSPACE),
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        process.wait()
    except Exception:
        error_log_path = SSD_WORKSPACE / "gateway_error.log"
        with open(error_log_path, "w") as f:
            f.write(traceback.format_exc())

    gc.collect()
    time.sleep(0.8)