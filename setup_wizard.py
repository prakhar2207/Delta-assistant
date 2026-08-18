# setup_wizard.py
"""
First-Run Setup & Security Wizard for Delta AI Assistant.
Handles:
  1. Master Name Registration
  2. Master Voice Signature Registration (Biometric Calibration)
  3. Master Security Password Setup
  4. Memory Reset & Factory Restore
"""
import os
import json
import time
import shutil
import ctypes
import threading
import customtkinter as ctk
import sounddevice as sd

CONFIG_FILE = "user_config.json"
VOICEPRINT_FILE = "user_voiceprint.json"
MEMORY_FILE = "memory.json"
CONV_FILE = "conversation_history.json"
DB_DIR = "memory_db"

def reset_delta_memory():
    """Wipe all memory, configuration, voiceprints, and reset Delta to fresh first-run state."""
    files_to_remove = [CONFIG_FILE, VOICEPRINT_FILE, MEMORY_FILE, CONV_FILE, "delta_memory.db"]
    for f in files_to_remove:
        if os.path.exists(f):
            try:
                os.remove(f)
                print(f"[Reset] Deleted: {f}")
            except Exception as e:
                print(f"[Reset] Error deleting {f}: {e}")
                
    if os.path.exists(DB_DIR):
        try:
            shutil.rmtree(DB_DIR)
            print("[Reset] Cleared memory_db/ directory")
        except Exception:
            pass

def is_first_run() -> bool:
    """Check if the assistant is running for the first time or requires setup."""
    if not os.path.exists(CONFIG_FILE) or not os.path.exists(VOICEPRINT_FILE):
        return True
    try:
        with open(CONFIG_FILE, "r") as f:
            cfg = json.load(f)
            return cfg.get("first_run", True)
    except:
        return True

