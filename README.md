# ⚡ ALTRON AIOS — Commercial Production Edition

[![Platform: Windows 10/11](https://img.shields.io/badge/Platform-Windows_10%2F11-0078D6?logo=windows&logoColor=white)](https://microsoft.com/windows) [![Python 3.11 | 3.12 | 3.13](https://img.shields.io/badge/Python-3.11_%7C_3.12_%7C_3.13-3776AB?logo=python&logoColor=white)](https://python.org) [![Engine: Qwen 2.5 3B + Gemini Live](https://img.shields.io/badge/Engine-Qwen_2.5_3B_%2B_Gemini_Live-FF6F00?logo=google&logoColor=white)](https://deepmind.google) [![Architecture: Micro--Kernel IPC](https://img.shields.io/badge/Architecture-Micro--Kernel_IPC-00C853)](https://github.com) [![License: Commercial Enterprise](https://img.shields.io/badge/License-Commercial_Enterprise-9C27B0)](config/license.json)

> **ALTRON AIOS** is a world-class, commercial-grade multimodal AI Operating System engineered for Windows. It unifies edge-local LLMs (Qwen 2.5 3B via Ollama), ultra-low-latency cloud intelligence (Gemini 2.5/3.8 Live & Groq LPU), autonomous computer vision, neural voice synthesis, and direct OS control into a seamless, high-performance desktop assistant.

---

## 🏛️ Executive Attribution

* **Institution:** Pimpri Chinchwad College of Engineering and Research (PCCOER)
* **Creator & Chief Architect:** Yash Shelar
* **Edition:** Commercial & Enterprise Production Release (v2.5)

---

## 🌟 Why ALTRON is World-Class & Commercial-Grade

### 1. ⚡ Sub-50ms Instant Wake Response (Zero Cold-Start Lag)

Unlike traditional assistants that cold-boot an entire Python interpreter on every wake event, ALTRON employs an **Ultra-Fast Local IPC Daemon (TCP 127.0.0.1:9988)**. The background service (`listener.pyw`) detects wake words in real-time with near-zero CPU/RAM footprint and awakens the core engine in less than **50 milliseconds**.

### 2. 🧠 Smart Multilingual Hybrid Router

Understands casual conversational prompts across **English, Hindi, Marathi, and Hinglish**:

* **Standard Queries & Everyday Chat:** Routed locally to on-device **Qwen 2.5 3B** via **Ollama** (0 cloud cost, 100% offline privacy).
* **Multimodal Vision & Deep Dev Tasks:** Routed to **Gemini 2.5/3.8 Flash Cloud** for high-precision visual perception and complex reasoning.
* **Network Failover Shield:** Seamlessly switches to **Groq LPU / OpenRouter** if connectivity degrades.

### 3. 🖥️ Precision Computer Use 2.0 (DPI Aware & Windows UIA)

* **Per-Monitor High-DPI Scaling:** Hardware-level coordinate scaling (`SetProcessDpiAwareness(2)`) prevents miss-clicks on 125%/150% scaling displays.
* **Autonomous GUI Vision Agent:** Inspects and executes complex multi-step UI workflows, button clicks, keyboard typing, and window navigation (powered by Vision + OCR).
* **World-Class Excel Agent:** Autonomous spreadsheet handling with voice-commanded formula generation, table styling, hardware printing, and one-click **Undo Rollback snapshots**.

### 4. 🎙️ Neural Streaming Voice Engine

* High-fidelity Indian neural voices via Edge-TTS (`en-IN-PrabhatNeural`, `hi-IN-MadhurNeural`, `mr-IN-ManoharNeural`).
* Automatic language matching: instantly speaks in Hindi, Marathi, or English based on user dialect.
* **Code & Technical Sanitization:** Strips raw markdown and terminal syntax so spoken responses sound completely human and executive.
* Resilient offline fallback via `pyttsx3`.

### 5. 💾 3-Tier Persistent Long-Term Memory

* **Tier 1 (Working Context):** Sliding conversation buffer for immediate multi-turn coherence.
* **Tier 2 (Vector RAG):** ChromaDB & resilient SQLite vector indexing for permanent semantic recall of past tasks, code snippets, and knowledge.
* **Tier 3 (User Profile):** Structured JSON identity preserving user preferences, projects, and hardware configurations without arbitrary data loss.

### 6. 🎛️ 8GB DDR4 RAM Friendly & Resource Throttled

* **Optimized Local Inference:** Custom Ollama parameters (`num_ctx: 2048`, 4 CPU threads, quantized Qwen 2.5 3B, and automatic GPU VRAM offloading).
* **Dynamic HUD FPS Scaling:** Throttles UI rendering to 15 FPS when idle (< 1.5% CPU) and scales to 30 FPS when speaking.
* **Zero-Residue Graceful Exit:** Strictly evicts models from VRAM/RAM and terminates the Ollama server and background tasks upon closing—leaving 0% residual resource usage.

### 7. 🛡️ Commercial Cryptographic Licensing System

* Built-in machine fingerprinting (`core/license_manager.py`) based on motherboard UUID and CPU architecture hashes.
* Tamper-proof license validation (`ALTRON-XXXX-XXXX-XXXX-XXXX`) allowing controlled distribution and commercial monetization.

---

## 🏗️ Architecture Blueprint

```text
Altron AIOS/
├── ALTRON AIOS/                 # Core Application Package
│   ├── actions/                 # Universal Action & Tool Modules
│   │   ├── autonomous_runner.py # Multi-step autonomous agent
│   │   ├── browser_control.py   # High-speed Playwright browser driver
│   │   ├── computer_control.py  # DPI-aware mouse & keyboard execution
│   │   ├── dev_agent.py         # Autonomous full-stack software engineer
│   │   ├── excel_controller.py  # Natural voice Excel agent (with Undo & Print)
│   │   ├── gui_agent.py         # Computer-Use GUI vision agent
│   │   └── ...                  # Media, Weather, System Settings, Gestures
│   ├── agent/                   # Autonomous Planning & Error Recovery
│   │   ├── error_handler.py     # Self-healing error recovery engine
│   │   ├── executor.py          # Action dispatch & tool pipeline
│   │   └── planner.py           # Multi-step goal decomposition
│   ├── config/                  # Configuration & Cryptographic Keys
│   │   ├── api_keys.json        # Cloud API endpoints & credentials
│   │   └── license.json         # Commercial license file
│   ├── core/                    # Micro-Kernel & System Services
│   │   ├── hybrid_router.py     # Multilingual intent classifier
│   │   ├── license_manager.py   # Hardware fingerprinting & licensing
│   │   ├── ollama_engine.py     # Local Qwen 2.5 3B daemon manager
│   │   ├── proactive_daemon.py  # System health, RAM, & battery watchdog
│   │   └── registry.py          # Unified ActionRegistry & Safety Guardrails
│   ├── memory/                  # 3-Tier Long-Term Context
│   │   ├── long_term.json       # User Profile & Structured Facts
│   │   ├── memory_manager.py    # Background extraction & management
│   │   └── rag_memory.py        # Vector ChromaDB & SQLite Episodic Memory
│   ├── floating_hud.py          # Ultra-lightweight floating capsule HUD
│   ├── listener.pyw             # Low-power background wake-word service
│   ├── main.py                  # Primary AIOS runtime & TCP IPC server
│   ├── ui.py                    # Futuristic PyQt6 cyber-HUD interface
│   └── voice_worker.py          # Multi-voice neural speech synthesis
├── Start_ALTRON.bat             # Commercial single-click launcher
├── requirements.txt             # Locked production dependencies
└── CONTRIBUTORS.md              # Academic & engineering credits
```

---

## 🚀 Commercial Quick Start

### 1. Prerequisites

* **OS:** Windows 10 or Windows 11 (64-bit)
* **Python:** 3.11, 3.12, or 3.13
* **Local AI Runtime:** [Ollama](https://ollama.com/download) (required for offline Qwen 2.5 3B engine)
* **OCR Engine (Optional/GUI Agent):** [Tesseract OCR](https://github.com/tesseract-ocr/tesseract)
* **Hardware:** 8GB DDR4 RAM minimum, Dedicated GPU recommended for VRAM offloading, Microphone, and Audio Output

### 2. Installation

```powershell
# Clone the repository
git clone <repository-url>
cd "Altron AIOS"

# Create and activate a virtual environment (recommended)
python -m venv venv
.\venv\Scripts\activate

# Install production dependencies
pip install -r requirements.txt

# Install Playwright browser binaries for web automation
playwright install chromium
```

### 3. Local LLM Setup (Ollama)

Install [Ollama for Windows](https://ollama.com/download), then pull the local model:

```powershell
ollama pull qwen2.5:3b
```

> **Note:** You do not need to keep Ollama running manually. `core/ollama_engine.py` automatically manages startup, VRAM optimization, and graceful shutdown when ALTRON exits.

### 4. Commercial API Configuration

Edit `ALTRON AIOS/config/api_keys.json` with your credentials:

```json
{
  "gemini_api_key": "YOUR_GEMINI_API_KEY",
  "openrouter_api_key": "YOUR_OPENROUTER_API_KEY",
  "groq_api_key": "YOUR_GROQ_API_KEY",
  "os_system": "windows"
}
```

### 5. Single-Click Launch

Double-click **`Start_ALTRON.bat`** to start both the background wake-word engine and the primary AIOS HUD.

---

## 💼 Commercial Monetization & Licensing Guide

ALTRON includes a built-in commercial licensing engine. To generate a locked commercial key for any client:

```python
from core.license_manager import generate_license_key, get_hardware_fingerprint

# Run on the client's machine to obtain their hardware fingerprint:
hw_id = get_hardware_fingerprint()

# Generate their unique cryptographic activation key:
client_key = generate_license_key(hw_id, tier="ALTRON Enterprise Commercial Edition", owner="Client Name")
print(f"Generated Key: {client_key}")
```

Clients simply paste this key into their settings or `config/license.json` to activate their commercial lifetime license.

---

## 🤝 Third-Party & Open-Source Acknowledgments

ALTRON AIOS leverages select open-source components under their respective licenses:

* **Ollama** & **Qwen 2.5 3B** — Local LLM inference engine.
* **Tesseract OCR** — Optical Character Recognition (Licensed under the Apache License, Version 2.0).
* **Playwright & PyQt6** — Browser automation and desktop HUD rendering.

---

## 📜 Intellectual Property & Attribution

Developed with pride by **Yash Shelar** at **Pimpri Chinchwad College of Engineering and Research (PCCOER)**. All commercial architecture rights reserved.
