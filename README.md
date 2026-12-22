ALTRON — Hybrid AI Desktop Assistant (PCCOER AIOS)

   

ALTRON is a custom desktop AI voice and system-automation assistant built for PCCOER AIOS. It combines the privacy and speed of local LLMs with the reasoning power of cloud AI models, featuring a custom HUD interface, real-time voice interaction, and OS-level automation — all optimised to run smoothly on 8GB RAM systems.

Key Features

Hybrid Local + Cloud Intelligence: Runs Qwen 2.5 3B locally via Ollama for fast, everyday queries and offline reliability, while automatically routing high-complexity tasks to Gemini, Groq, or OpenRouter with minimal latency.

8GB RAM & VRAM Optimised: Configured with Q4/Q5 quantisation, controlled context windows, and automatic GPU VRAM offloading so the assistant runs smoothly without memory bottlenecks on mid-range hardware.

Real-Time Voice & TTS Alerts: Supports live voice interaction (including Gemini Live WebSockets) and responsive Text-to-Speech feedback.

Custom HUD Interface: Clean, minimalist heads-up display for real-time status monitoring, responses, and system feedback.

System Automation & Execution: Built-in modules for local file management, application control, and automated code execution.

Zero-Footprint Graceful Shutdown: Automatically terminates Ollama and all spawned background processes when ALTRON exits, ensuring zero residual CPU or RAM consumption.

Architecture Overview

User Input (Voice / Text)
         │
         ▼
┌─────────────────────────┐
│   ALTRON Core Router    │
└───────────┬─────────────┘
            │
    ┌───────┴───────────────────────┐
    ▼                               ▼
[Standard / Offline Tasks]   [Complex / Heavy Tasks]
    │                               │
    ▼                               ▼
Local Engine (Ollama)        Cloud Engine
• Qwen 2.5 3B (Quantised)    • Gemini (Live WebSockets / API)
• GPU VRAM Offloading        • Groq / OpenRouter Fallback
    │                               │
    └───────┬───────────────────────┘
            ▼
┌─────────────────────────┐
│  Execution & Output     │
│  • Custom HUD Update    │
│  • TTS Voice Response   │
│  • File / OS Automation │
└─────────────────────────┘

Tech Stack

Layer

Technologies

Core Language

Python 3.10+

Local LLM Runtime

Ollama (qwen2.5:3b)

Cloud AI Providers

Google Gemini API (Live WebSockets), Groq API, OpenRouter

Interface

Custom Desktop HUD

Automation

OS / File System & Code Execution Modules

System Requirements

OS: Windows 10 / 11 (64-bit)

RAM: 8GB DDR4 minimum (16GB recommended for multitasking)

GPU: Dedicated GPU with VRAM recommended for faster local inference (CPU fallback supported)

Software: Python 3.10+, Git, and Ollama

Installation & Setup

1. Clone the Repository

git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>

2. Create a Virtual Environment & Install Dependencies

python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

3. Setup Ollama & Pull Local Model

Install Ollama and pull the quantised Qwen 2.5 3B model:

ollama pull qwen2.5:3b

4. Configure Environment Variables

Create a .env file in the root directory and add your API keys:

GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
OPENROUTER_API_KEY=your_openrouter_api_key
OLLAMA_MODEL=qwen2.5:3b
OLLAMA_HOST=http://localhost:11434

5. Run ALTRON

python main.py

Project Structure

Altron-AIOS/
├── core/                 # LLM routing, orchestration, and shutdown handlers
├── modules/              # File operations, system automation, code execution
├── ui/                   # Custom HUD interface components
├── voice/                # Speech-to-Text, TTS alerts, and WebSocket audio
├── .env.example          # Environment variable template
├── requirements.txt      # Python dependencies
├── main.py               # Application entry point
└── README.md

Graceful Shutdown

When closing ALTRON (via exit command or window close), the shutdown sequence automatically:

Closes active WebSocket and API sessions.

Unloads the local Qwen 2.5 3B model from memory.

Terminates the Ollama background service to free up RAM, VRAM, and CPU resources immediately.

Team

Yash Shelar

License

This project is developed for academic and research purposes under PCCOER AIOS.
