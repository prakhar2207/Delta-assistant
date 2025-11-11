# stable_session_gui.py
import customtkinter as ctk
import threading
import os
import time
import queue
import logging
from vosk import Model
import random

from assistant_brain import DeltaBrain
from enhanced_avatar import SmoothVoiceWaveAvatar
from minimal_tts import minimal_tts
from wake_word import WakeWordDetector
from command_listener import ImprovedListener

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DeltaAssistant")

# Model paths
VOSK_WAKE_WORD_MODEL_PATH = os.path.join("model", "vosk-model-en-us-daanzu-20200905-lgraph")
VOSK_COMMAND_MODEL_PATH = os.path.join("model", "vosk-model-en-us-0.22")

class StableSessionDeltaApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configure window
        self.title("Delta Assistant - Stable Session")
        self.geometry("800x600")
        self.minsize(700, 500)
        
        self.shutdown_requested = False

        # Configure theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        print("🚀 Starting Delta Assistant - Stable Session Mode")
        
        # Session state with thread safety
        self.current_state = "waiting_wake"
        self.session_active = False
        self.greeting_done = False
        self.last_command_time = 0
        self.session_timeout = 180  # 3 minutes session timeout
        self.stop_listening_event = threading.Event()
        
        # Thread safety
        self.command_queue = queue.Queue()
        self.processing_lock = threading.Lock()
        
        # Initialize UI first
        self._create_modern_ui()
        
        # Initialize systems after UI
        self.after(100, self._delayed_init)
        
        # Start systems safely
        self.after(1000, self._session_monitor)
        self.after(100, self._process_command_queue)
    
    def _register_conversational_handlers(self):
        """Register conversational handlers"""
        self.register_keyword(["joke", "tell me a joke", "make me laugh"], self._tell_joke)
        self.register_keyword(["what can you do", "your capabilities", "help me", "what do you do"], self._capabilities)
        self.register_keyword(["who are you", "what are you", "introduce yourself"], self._introduction)
        
        # Add goodbye handler
        self.register_keyword(["goodbye", "bye", "exit", "quit", "see you", "farewell"], self._goodbye)
        
        # Conversational patterns
        self.register_regex(r"can you (.+)", self._can_you_handler)
        self.register_regex(r"how do i (.+)", self._how_to_handler)
        self.register_regex(r"what is (.+)", self._what_is_handler)

    def _goodbye(self, text: str) -> str:
        """Handle goodbye command and signal application to close"""
        farewells = [
            "Goodbye! It was great helping you! 👋",
            "Farewell! Have a wonderful day! 😊", 
            "See you later! Don't hesitate to call me again! 🌟",
            "Bye! Looking forward to our next conversation! 🎯"
        ]
        
        # Set a flag to indicate shutdown
        self.shutdown_requested = True
        
        return random.choice(farewells)

    def _delayed_init(self):
        """Delayed initialization to ensure UI is ready"""
        self._init_systems()
        self._start_wake_word_detection()
    
    def _create_modern_ui(self):
        """Create modern UI with session info"""
        # Configure grid layout
        self.grid_columnconfigure(0, weight=0)  # Sidebar
        self.grid_columnconfigure(1, weight=1)  # Main content
        self.grid_rowconfigure(0, weight=1)
        
        # ===== SIDEBAR =====
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        self.sidebar.grid_propagate(False)
        
        # Logo/Title
        self.logo_label = ctk.CTkLabel(
            self.sidebar, 
            text="DELTA AI", 
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#2E86AB"
        )
        self.logo_label.pack(pady=(20, 10))
        
        # Version
        ctk.CTkLabel(
            self.sidebar, 
            text="v1.0", 
            text_color="gray",
            font=ctk.CTkFont(size=12)
        ).pack(pady=(0, 20))
        
        # Session info
        self.session_info_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.session_info_frame.pack(pady=10, padx=10, fill="x")
        
        ctk.CTkLabel(
            self.session_info_frame, 
            text="SESSION", 
            font=ctk.CTkFont(weight="bold"),
            text_color="gray"
        ).pack(anchor="w")
        
        self.session_status = ctk.CTkLabel(
            self.session_info_frame, 
            text="● Inactive", 
            text_color="#ff6b6b",
            font=ctk.CTkFont(weight="bold")
        )
        self.session_status.pack(anchor="w", pady=(5, 0))
        
        self.session_timer = ctk.CTkLabel(
            self.session_info_frame, 
            text="Idle", 
            text_color="gray",
            font=ctk.CTkFont(size=12)
        )
        self.session_timer.pack(anchor="w", pady=(2, 0))
        
        # Status indicator
        self.status_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.status_frame.pack(pady=10, padx=10, fill="x")
        
        ctk.CTkLabel(
            self.status_frame, 
            text="STATUS", 
            font=ctk.CTkFont(weight="bold"),
            text_color="gray"
        ).pack(anchor="w")
        
        self.status_indicator = ctk.CTkLabel(
            self.status_frame, 
            text="● Ready", 
            text_color="#00ff88",
            font=ctk.CTkFont(weight="bold")
        )
        self.status_indicator.pack(anchor="w", pady=(5, 0))
        
        # Quick actions
        ctk.CTkLabel(
            self.sidebar, 
            text="QUICK ACTIONS", 
            font=ctk.CTkFont(weight="bold"),
            text_color="gray"
        ).pack(anchor="w", pady=(20, 10), padx=10)
        
        # Quick action buttons
        quick_actions = [
            ("🗣️  Start Session", "start_session"),
            ("⏰  Get Time", "what time is it"),
            ("📝  Notepad", "open notepad"),
            ("🌐  Browser", "open browser"),
            ("🎲  Roll Dice", "roll a dice"),
            ("🔚  End Session", "end_session")
        ]
        
        for text, command in quick_actions:
            btn = ctk.CTkButton(
                self.sidebar,
                text=text,
                command=lambda cmd=command: self._quick_action(cmd),
                height=35,
                anchor="w",
                fg_color="transparent",
                hover_color="#2a2a2a"
            )
            btn.pack(pady=2, padx=10, fill="x")
        
        # Stats
        stats_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        stats_frame.pack(side="bottom", fill="x", pady=20, padx=10)
        
        self.stats_label = ctk.CTkLabel(
            stats_frame, 
            text="Say 'Hey Delta' to start\nor use quick actions",
            text_color="gray",
            justify="center"
        )
        self.stats_label.pack()
        
        # ===== MAIN CONTENT =====
        self.main_content = ctk.CTkFrame(self, corner_radius=10)
        self.main_content.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.main_content.grid_columnconfigure(0, weight=1)
        self.main_content.grid_rowconfigure(1, weight=1)
        
        # Header
        header_frame = ctk.CTkFrame(self.main_content, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=10)
        header_frame.grid_columnconfigure(1, weight=1)
        
        # Avatar
        try:
            self.avatar = SmoothVoiceWaveAvatar(header_frame, width=120, height=120)
            self.avatar.canvas.configure(width=120, height=120)
            self.avatar.canvas.grid(row=0, column=0, rowspan=2, padx=(0, 20))
        except Exception as e:
            print(f"Avatar error: {e}")
            self.avatar = None
        
        # Title and description
        ctk.CTkLabel(
            header_frame,
            text="Delta Assistant - Stable Session",
            font=ctk.CTkFont(size=24, weight="bold")
        ).grid(row=0, column=1, sticky="w")
        
        self.session_help = ctk.CTkLabel(
            header_frame,
            text="Session: Inactive - Say 'Hey Delta' to start a session",
            text_color="gray",
            font=ctk.CTkFont(size=12)
        )
        self.session_help.grid(row=1, column=1, sticky="w")
        
        # Conversation area
        conv_frame = ctk.CTkFrame(self.main_content)
        conv_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        conv_frame.grid_columnconfigure(0, weight=1)
        conv_frame.grid_rowconfigure(0, weight=1)
        
        # Chat display
        self.chat_display = ctk.CTkTextbox(
            conv_frame,
            wrap="word",
            state="disabled",
            font=ctk.CTkFont(family="Arial", size=13),
            border_width=0,
            fg_color="#1a1a1a"
        )
        self.chat_display.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # Configure text tags for chat display
        self.chat_display.tag_config("user", foreground="#2E86AB")
        self.chat_display.tag_config("delta", foreground="#00ff88") 
        self.chat_display.tag_config("system", foreground="gray")
        
        # Input area
        input_frame = ctk.CTkFrame(self.main_content, height=60)
        input_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=10)
        input_frame.grid_columnconfigure(0, weight=1)
        input_frame.grid_propagate(False)
        
        self.input_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="Type your command here...",
            height=40,
            border_width=0,
            fg_color="#2a2a2a"
        )
        self.input_entry.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        self.input_entry.bind("<Return>", lambda e: self._process_manual_input())
        
        self.send_btn = ctk.CTkButton(
            input_frame,
            text="Send",
            command=self._process_manual_input,
            height=40,
            width=80
        )
        self.send_btn.grid(row=0, column=1, padx=(0, 10), pady=10)
        
        # Voice status bar
        voice_frame = ctk.CTkFrame(self.main_content, height=40)
        voice_frame.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 10))
        voice_frame.grid_columnconfigure(0, weight=1)
        voice_frame.grid_propagate(False)
        
        self.voice_status = ctk.CTkLabel(
            voice_frame,
            text="🎤 Say 'Hey Delta' to start a session",
            text_color="gray",
            font=ctk.CTkFont(size=12)
        )
        self.voice_status.pack(pady=10)
        
        # Add initial welcome message
        self._safe_log("🚀 Delta Assistant Started", "system")
        self._safe_log("🔧 Initializing systems...", "system")
    
    def _quick_action(self, command):
        """Handle quick action buttons"""
        if command == "start_session":
            self._start_session_workflow()
        elif command == "end_session":
            self._end_session()
        elif self.session_active:
            self._log(f"You: {command}", "user")
            self._queue_command(command, False)  # Manual command
        else:
            self._log("❌ No active session. Say 'Hey Delta' to start.", "system")
    
    def _init_systems(self):
        """Initialize backend systems"""
        print("🔄 Initializing systems...")
        self._safe_log("🔄 Initializing systems...", "system")
        
        try:
            # Initialize brain first
            self.brain = DeltaBrain()
            self.brain.load_plugins()
            print("✅ Brain initialized")
            self._safe_log("✅ Brain initialized", "system")
            
            # Check model paths
            if not os.path.exists(VOSK_WAKE_WORD_MODEL_PATH):
                print(f"❌ Wake word model not found: {VOSK_WAKE_WORD_MODEL_PATH}")
                self._safe_log("❌ Missing wake word model", "system")
                return
            
            # Initialize wake detector
            self.wake_detector = WakeWordDetector(
                model_path=VOSK_WAKE_WORD_MODEL_PATH,
                keywords=["delta", "hey delta"],
                callback=self._on_wake_detected
            )
            print("✅ Wake detector initialized")
            self._safe_log("✅ Wake detector initialized", "system")
            
            # Initialize command listener with error handling
            try:
                self.command_listener = ImprovedListener()
                print("✅ Command listener initialized")
                self._safe_log("✅ Speech recognition initialized", "system")
            except Exception as e:
                print(f"❌ Command listener initialization failed: {e}")
                self._safe_log(f"❌ Speech recognition error: {e}", "system")
                self.command_listener = None
            
            self._safe_log("✅ All systems initialized successfully", "system")
            self._safe_log("🔊 Say 'Hey Delta' to start a session", "system")
            self._update_app_state("waiting_wake")
            
        except Exception as e:
            print(f"❌ System initialization error: {e}")
            self._safe_log(f"❌ Initialization error: {e}", "system")
    
    def _start_wake_word_detection(self):
        """Start listening for wake word"""
        if hasattr(self, 'wake_detector') and self.wake_detector and not self.session_active:
            try:
                self.wake_detector.start()
                self._log("👂 Listening for 'Hey Delta'...", "system")
            except Exception as e:
                print(f"❌ Wake word start error: {e}")
    
    def _session_monitor(self):
        """Monitor session timeout - 120 seconds"""
        if self.session_active and time.time() - self.last_command_time > self.session_timeout:
            self._log("⏰ Session timeout (3 minutes) - Session ended", "system")
            self._end_session()
        
        # Update timer display
        if self.session_active:
            time_left = self.session_timeout - (time.time() - self.last_command_time)
            if time_left > 0:
                self.session_timer.configure(text=f"Time left: {int(time_left)}s")
            else:
                self.session_timer.configure(text="Ending...")
        else:
            self.session_timer.configure(text="Idle")
        
        self.after(1000, self._session_monitor)
    
    def _update_app_state(self, new_state):
        """Update workflow state"""
        self.current_state = new_state
        
        # Update status indicator
        status_config = {
            "waiting_wake": ("● Ready", "#00ff88"),
            "greeting": ("● Greeting", "#ffaa00"),
            "active_session": ("● Active", "#00ff88"),
            "processing": ("● Thinking", "#ffaa00"),
            "speaking": ("● Speaking", "#00ff88")
        }
        
        text, color = status_config.get(new_state, ("● Unknown", "gray"))
        self.status_indicator.configure(text=text, text_color=color)
        
        # Update voice status
        voice_status = {
            "waiting_wake": "🎤 Say 'Hey Delta' to start a session",
            "greeting": "🔊 Starting session...",
            "active_session": "🎤 Listening for commands...", 
            "processing": "🧠 Processing your request...",
            "speaking": "🔊 Speaking response..."
        }
        
        self.voice_status.configure(text=voice_status.get(new_state, "Ready"))
        
        # Update session info
        if self.session_active:
            self.session_status.configure(text="● Active", text_color="#00ff88")
            self.session_help.configure(text="Session: Active - Give commands (2 min timeout)")
            self.stats_label.configure(text="Session active\n2 minute timeout")
        else:
            self.session_status.configure(text="● Inactive", text_color="#ff6b6b")
            self.session_help.configure(text="Session: Inactive - Say 'Hey Delta' to start")
            self.stats_label.configure(text="Session inactive\nSay 'Hey Delta' to start")
    
    def _process_command_queue(self):
        """Process commands from queue safely"""
        try:
            while True:
                command_data = self.command_queue.get_nowait()
                command, is_voice = command_data
                self._process_command(command, is_voice)
        except queue.Empty:
            pass
        except Exception as e:
            print(f"❌ Queue processing error: {e}")
        finally:
            self.after(100, self._process_command_queue)
    
    def _process_command(self, command, is_voice=True):
        """Process a single command"""
        if not self.session_active:
            if is_voice:
                self._log("❌ No active session. Say 'Hey Delta' to start.", "system")
            return
        
        # Enhanced exit command detection
        exit_commands = [
            "bye delta", "goodbye delta", "exit", "quit", "close", 
            "shutdown", "turn off", "stop", "end session"
        ]
        
        if any(exit_cmd in command.lower() for exit_cmd in exit_commands):
            self._log(f"You: {command}", "user")
            self._handle_exit_command()
            return
        
        with self.processing_lock:
            self.last_command_time = time.time()
            self._update_app_state("processing")
            
            if self.avatar:
                self.avatar.set_emotion("thinking")
            
            # Process in thread
            thread = threading.Thread(
                target=self._process_command_thread,
                args=(command,),
                daemon=True
            )
            thread.start()
        
    def _process_command_thread(self, command):
        """Thread-safe command processing"""
        try:
            response = self.brain.ask(command)
            
            # Check if shutdown was requested by the brain
            if hasattr(self.brain, 'shutdown_requested') and self.brain.shutdown_requested:
                self.after(0, self._initiate_shutdown)
            else:
                self.after(0, lambda: self._handle_command_response(response, command))
        except Exception as e:
            print(f" Command processing error: {e}")
            error_msg = "Sorry, I encountered an error. Please try again."
            self.after(0, lambda: self._handle_command_response(error_msg, command))

    def _initiate_shutdown(self):
        """Initiate application shutdown when goodbye is detected"""
        self._log("Shutting down Delta Assistant...", "system")
        self._update_app_state("waiting_wake")
        
        # Speak farewell message
        farewell = "Goodbye! Have a great day!"
        self._log(farewell, "delta")
        
        def shutdown_after_speech():
            minimal_tts.speak(farewell, self.avatar, self._shutdown_app)
        
        shutdown_after_speech()
    
    def _handle_command_response(self, response, original_command):
        """Handle command result in main thread"""
        self._log(response, "delta")
        
        # Check if command was understood
        is_fallback = any(phrase in response.lower() for phrase in 
                        ["you said:", "i cannot", "demo", "fallback", "sorry", "didn't understand"])
        
        if is_fallback:
            # Command not understood - ask for clarification
            clarification = "I didn't quite understand that. Could you please rephrase your command?"
            self._speak_response(clarification, ask_repeat=True)
        else:
            # Normal response
            self._speak_response(response, ask_repeat=False)
    
    def _speak_response(self, text, ask_repeat=False):
        """Speak response and continue listening"""
        self._update_app_state("speaking")
        
        def completion_callback():
            self._update_app_state("active_session")
            if self.avatar:
                self.avatar.set_emotion("neutral")
            # Continue listening for next command
            self._listen_for_next_command()
        
        # Use TTS
        try:
            minimal_tts.speak(text, self.avatar, completion_callback)
        except Exception as e:
            print(f"❌ TTS error: {e}")
            completion_callback()
    
    def _on_wake_detected(self, phrase):
        """Wake word detected"""
        print(f"🎯 Wake word: {phrase}")
        
        # Stop wake word detection
        if hasattr(self, 'wake_detector') and self.wake_detector:
            self.wake_detector.stop()
        
        self.after(0, self._start_session_workflow)
    
    def _start_session_workflow(self):
        """Start new session with greeting"""
        if self.session_active:
            return  # Already in a session
            
        self.session_active = True
        self.last_command_time = time.time()
        self.stop_listening_event.clear()
        
        self._update_app_state("greeting")
        self._log("🔊 Starting new session...", "system")
        
        if self.avatar:
            self.avatar.flash_emotion("excited", 2.0)
        
        # Greet user
        greeting = "Hello! I'm Delta. I'm now in session mode. You can give me multiple commands for the next 2 minutes. What would you like me to do?"
        self._log(greeting, "delta")
        minimal_tts.speak(greeting, self.avatar, self._on_greeting_complete)
    
    def _on_greeting_complete(self):
        """Greeting complete, start active session"""
        self._update_app_state("active_session")
        self._log("🎤 Session started! Listening for commands...", "system")
        
        # Start listening for commands
        self._listen_for_next_command()
    
    def _listen_for_next_command(self):
        """Listen for next command in session"""
        if not self.session_active:
            return
        
        # Check if command listener is available
        if not hasattr(self, 'command_listener') or self.command_listener is None:
            self._log("❌ Speech recognition not available", "system")
            return
        
        try:
            thread = threading.Thread(target=self._listen_worker, daemon=True)
            thread.start()
        except Exception as e:
            print(f"❌ Listen start error: {e}")
            self.after(2000, self._listen_for_next_command)
    
    def _listen_worker(self):
        """Listening worker thread"""
        try:
            print("👂 Listening for command...")
            
            # Listen for command
            transcript, confidence = self.command_listener.listen_for_command(timeout=30, phrase_time_limit=10)
            
            if transcript and confidence > 0.6:
                print(f"✅ Command recognized: '{transcript}' (confidence: {confidence:.2f})")
                self.after(0, lambda: self._queue_command(transcript, True))
            else:
                print(f"❌ No valid command detected")
                # Continue listening if session is still active
                if self.session_active and not self.stop_listening_event.is_set():
                    self.after(0, self._listen_for_next_command)
                    
        except Exception as e:
            print(f"❌ Listen worker error: {e}")
            if self.session_active and not self.stop_listening_event.is_set():
                self.after(1000, self._listen_for_next_command)
    
    def _handle_exit_command(self):
        """Handle exit command like 'bye delta'"""
        farewell = "Goodbye! Have a great day!"
        self._log(farewell, "delta")
        
        def shutdown():
            minimal_tts.speak(farewell, self.avatar, self._shutdown_app)
        
        shutdown()
    
    def _shutdown_app(self):
        """Shutdown the application"""
        print("🛑 Shutting down Delta Assistant...")
        self.stop_listening_event.set()
        
        # Stop all threads
        if hasattr(self, 'wake_detector') and self.wake_detector:
            self.wake_detector.stop()
        
        self.after(1000, self.destroy)
    
    def _queue_command(self, command, is_voice=True):
        """Queue command for processing"""
        if command and command.strip():
            self.command_queue.put((command.strip(), is_voice))
    
    def _end_session(self):
        """End the current session after timeout or manual end"""
        if not self.session_active:
            return
            
        self.session_active = False
        self.stop_listening_event.set()
        
        farewell = "Session ended. Say 'Hey Delta' when you need me again."
        self._log(farewell, "system")
        
        def end_session():
            minimal_tts.speak("Session ended. Goodbye!", self.avatar, self._on_session_ended)
        
        end_session()
    
    def _on_session_ended(self):
        """Session ended completely"""
        self._update_app_state("waiting_wake")
        
        if self.avatar:
            self.avatar.set_emotion("neutral")
        
        # Restart wake word detection
        self.after(1000, self._start_wake_word_detection)
    
    def _process_manual_input(self):
        """Process manual text input"""
        command = self.input_entry.get().strip()
        if command:
            self.input_entry.delete(0, "end")
            if self.session_active:
                self.last_command_time = time.time()
                self._log(f"You: {command}", "user")
                self._queue_command(command, False)
            else:
                self._log("❌ No active session. Say 'Hey Delta' to start.", "system")
    
    def _safe_log(self, message, sender="system"):
        """Safe logging that won't crash if UI elements aren't ready"""
        try:
            self._log(message, sender)
        except Exception as e:
            print(f"Logging error (safe): {e}")
    
    def _log(self, message, sender="system"):
        """Add styled message to chat"""
        def update():
            if not hasattr(self, 'chat_display') or self.chat_display is None:
                print(f"Log (UI not ready): {message}")
                return
                
            self.chat_display.configure(state="normal")
            
            timestamp = time.strftime("%H:%M:%S")
            
            if sender == "user":
                prefix = f"[{timestamp}] You:"
                tag = "user"
            elif sender == "delta":
                prefix = f"[{timestamp}] Delta:"
                tag = "delta" 
            else:
                prefix = f"[{timestamp}] System:"
                tag = "system"
            
            self.chat_display.insert("end", f"{prefix} ", tag)
            self.chat_display.insert("end", f"{message}\n\n")
            
            self.chat_display.configure(state="disabled")
            self.chat_display.see("end")
        
        self.after(0, update)

    def on_closing(self):
        """Handle application closing"""
        print("🛑 Shutting down Delta Assistant...")
        self.stop_listening_event.set()
        
        # Stop all threads
        if hasattr(self, 'wake_detector') and self.wake_detector:
            self.wake_detector.stop()
        
        self.destroy()

if __name__ == "__main__":
    print("=" * 50)
    print("🛡️ DELTA ASSISTANT - STABLE SESSION")
    print("=" * 50)
    app = StableSessionDeltaApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()