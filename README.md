# 🤖 Delta AI Assistant (ASI Voice OS v2.0)

> A modern, autonomous, voice-controlled **Artificial Superintelligence Operating System** built in Python for Windows. Featuring **Zero-Trust Biometric Voice Verification**, **PySide6 2D Avatar GUI**, **Multimodal Screen Vision Perception**, **Windows Package Management**, and **Full-Duplex Barge-In Interrupts**.

---

## ✨ Key Features & Capabilities

### 🎨 Modern PySide6 2D Avatar AI GUI
- **Frameless Translucent Floating Window**: Always-on-top, draggable desktop widget.
- **60 FPS GPU-Accelerated QPainter Animations**:
  - **Idle Mode**: Soft breathing cyan/emerald orbital core & eye blinks.
  - **Listening Mode**: Expanding reactive wave rings with energetic purple/cyan glow.
  - **Thinking Mode**: Dual-ring rotating orbital spinner.
  - **Speaking Mode**: Real-time 60 FPS parametric frequency audio wave visualization.
- **Interactive Control Bar**: Quick buttons for 👁️ Screen Perception, 🎙️ Voice Calibration, and ❌ Exit.

### 👁️ Multimodal Screen Vision & Visual Grounding (`VisionAgent`)
- **Real-Time Screen Perception**: Captures active displays (1920x1080) using Win32 GDI DC buffers + EasyOCR + Active Window Title context.
- **Visual Grounding & Click Automation**: Locates visual UI targets (e.g. *"blue Deploy button"*, *"search box"*) and executes precise coordinate clicks `pyautogui.click(x, y)`.
- **VS Code Code Error Debugger**: Captures IDE workspace screens, extracts exception stack traces, and provides step-by-step resolution advice.

### 🔒 Zero-Trust Biometric Voice Security & Screen Lock
- Extracts a 16-dimensional acoustic feature vector (13 MFCCs + Spectral Centroid + Pitch F0 profile) on **every voice input**.
- Verifies against your master voice signature (`user_voiceprint.json`).
- **Unauthorized Access Trigger**: Speaks *"Unauthorised access detected!"* and calls `ctypes.windll.user32.LockWorkStation()` to **instantly lock your Windows laptop screen**.

### ⚡ Full-Duplex "Barge-In" Interrupt Controller
- Powered by **Microsoft Edge Neural AI Voice** (`en-US-AriaNeural`).
- **Instant Audio Halting**: Halts audio output in <20ms (`minimal_tts.stop()`) as soon as you speak while Delta is talking.

### 📦 Windows Package Manager (`winget`) Software Installer
- Installs Windows software directly via voice:
  - `"install whatsapp on my pc"` → `winget install WhatsApp.WhatsApp`
  - `"install spotify"`, `"install vlc"`, `"install chrome"`, `"install vscode"`, `"install discord"`.

### 📧 Real Gmail Compose Automation
- Opens Chrome directly to pre-filled Gmail Compose windows (`mail.google.com/mail/?view=cm&fs=1&to=...&su=...&body=...`) for one-click email sending.

### 👑 4-Step Master Onboarding & Security Wizard (`setup_wizard.py`)
- First-run wizard for Master Identity Name registration, 4-second live voice biometric recording, Master Password setup, and System Arming.

---

## ⚡ Quick Start

### 📋 Prerequisites
- Windows 10 / 11
- Python **3.10+**
- Working Microphone & Speakers

---

### 🚀 Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/prakhar2207/Delta-assistant.git
   cd Delta-assistant
   ```

2. **Create & activate a virtual environment** *(recommended)*
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Download Vosk Speech Models** *(Optional for offline wake word)*
   - Download models from [Vosk Models](https://alphacephei.com/vosk/models).
   - Extract into the `model/` folder:
     ```
     model/
     ├── vosk-model-en-us-0.22/
     └── vosk-model-en-us-daanzu-20200905-lgraph/
     ```

5. **Run Delta AI Assistant**
   ```bash
   python main.py
   ```

---

## 🗣️ Voice Commands Reference

| Voice Command Category | Example Voice Prompt | Executed Action |
|---|---|---|
| **Multimodal Vision** | *"Delta, look at my screen and summarize what is on it"* | EasyOCR + Window title screen perception summary |
| **Visual Grounding** | *"Delta, click the deploy button on browser"* | Locates target element & clicks screen coordinates `(x, y)` |
| **Code Debugging** | *"Delta, debug code error visible in VS Code"* | Analyzes IDE error logs & provides step-by-step fix |
| **Package Installer** | *"Delta, install whatsapp on my pc"* | Background `winget install WhatsApp.WhatsApp --silent` |
| **Email Automation** | *"Delta, write an email to Prakash Singh regarding meeting"* | Opens Chrome directly to pre-filled Gmail Compose window |
| **Voice Calibration** | *"Delta, calibrate my voice"* | Records 4s sounddevice sample to update `user_voiceprint.json` |
| **OS Control** | *"Delta, close this window"* / *"Delta, open MS Word"* | Native `Alt+F4` keypress / Native `os.startfile` |

---

## 📂 Project Architecture & Modules

```
Delta-assistant/
├── main.py                             # Main application entry point & Qt event loop
├── pyside_avatar_gui.py                 # Modern PySide6/Qt 2D Avatar AI GUI (60 FPS QPainter)
├── speaker_verification.py             # 16-Dim MFCC Biometric Voice Verification engine
├── setup_wizard.py                     # 4-Step Master Onboarding & Security Registration Wizard
├── minimal_tts.py                      # Edge-TTS Neural Voice & Barge-In Audio Halting engine
├── wake_word.py                        # Vosk offline wake word listener ('Hey Delta')
├── command_listener.py                 # Continuous Speech Recognition & voice cleaner
├── assistant_brain.py                  # Core Brain & Plugin dispatch engine
├── PROJECT_ARCHITECTURE_AND_INTERVIEW_GUIDE.md # Master architectural reference & top 25 Q&As
├── WALKTHROUGH.md                      # System walkthrough & verified test matrix
├── agents/                             # Autonomous Sub-Agents Layer
│   ├── master_agent.py                 # Orchestrator Agent (Goal Decomposition)
│   ├── vision_agent.py                 # Multimodal Screen Perception & Visual Grounding Agent
│   ├── system_agent.py                 # OS/GUI Control & winget package installer agent
│   ├── browser_agent.py                # Web research & web app domain router
│   ├── messaging_agent.py              # WhatsApp & Gmail Compose communication agent
│   ├── file_agent.py                   # Disk cleanup & duplicate detection agent
│   ├── nlu_engine.py                   # TF-IDF 31-intent classification engine
│   └── memory_engine.py                # SQLite Vector RAG Memory engine
└── plugins/                            # Plug-and-play voice command extensions
```

---

## 📜 License
Built under the MIT License. Developed for privacy-first, autonomous AI operating systems.