def get_user_config() -> dict:
    """Load user configuration."""
    default_cfg = {
        "first_run": True,
        "master_name": "Prakhar",
        "master_password": "Delta Password 123",
        "wake_word": "hey delta",
        "mic_permission_granted": True,
        "voice_registered": False,
        "setup_completed_at": None
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                default_cfg.update(json.load(f))
        except:
            pass
    return default_cfg

def save_user_config(cfg: dict):
    """Save user configuration."""
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(cfg, f, indent=2)
    except Exception as e:
        print(f"Error saving user config: {e}")


class SetupWizardWindow(ctk.CTkToplevel):
    def __init__(self, parent, on_complete_callback=None):
        super().__init__(parent)
        self.parent = parent
        self.on_complete_callback = on_complete_callback
        
        self.title("Delta AI Assistant — Master Onboarding & Security Setup")
        self.geometry("640x540")
        self.resizable(False, False)
        
        self.attributes("-topmost", True)
        self.grab_set()
        
        self.config_data = get_user_config()
        self.current_step = 1
        
        self._create_ui()
        self._announce_step(1)

    def _announce_step(self, step: int):
        def _speak():
            try:
                from minimal_tts import minimal_tts
                if step == 1:
                    minimal_tts.speak("Welcome to Delta AI Assistant. I am initializing for the first time. Please enter your name so I can register you as my Master.")
                elif step == 2:
                    name = self.config_data.get("master_name", "Master")
                    minimal_tts.speak(f"Master {name}, please click Register Master Voice and speak for 4 seconds so I can learn your unique voice signature.")
                elif step == 3:
                    minimal_tts.speak("Please set your master security password for voice recovery.")
                elif step == 4:
                    name = self.config_data.get("master_name", "Master")
                    minimal_tts.speak(f"Setup complete, Master {name}! Delta is fully armed and protecting your system.")
            except Exception:
                pass
        threading.Thread(target=_speak, daemon=True).start()

    def _create_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Header Banner
        header = ctk.CTkFrame(self, fg_color="#0F172A", height=75, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        
        ctk.CTkLabel(
            header, 
            text="👑 Delta AI Master Registration Wizard", 
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#3B82F6"
        ).pack(anchor="w", padx=20, pady=(12, 2))
        
        ctk.CTkLabel(
            header, 
            text="Register your Master Identity, Voice Biometrics, and Security Password.", 
            text_color="#94A3B8",
            font=ctk.CTkFont(size=12)
        ).pack(anchor="w", padx=20)

        # Content Card Frame
        self.content_card = ctk.CTkFrame(self, fg_color="#1E293B", corner_radius=10)
        self.content_card.grid(row=1, column=0, sticky="nsew", padx=20, pady=15)
        
        # Footer Action Bar
        footer = ctk.CTkFrame(self, fg_color="transparent", height=50)
        footer.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 15))
        
        self.status_lbl = ctk.CTkLabel(footer, text="Step 1 of 4: Master Identity Registration", text_color="#94A3B8")
        self.status_lbl.pack(side="left")
        
        self.next_btn = ctk.CTkButton(footer, text="Next Step ➔", command=self._on_next_click, fg_color="#3B82F6", width=130)
        self.next_btn.pack(side="right")

        # Show Step 1
        self._show_step_1()

    def _show_step_1(self):
        """Step 1: Master Identity Registration"""
        for child in self.content_card.winfo_children():
            child.destroy()
            
        ctk.CTkLabel(self.content_card, text="👤 1. Master Identity Registration", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=(20, 5))
        ctk.CTkLabel(self.content_card, text="Please enter your name. Delta will recognize you as its sole Master.", text_color="#94A3B8").pack(anchor="w", padx=20, pady=(0, 20))
        
        form = ctk.CTkFrame(self.content_card, fg_color="transparent")
        form.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(form, text="Master's Name:", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, sticky="w", pady=10)
        self.name_entry = ctk.CTkEntry(form, width=300, font=ctk.CTkFont(size=14))
        self.name_entry.grid(row=0, column=1, sticky="w", padx=15, pady=10)
        self.name_entry.insert(0, self.config_data.get("master_name", "Prakhar"))

        ctk.CTkLabel(self.content_card, text="💡 Delta will address you as Master [Name] on every greeting!", text_color="#3B82F6").pack(anchor="w", padx=20, pady=20)

    def _show_step_2(self):
        """Step 2: Voice Registration (Biometric Calibration)"""
        for child in self.content_card.winfo_children():
            child.destroy()
            
        ctk.CTkLabel(self.content_card, text="🎙️ 2. Master Voice Registration (Biometrics)", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=(20, 5))
        ctk.CTkLabel(self.content_card, text="Delta will learn your unique vocal signature to block unauthorized users.", text_color="#94A3B8").pack(anchor="w", padx=20, pady=(0, 15))
        
        self.voice_status_lbl = ctk.CTkLabel(self.content_card, text="Status: Voice signature not enrolled yet.", text_color="#F59E0B", font=ctk.CTkFont(size=13, weight="bold"))
        self.voice_status_lbl.pack(anchor="w", padx=20, pady=10)
        
        self.record_btn = ctk.CTkButton(
            self.content_card, 
            text="🔴 Register Master Voice (4 Sec Recording)", 
            command=self._record_master_voice,
            fg_color="#EF4444",
            hover_color="#DC2626",
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.record_btn.pack(fill="x", padx=20, pady=15)
        
        self.voice_progress = ctk.CTkLabel(self.content_card, text="Click button above and speak out loud continuously into your microphone.", text_color="#94A3B8")
        self.voice_progress.pack(anchor="w", padx=20, pady=5)

    def _record_master_voice(self):
        self.record_btn.configure(state="disabled", text="🎙️ Recording... Speak Now!")
        self.voice_progress.configure(text="Recording 4 seconds of speech audio... Speak clearly into your mic!", text_color="#3B82F6")
        
        def _worker():
            try:
                from speaker_verification import SpeakerVerifier
                verifier = SpeakerVerifier()
                success = verifier.record_and_enroll(duration=4.0)
                
                if success:
                    self.config_data["voice_registered"] = True
                    self.voice_status_lbl.configure(text="✅ Status: Master Voice Registered Successfully!", text_color="#10B981")
                    self.voice_progress.configure(text="Voice signature saved! Only your voice will be granted access.", text_color="#10B981")
                    self.record_btn.configure(text="✅ Voice Registered!", fg_color="#10B981", state="normal")
                    
                    from minimal_tts import minimal_tts
                    minimal_tts.speak("Voice signature registered successfully! You are now locked in as my sole Master.")
                else:
                    self.voice_status_lbl.configure(text="❌ Voice enrollment failed. Try speaking louder.", text_color="#EF4444")
                    self.record_btn.configure(state="normal", text="🔴 Retry Master Voice Registration")
            except Exception as e:
                self.voice_status_lbl.configure(text=f"❌ Error: {e}", text_color="#EF4444")
                self.record_btn.configure(state="normal", text="🔴 Retry Registration")

        threading.Thread(target=_worker, daemon=True).start()

    def _show_step_3(self):
        """Step 3: Master Password Setup"""
        for child in self.content_card.winfo_children():
            child.destroy()
            
        ctk.CTkLabel(self.content_card, text="🔑 3. Set Master Security Password", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=(20, 5))
        ctk.CTkLabel(self.content_card, text="Set a master password phrase for emergency voice re-calibration.", text_color="#94A3B8").pack(anchor="w", padx=20, pady=(0, 20))
        
        form = ctk.CTkFrame(self.content_card, fg_color="transparent")
        form.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(form, text="Master Password:", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, sticky="w", pady=10)
        self.pass_entry = ctk.CTkEntry(form, width=300, show="*", font=ctk.CTkFont(size=14))
        self.pass_entry.grid(row=0, column=1, sticky="w", padx=15, pady=10)
        self.pass_entry.insert(0, self.config_data.get("master_password", "Delta Password 123"))

        ctk.CTkLabel(self.content_card, text="🔒 Mandatory Security Action: Unauthorized voices trigger immediate laptop lock!", text_color="#EF4444", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=20, pady=15)

    def _show_step_4(self):
        """Step 4: Completion"""
        for child in self.content_card.winfo_children():
            child.destroy()
            
        ctk.CTkLabel(self.content_card, text="🎉 Setup Complete — Delta Armed & Ready", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=(20, 5))
        
        box = ctk.CTkFrame(self.content_card, fg_color="#0F172A", corner_radius=8)
        box.pack(fill="both", expand=True, padx=20, pady=10)
        
        master_name = self.config_data.get('master_name', 'Master')
        summary = (
            f"👑 Master Name: {master_name}\n"
            f"🎙️ Master Voice Verification: ENFORCED\n"
            f"🔒 Security Lock On Unauthorized Voice: INSTANT LAPTOP LOCK\n"
            f"🔑 Master Security Password: SET\n"
        )
        ctk.CTkLabel(box, text=summary, font=ctk.CTkFont(family="Consolas", size=13), justify="left").pack(padx=20, pady=20)
        
        self.next_btn.configure(text="Finish & Launch 🚀", fg_color="#10B981")

    def _on_next_click(self):
        if self.current_step == 1:
            if hasattr(self, "name_entry"):
                self.config_data["master_name"] = self.name_entry.get().strip().title() or "Master"
            self.current_step = 2
            self.status_lbl.configure(text="Step 2 of 4: Master Voice Registration")
            self._announce_step(2)
            self._show_step_2()
        elif self.current_step == 2:
            self.current_step = 3
            self.status_lbl.configure(text="Step 3 of 4: Master Security Password")
            self._announce_step(3)
            self._show_step_3()
        elif self.current_step == 3:
            if hasattr(self, "pass_entry"):
                self.config_data["master_password"] = self.pass_entry.get().strip() or "Delta Password 123"
            self.current_step = 4
            self.status_lbl.configure(text="Step 4 of 4: Setup Complete")
            self._announce_step(4)
            self._show_step_4()
        elif self.current_step == 4:
            self.config_data["first_run"] = False
            self.config_data["setup_completed_at"] = time.ctime()
            save_user_config(self.config_data)
            
            self.grab_release()
            self.destroy()
            
            if self.on_complete_callback:
                self.on_complete_callback()
