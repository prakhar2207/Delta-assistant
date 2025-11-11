# test_minimal.py
import customtkinter as ctk
import threading
import time

class MinimalTestApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Minimal Test")
        self.geometry("400x300")
        
        self.is_processing = False
        
        # Test button
        self.test_btn = ctk.CTkButton(self, text="Test Command", command=self.test_command)
        self.test_btn.pack(pady=20)
        
        # Status label
        self.status_label = ctk.CTkLabel(self, text="Ready")
        self.status_label.pack()
        
        # Text box
        self.text_box = ctk.CTkTextbox(self, height=150)
        self.text_box.pack(pady=10, padx=10, fill="both", expand=True)
        
    def add_text(self, text):
        self.text_box.insert("end", text + "\n")
        self.text_box.see("end")
        
    def test_command(self):
        if self.is_processing:
            self.add_text("⚠️ Already processing, ignoring...")
            return
            
        self.is_processing = True
        self.status_label.configure(text="Processing...")
        self.add_text("🔄 Starting test command...")
        
        # Simulate processing in thread
        thread = threading.Thread(target=self._process_test, daemon=True)
        thread.start()
        
    def _process_test(self):
        try:
            self.add_text("🧠 Processing in thread...")
            time.sleep(2)  # Simulate work
            self.add_text("✅ Processing complete!")
            
        except Exception as e:
            self.add_text(f"❌ Error: {e}")
        finally:
            # CRITICAL: Reset the flag in main thread
            self.after(0, self._reset_processing)
            
    def _reset_processing(self):
        self.is_processing = False
        self.status_label.configure(text="Ready")
        self.add_text("🔄 State reset - ready for next command")

if __name__ == "__main__":
    app = MinimalTestApp()
    app.mainloop()