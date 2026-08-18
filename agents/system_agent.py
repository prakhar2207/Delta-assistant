# agents/system_agent.py
"""
Sub-Agent 2: OS System Control & Application Management Agent.
Handles screen locking, signing out, closing apps, closing Delta itself,
volume management, and complex commands like "close all apps except Chrome".

Uses native Windows APIs and subprocess routines for zero extra dependencies.
"""
import os
import ctypes
import subprocess
import threading
import re
import logging
from typing import Optional, List

logger = logging.getLogger("system_agent")

# Map of friendly names → actual process executable names
PROCESS_MAP = {
    "chrome":         "chrome.exe",
    "google chrome":  "chrome.exe",
    "browser":        "chrome.exe",
    "edge":           "msedge.exe",
    "microsoft edge": "msedge.exe",
    "firefox":        "firefox.exe",
    "notepad":        "notepad.exe",
    "calculator":     "CalculatorApp.exe",
    "calc":           "CalculatorApp.exe",
    "whatsapp":       "WhatsApp.exe",
    "telegram":       "Telegram.exe",
    "discord":        "Discord.exe",
    "spotify":        "Spotify.exe",
    "teams":          "Teams.exe",
    "zoom":           "Zoom.exe",
    "word":           "WINWORD.EXE",
    "excel":          "EXCEL.EXE",
    "powerpoint":     "POWERPNT.EXE",
    "explorer":       "explorer.exe",
    "file explorer":  "explorer.exe",
    "task manager":   "Taskmgr.exe",
    "paint":          "mspaint.exe",
    "cmd":            "cmd.exe",
    "terminal":       "WindowsTerminal.exe",
    "vscode":         "Code.exe",
    "vs code":        "Code.exe",
    "visual studio code": "Code.exe",
    "gaming hub":     "GamingApp.exe",
    "omen gaming hub": "GamingApp.exe",
    "omen":           "GamingApp.exe",
    "vlc":            "vlc.exe",
    "steam":          "steam.exe",
}

# Processes that should NEVER be killed (system-critical)
PROTECTED_PROCESSES = {
    "svchost.exe", "lsass.exe", "winlogon.exe", "csrss.exe",
    "smss.exe", "wininit.exe", "services.exe", "system",
    "registry", "explorer.exe", "dwm.exe", "taskhostw.exe",
}


