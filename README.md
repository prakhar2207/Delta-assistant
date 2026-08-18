   # Delta Assistant  
   *A modern, voice-activated AI assistant with session-based interactions and a beautiful GUI.*


   ---

   ## Features

   -  **Voice-Activated:** Wake word detection (“Hey Delta”)
   -  **Session-Based:** Natural conversation flow with multi-command context
   -  **Modern GUI:** Elegant dark theme with smooth real-time updates
   -  **Text-to-Speech:** Natural voice feedback with wave animations
   -  **Extensible Plugins:** Add new capabilities easily
   -  **Real-Time Performance:** Fast, responsive, and efficient

   ---

   ##  Quick Start

   ###  Prerequisites
   - Python **3.10+**
   - A working **microphone**
   - **Speakers or headphones**

   ---

   ###  Installation

   1. **Clone the repository**
      ```bash
      git clone https://github.com/prakhar2207/delta-assistant.git
      cd delta-assistant
      ```

   2. **Create and activate a virtual environment** *(recommended)*  
      ```bash
      python -m venv venv
      venv\Scripts\activate  # On Windows
      # or
      source venv/bin/activate  # On macOS/Linux
      ```

   3. **Install dependencies**
      ```bash
      pip install -r requirements.txt
      ```

   4. **Download Vosk Models**  
      - Download from [Vosk Models](https://alphacephei.com/vosk/models)
      - Extract into the `model/` folder:
      ```
      model/
      ├── vosk-model-en-us-0.22/                # Command recognition
      └── vosk-model-en-us-daanzu-20200905-lgraph/  # Wake word detection
      ```

   5. **Run the assistant**
      ```bash
      python main.py
      ```

   ---

   ##  How to Use

   ### 🔈 Starting a Session
   - Say **“Hey Delta”** (the wake word), or  
   - Click **Start Session** in the sidebar.  
   Delta will greet you and begin listening for commands.

   ### 💬 Voice Commands

   | Command | Action |
   |----------|--------|
   | `open notepad` | Opens Notepad |
   | `open browser` | Launches web browser |
   | `what time is it` | Tells the current time |
   | `hello` | Greets you back |
   | `roll a dice` | Generates a random number (1–6) |
   | `help` | Lists available commands |

   ### 🧩 Session Features
   - Multiple commands per session  
   - Auto-timeout after 30s of inactivity  
   - Smart error recovery (asks for clarification)  
   - Manual session end via “End Session” button  

   ---

   ## 🧑‍💻 For Developers

   ### 📂 Project Structure
   ```
   delta-assistant/
   ├── main.py      # Main application
   ├── smooth_avatar.py           # Voice wave animations
   ├── improved_listener.py       # Enhanced voice recognition
   ├── minimal_tts.py             # Text-to-speech engine
   ├── assistant_brain.py         # Core command processor
   ├── wake_word.py               # Wake word detection
   ├── requirements.txt           # Dependencies
   ├── model/                     # Vosk models (place downloaded models here)
   └── plugins/                   # Plugin-based command extensions
      ├── apps_plugin.py         # Application launcher
      ├── date_plugin.py         # Time and date commands
      ├── dice_plugin.py         # Random number generator
      └── help_plugin.py         # Help system
   ```

   ### Adding New Commands

   Create a new file under `plugins/`, for example `plugins/weather_plugin.py`:

   ```python
   import webbrowser

   def register(brain):
      brain.register_keyword(["weather", "forecast"], get_weather)

   def get_weather(text):
      webbrowser.open("https://weather.com")
      return "Opening weather forecast for you!"
   ```

   ---

   ##  Dependencies

   The main dependencies are listed in `requirements.txt`:

   ```
   customtkinter>=5.2.0
   Pillow>=10.0.0
   gTTS>=2.3.0
   pydub>=0.25.1
   sounddevice>=0.4.6
   soundfile>=0.12.1
   vosk>=0.3.45
   pygame>=2.5.0
   numpy>=1.24.0
   ```

   Install all with:
   ```bash

   pip install -r requirements.txt

   ```


   ##  Troubleshooting

   ### Common Issues & Fixes

   | Issue | Solution |
   |--------|-----------|
   | `Module not found` | Reinstall dependencies → `pip install -r requirements.txt` |
   | `Audio device not found` | Check microphone permissions and input device |
   | `Model not found` | Ensure Vosk models are in the `model/` folder |
   | Voice recognition poor | Use in a quiet room; verify correct model paths |

   ###  Performance Tips
   - Close other audio apps  
   - Keep your environment quiet  
   - Ensure stable internet for TTS  

   ---

   ### Developer Setup
   ```bash
   # Fork & clone
   git clone https://github.com/yourusername/delta-assistant.git
   cd delta-assistant

   # Create virtual environment
   python -m venv venv
   venv\Scripts\activate  # On Windows

   # Install dependencies
   pip install -r requirements.txt

   # Run in development mode
   python stable_session_gui.py
   ```



   ##  Acknowledgments
   -  [Vosk](https://alphacephei.com/vosk) — Offline speech recognition  
   -  [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) — Modern GUI framework  
   -  [Google Text-to-Speech (gTTS)](https://pypi.org/project/gTTS/) — Voice synthesis  

   ---

   ##  Support
   -  **Issues:** [Create a new issue](../../issues)
   -  **Questions:** Check existing issues or discussions
   -  **Contributions:** PRs are always welcome!

   ---

   > *Delta Assistant — making everyday computing conversational.*