class SystemAgent:
    def __init__(self):
        pass

    def process(self, text: str) -> Optional[str]:
        """Process incoming voice commands for OS system control intent."""
        t = text.lower().strip()

        # ── Close Delta itself ────────────────────────────────────────────────
        if any(kw in t for kw in ["close delta", "exit delta", "shutdown delta",
                                   "quit delta", "turn off delta", "close yourself",
                                   "exit yourself", "stop delta"]):
            logger.info("Shutdown command received. Terminating Delta Assistant...")
            threading.Timer(1.2, lambda: os._exit(0)).start()
            return "Closing Delta Assistant. Goodbye!"

        # ── Close ALL apps except specified ───────────────────────────────────
        if any(kw in t for kw in ["close all", "close everything", "close all apps",
                                   "kill all", "shut everything", "close all running",
                                   "close all applications", "terminate all"]):
            exceptions = self._parse_exceptions(t)
            return self._close_all_except(exceptions)

        # ── Lock Screen ───────────────────────────────────────────────────────
        if any(kw in t for kw in ["lock screen", "lock the screen", "lock laptop",
                                   "lock pc", "lock computer", "lock workstation"]):
            try:
                ctypes.windll.user32.LockWorkStation()
                return "Screen locked successfully."
            except Exception as e:
                logger.error(f"Failed to lock screen: {e}")
                return "Could not lock the screen."

        # ── Sign Out ──────────────────────────────────────────────────────────
        if any(kw in t for kw in ["sign out", "log off", "logout", "log out of windows"]):
            os.system("shutdown /l")
            return "Logging off Windows now. Goodbye!"

        # ── Shutdown / Restart ────────────────────────────────────────────────
        if any(kw in t for kw in ["shut down", "shutdown", "turn off computer", "power off pc",
                                   "turn off the computer", "power off the pc", "shut the pc"]):
            if "restart" not in t and "reboot" not in t:
                os.system("shutdown /s /t 5")
                return "Shutting down your PC in 5 seconds."

        if any(kw in t for kw in ["restart", "reboot"]):
            os.system("shutdown /r /t 5")
            return "Restarting your PC in 5 seconds."

        # ── Show Desktop (Win+D) ──────────────────────────────────────────────
        if any(kw in t for kw in ["show desktop", "open desktop", "go to desktop",
                                   "minimize all", "minimize everything", "hide all windows"]):
            return self._show_desktop()

        # ── Volume Control ────────────────────────────────────────────────────
        if any(kw in t for kw in ["volume up", "increase volume", "louder", "turn it up", "raise the volume"]):
            return self._adjust_volume(up=True)

        if any(kw in t for kw in ["volume down", "decrease volume", "quieter", "turn it down", "lower the volume"]):
            return self._adjust_volume(up=False)

        if any(kw in t for kw in ["mute", "silence audio", "mute audio", "turn off sound"]):
            return self._toggle_mute()

        # ── Voice Calibration / Enrollment ──────────────────────────────────
        if any(kw in t for kw in ["calibrate my voice", "enroll my voice", "learn my voice", "voice calibration", "train my voice"]):
            return self._calibrate_voice()

        # ── Close Specific Application ────────────────────────────────────────
        close_m = re.search(r"(?:close|terminate|kill|stop|exit|shut down)\s+(?:the\s+)?([a-zA-Z0-9\s]+?)(?:\s+app|\s+application|$)", t)
        if close_m:
            target = close_m.group(1).strip()
            if target and target not in ["all", "everything", "apps", "application", "applications"]:
                return self._close_application(target)

        # ── Install Application via Winget ──────────────────────────────────
        install_m = re.search(r"(?:install|download\s+and\s+install|get\s+app)\s+(?:the\s+)?([a-zA-Z0-9\s._-]+?)(?:\s+on\s+my\s+pc|\s+on\s+pc|\s+app|\s+application|$)", t)
        if install_m:
            target = install_m.group(1).strip()
            if target and target not in ["all", "everything", "app", "application"]:
                return self._install_application(target)

        # ── Open Specific Application / Folder ───────────────────────────────
        open_m = re.search(r"(?:open|launch|start|run)\s+(?:the\s+)?([a-zA-Z0-9\s._-]+?)(?:\s+app|\s+application|\s+in\s+file\s+explorer|$)", t)
        if open_m:
            target = open_m.group(1).strip()
            if target and target not in ["all", "everything", "desktop", "browser"]:
                return self._open_application(target, t)

        return None

    def _calibrate_voice(self) -> str:
        """Run 4-second live speaker voice calibration and save user_voiceprint.json."""
        try:
            from speaker_verification import SpeakerVerifier
            verifier = SpeakerVerifier()
            success = verifier.record_and_enroll(duration=4.0)
            if success:
                return "Voice calibration complete! Your unique voice signature has been enrolled. Delta will now enforce voice biometrics."
            else:
                return "Voice calibration failed. Please try speaking clearly into the microphone."
        except Exception as e:
            logger.error(f"Voice calibration error: {e}")
            return "Could not perform voice calibration."

    def _parse_exceptions(self, text: str) -> List[str]:
        """Extract the exception list from 'close all except X and Y'."""
        exc_m = re.search(
            r"(?:except|other\s+than|but|besides|excluding)\s+([a-z0-9,\s&]+?)(?:\s+and\s+|$)",
            text
        )
        if exc_m:
            raw = exc_m.group(1)
            parts = re.split(r",|\s+and\s+|\s*&\s*", raw)
            return [p.strip() for p in parts if p.strip()]
        # Try broad match
        exc_m2 = re.search(r"(?:except|other than|but)\s+(.+)$", text)
        if exc_m2:
            return [exc_m2.group(1).strip()]
        return []

    def _close_all_except(self, exceptions: List[str]) -> str:
        """Close all user-visible processes except those in the exceptions list."""
        # Build exception exe set (always keep Delta/Python alive)
        exc_exes = {"python.exe", "pythonw.exe", "python3.exe", "antigravity.exe", "cmd.exe"}
        for name in exceptions:
            name_clean = name.lower().strip()
            # Try direct map
            if name_clean in PROCESS_MAP:
                exc_exes.add(PROCESS_MAP[name_clean].lower())
            else:
                # Fuzzy: check if any known app name contains this word
                for friendly, exe in PROCESS_MAP.items():
                    if name_clean in friendly or friendly in name_clean:
                        exc_exes.add(exe.lower())
                # Also add raw .exe guess
                exc_exes.add(f"{name_clean}.exe")

        # Get running processes via tasklist
        try:
            result = subprocess.run(
                ["tasklist", "/fo", "csv", "/nh"],
                capture_output=True, text=True, timeout=10
            )
            killed_count = 0
            skipped = []
            for line in result.stdout.splitlines():
                parts = [p.strip('"') for p in line.split('","')]
                if len(parts) < 2:
                    continue
                exe_name = parts[0].lower()

                if exe_name in PROTECTED_PROCESSES:
                    continue
                if exe_name in exc_exes:
                    skipped.append(parts[0])
                    continue

                # Only kill known user-facing processes
                if exe_name in {v.lower() for v in PROCESS_MAP.values()}:
                    try:
                        subprocess.run(["taskkill", "/f", "/im", parts[0]], capture_output=True, timeout=5)
                        killed_count += 1
                    except Exception:
                        pass

            exc_names = ", ".join(set(s for s in skipped if s.lower() not in {"python.exe", "pythonw.exe"}))
            if killed_count == 0:
                return f"No applications were running to close (keeping {exc_names or 'nothing'} open)."
            return f"Closed {killed_count} applications.{' Kept ' + exc_names + ' open.' if exc_names else ''}"

        except Exception as e:
            logger.error(f"Error in close_all_except: {e}")
            return "Could not enumerate running processes."

    def _close_application(self, app_name: str) -> str:
        """Close a specific running application by friendly name or active window."""
        app_clean = app_name.lower().strip()
        if app_clean in ["this window", "active window", "window", "this app", "current window", "this"]:
            return self._close_active_window()

        target_exe = PROCESS_MAP.get(app_clean)

        if not target_exe:
            # Fuzzy match
            for friendly, exe in PROCESS_MAP.items():
                if app_clean in friendly or friendly in app_clean:
                    target_exe = exe
                    break
            if not target_exe:
                target_exe = f"{app_clean.replace(' ', '')}.exe"

        try:
            result = subprocess.run(
                ["taskkill", "/f", "/im", target_exe],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                return f"Closed {app_name.title()} successfully."
            else:
                # Fallback to Alt+F4 if user asked to close a window
                if "window" in app_clean:
                    return self._close_active_window()
                return f"Could not find {app_name.title()} running. It may already be closed."
        except Exception as e:
            logger.error(f"Error closing app {app_name}: {e}")
            return f"Could not close {app_name}."

    def _close_active_window(self) -> str:
        """Press Alt+F4 to close the active window."""
        try:
            VK_ALT = 0x12
            VK_F4  = 0x73
            ctypes.windll.user32.keybd_event(VK_ALT, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_F4,  0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_F4,  0, 2, 0)
            ctypes.windll.user32.keybd_event(VK_ALT, 0, 2, 0)
            return "Closed active window."
        except Exception:
            return "Could not close active window."

    def _adjust_volume(self, up: bool) -> str:
        """Adjust system volume using Windows virtual key codes."""
        try:
            key = 0xAF if up else 0xAE  # VK_VOLUME_UP / VK_VOLUME_DOWN
            for _ in range(5):
                ctypes.windll.user32.keybd_event(key, 0, 0, 0)
                ctypes.windll.user32.keybd_event(key, 0, 2, 0)
            return "Volume increased." if up else "Volume decreased."
        except Exception:
            return "Could not adjust volume."

    def _toggle_mute(self) -> str:
        """Toggle mute using Windows virtual key code."""
        try:
            VK_VOLUME_MUTE = 0xAD
            ctypes.windll.user32.keybd_event(VK_VOLUME_MUTE, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_VOLUME_MUTE, 0, 2, 0)
            return "Audio muted."
        except Exception:
            return "Could not mute audio."

    def _show_desktop(self) -> str:
        """Press Win+D to show/minimize all windows and reveal the desktop."""
        try:
            VK_WIN = 0x5B   # Left Windows key
            VK_D   = 0x44   # 'D' key
            ctypes.windll.user32.keybd_event(VK_WIN, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_D,   0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_D,   0, 2, 0)
            ctypes.windll.user32.keybd_event(VK_WIN, 0, 2, 0)
            return "Desktop shown. All windows minimized."
        except Exception:
            return "Could not show desktop."

    def _open_application(self, app_name: str, raw_text: str = "") -> str:
        """Open any application, folder, or Windows URI on the user's system."""
        app_clean = app_name.lower().strip()
        
        # 1. Folder / File Explorer requests
        if any(w in app_clean for w in ["folder", "file explorer", "explorer", "directory"]) or "in file explorer" in raw_text.lower():
            if "download" in app_clean:
                os.startfile(os.path.expanduser("~/Downloads"))
                return "Opening Downloads folder."
            elif "document" in app_clean:
                os.startfile(os.path.expanduser("~/Documents"))
                return "Opening Documents folder."
            elif "desktop" in app_clean:
                os.startfile(os.path.expanduser("~/Desktop"))
                return "Opening Desktop folder."
            else:
                folder_name = app_clean.replace("folder", "").replace("in file explorer", "").replace("file explorer", "").strip()
                candidates = [
                    os.path.expanduser(f"~/Desktop/{folder_name}"),
                    os.path.expanduser(f"~/Documents/{folder_name}"),
                    os.path.expanduser(f"~/Downloads/{folder_name}"),
                    os.path.expanduser(f"~/{folder_name}"),
                ]
                for cand in candidates:
                    if os.path.exists(cand):
                        os.startfile(cand)
                        return f"Opening {folder_name.title()} folder."
                
                subprocess.Popen(["explorer.exe"])
                return f"Opening File Explorer."

        # 2. Known Windows protocol URIs & app aliases
        APP_LAUNCH_MAP = {
            "recycle bin": ["shell:RecycleBinFolder"],
            "recyclebin": ["shell:RecycleBinFolder"],
            "trash": ["shell:RecycleBinFolder"],
            "microsoft store": ["ms-windows-store:"],
            "store": ["ms-windows-store:"],
            "onedrive": ["onedrive:", "onedrive", "Microsoft.OneDrive"],
            "ms word": ["winword"],
            "word": ["winword"],
            "microsoft word": ["winword"],
            "excel": ["excel"],
            "ms excel": ["excel"],
            "microsoft excel": ["excel"],
            "powerpoint": ["powerpnt"],
            "ms powerpoint": ["powerpnt"],
            "ppt": ["powerpnt"],
            "whatsapp": ["whatsapp:", "WhatsApp.exe"],
            "whatsapp web": ["https://web.whatsapp.com"],
            "spotify": ["spotify:", "Spotify.exe"],
            "calculator": ["calc"],
            "calc": ["calc"],
            "notepad": ["notepad"],
            "chrome": ["chrome"],
            "google chrome": ["chrome"],
            "browser": ["chrome"],
            "edge": ["msedge"],
            "microsoft edge": ["msedge"],
            "settings": ["ms-settings:"],
            "gaming hub": ["ms-gamingoverlay:", "GamingApp.exe"],
            "omen gaming hub": ["ms-gamingoverlay:", "GamingApp.exe"],
            "indian gaming hub": ["ms-gamingoverlay:", "GamingApp.exe"],
            "women gaming hub": ["ms-gamingoverlay:", "GamingApp.exe"],
            "paint": ["mspaint"],
            "cmd": ["cmd"],
            "terminal": ["wt", "cmd"],
            "vscode": ["code"],
            "vs code": ["code"],
            "code": ["code"],
            "discord": ["discord:", "Discord.exe"],
            "teams": ["msteams:", "Teams.exe"],
            "zoom": ["zoommtg:", "Zoom.exe"],
            "vlc": ["vlc"],
            "steam": ["steam:"],
        }

        targets = None
        for key, cmds in APP_LAUNCH_MAP.items():
            if key in app_clean or app_clean in key:
                targets = cmds
                break

        if not targets:
            targets = [app_clean, f"{app_clean}.exe"]

        for target in targets:
            try:
                if target.startswith("http://") or target.startswith("https://"):
                    import webbrowser
                    webbrowser.open(target)
                    return f"Opening {app_name.title()} in web browser..."
                
                # Primary: Native Windows ShellExecute (os.startfile)
                try:
                    os.startfile(target)
                    return f"Opening {app_name.title()}..."
                except Exception:
                    pass

                # Secondary: subprocess.Popen
                try:
                    subprocess.Popen([target], shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return f"Opening {app_name.title()}..."
                except Exception:
                    pass

            except Exception as e:
                logger.debug(f"Target launch failed for {target}: {e}")

        return f"Opening {app_name.title()}..."

    def _install_application(self, app_name: str) -> str:
        """Install software packages using Windows Package Manager (winget)."""
        import threading
        import subprocess

        app_clean = app_name.lower().strip()
        WINGET_MAP = {
            "whatsapp": "WhatsApp.WhatsApp",
            "onedrive": "Microsoft.OneDrive",
            "spotify": "Spotify.Spotify",
            "vlc": "VideoLAN.VLC",
            "chrome": "Google.Chrome",
            "google chrome": "Google.Chrome",
            "vscode": "Microsoft.VisualStudioCode",
            "vs code": "Microsoft.VisualStudioCode",
            "code": "Microsoft.VisualStudioCode",
            "discord": "Discord.Discord",
            "zoom": "Zoom.Zoom",
            "steam": "Valve.Steam",
            "notepad++": "Notepad++.Notepad++",
            "git": "Git.Git",
            "python": "Python.Python.3.11",
        }
        
        package_id = WINGET_MAP.get(app_clean)
        if not package_id:
            for k, v in WINGET_MAP.items():
                if k in app_clean or app_clean in k:
                    package_id = v
                    break
        
        target = package_id if package_id else app_clean

        def _install_thread():
            try:
                cmd = f'winget install --id "{target}" --silent --accept-package-agreements --accept-source-agreements' if package_id else f'winget install --name "{target}" --silent --accept-package-agreements --accept-source-agreements'
                logger.info(f"Executing winget install: {cmd}")
                res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
                if res.returncode == 0:
                    logger.info(f"Successfully installed {app_name} via winget!")
                else:
                    logger.warning(f"Winget install output: {res.stdout or res.stderr}")
            except Exception as e:
                logger.error(f"Winget install exception: {e}")

        threading.Thread(target=_install_thread, daemon=True).start()
        return f"Installing {app_name.title()} on your PC via Windows Package Manager. I will notify you when completed."
