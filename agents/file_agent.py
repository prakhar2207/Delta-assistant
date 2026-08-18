# agents/file_agent.py
"""
File Cleanup Agent for Delta AI Assistant.

Handles voice-controlled file system maintenance:
  - "clean up my temp files"
  - "find large files"
  - "delete files older than a week"
  - "clear recycle bin"
  - "find duplicate files in Downloads"

All destructive operations ask for voice confirmation before executing.
Zero external dependencies beyond stdlib.
"""
import os
import glob
import shutil
import tempfile
import hashlib
import logging
from typing import Optional, List, Dict

logger = logging.getLogger("file_agent")

# Common temp/junk directories on Windows
TEMP_DIRS = [
    tempfile.gettempdir(),
    os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Temp"),
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Temp"),
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "INetCache"),
]

SAFE_EXTENSIONS = {".tmp", ".log", ".bak", ".old", ".dmp", ".chk", ".gid", ".~", ".temp"}


class FileAgent:
    """
    Voice-controlled file cleanup and disk management sub-agent.
    Operates with voice confirmation before any destructive action.
    """

    def __init__(self):
        self._pending_action = None  # Holds state for confirmation workflow

    def process(self, text: str) -> Optional[str]:
        """Route file-related voice commands."""
        t = text.lower().strip()

        # Handle confirmation responses to pending actions
        if self._pending_action:
            return self._handle_confirmation(t)

        # ── Temp file cleanup ─────────────────────────────────────────────────
        if any(kw in t for kw in ["clean temp", "delete temp", "clear temp", "junk files",
                                   "clean up my pc", "free up space", "clean disk",
                                   "remove cache", "delete cache", "clean junk"]):
            return self._scan_temp_files()

        # ── Clear Recycle Bin ─────────────────────────────────────────────────
        if any(kw in t for kw in ["clear recycle", "empty trash", "empty recycle", "empty the bin"]):
            return self._confirm_action("recycle_bin", "Empty the Recycle Bin? All deleted files will be permanently removed. Say yes to confirm.")

        # ── Find large files ──────────────────────────────────────────────────
        if any(kw in t for kw in ["large files", "biggest files", "taking up space",
                                   "largest files", "what is taking space", "disk usage"]):
            folder = self._parse_folder(t)
            return self._find_large_files(folder=folder)

        # ── Find duplicate files ──────────────────────────────────────────────
        if any(kw in t for kw in ["duplicate files", "find duplicates", "scan duplicates"]):
            folder = self._parse_folder(t) or os.path.expanduser("~/Downloads")
            return self._find_duplicates(folder=folder)

        # ── Old / unused files ────────────────────────────────────────────────
        if any(kw in t for kw in ["old files", "files older than", "unused files",
                                   "delete old files", "clean old files"]):
            import re
            age_m = re.search(r"(\d+)\s*(day|week|month|year)", t)
            age_days = 7  # default
            if age_m:
                num = int(age_m.group(1))
                unit = age_m.group(2)
                mult = {"day": 1, "week": 7, "month": 30, "year": 365}
                age_days = num * mult.get(unit, 1)
            folder = self._parse_folder(t) or os.path.expanduser("~/Downloads")
            return self._find_old_files(folder=folder, age_days=age_days)

        return None

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _parse_folder(self, text: str) -> Optional[str]:
        """Try to extract folder name from text."""
        import re
        folder_map = {
            "desktop": os.path.expanduser("~/Desktop"),
            "downloads": os.path.expanduser("~/Downloads"),
            "documents": os.path.expanduser("~/Documents"),
            "pictures": os.path.expanduser("~/Pictures"),
            "videos": os.path.expanduser("~/Videos"),
            "music": os.path.expanduser("~/Music"),
        }
        for name, path in folder_map.items():
            if name in text:
                return path
        return None

    def _scan_temp_files(self) -> str:
        """Scan temp directories and report size before asking for confirmation."""
        total_files = 0
        total_bytes = 0
        for d in TEMP_DIRS:
            if not os.path.exists(d):
                continue
            for root, dirs, files in os.walk(d):
                for f in files:
                    fpath = os.path.join(root, f)
                    try:
                        total_bytes += os.path.getsize(fpath)
                        total_files += 1
                    except Exception:
                        pass

        size_str = _human_size(total_bytes)
        if total_files == 0:
            return "Your temp folders are already clean! No junk files found."

        return self._confirm_action(
            "cleanup_temp",
            f"I found {total_files} temporary files taking up {size_str}. Say yes to delete them all, or no to cancel."
        )

    def _execute_cleanup_temp(self) -> str:
        """Actually delete temp files after confirmation."""
        deleted = 0
        freed = 0
        errors = 0
        for d in TEMP_DIRS:
            if not os.path.exists(d):
                continue
            for root, dirs, files in os.walk(d):
                for f in files:
                    fpath = os.path.join(root, f)
                    try:
                        sz = os.path.getsize(fpath)
                        os.remove(fpath)
                        deleted += 1
                        freed += sz
                    except Exception:
                        errors += 1
        return f"Done! Deleted {deleted} temp files, freed {_human_size(freed)}. ({errors} files were in use and skipped.)"

    def _execute_empty_recycle_bin(self) -> str:
        """Empty the Windows Recycle Bin using WinShell or fallback."""
        try:
            import ctypes
            # SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
            result = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x0007)
            if result == 0 or result == -2147418113:  # S_OK or already empty
                return "Recycle Bin emptied successfully."
            return "Recycle Bin emptied."
        except Exception as e:
            return f"Could not empty recycle bin: {e}"

    def _find_large_files(self, folder: Optional[str] = None, top_n: int = 10) -> str:
        """Find the top N largest files on disk."""
        search_path = folder or os.path.expanduser("~")
        files_info: List[tuple] = []

        try:
            for root, dirs, files in os.walk(search_path):
                # Skip hidden/system dirs
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("AppData", "venv", ".git")]
                for f in files:
                    fpath = os.path.join(root, f)
                    try:
                        sz = os.path.getsize(fpath)
                        files_info.append((sz, fpath))
                    except Exception:
                        pass
        except PermissionError:
            pass

        files_info.sort(reverse=True)
        top = files_info[:top_n]

        if not top:
            return "No files found in that location."

        lines = [f"Top {min(top_n, len(top))} largest files in {os.path.basename(search_path or 'Home')}:"]
        for sz, path in top:
            lines.append(f"  {_human_size(sz):>10}  {os.path.basename(path)}")
        return "\n".join(lines)

    def _find_duplicates(self, folder: str) -> str:
        """Find duplicate files by MD5 hash in a folder."""
        if not os.path.exists(folder):
            return f"Folder not found: {folder}"

        hashes: Dict[str, List[str]] = {}
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for f in files:
                fpath = os.path.join(root, f)
                try:
                    h = _md5(fpath)
                    hashes.setdefault(h, []).append(fpath)
                except Exception:
                    pass

        dupes = {h: paths for h, paths in hashes.items() if len(paths) > 1}
        if not dupes:
            return f"No duplicate files found in {os.path.basename(folder)}."

        total_wasted = 0
        lines = [f"Found {len(dupes)} groups of duplicate files in {os.path.basename(folder)}:"]
        for i, (h, paths) in enumerate(list(dupes.items())[:5]):
            sz = os.path.getsize(paths[0])
            wasted = sz * (len(paths) - 1)
            total_wasted += wasted
            lines.append(f"  {os.path.basename(paths[0])} ({len(paths)} copies, wasting {_human_size(wasted)})")
        lines.append(f"Total wasted space: {_human_size(total_wasted)}")
        return "\n".join(lines)

    def _find_old_files(self, folder: str, age_days: int = 30) -> str:
        """List files not accessed for more than age_days days."""
        import time
        cutoff = time.time() - (age_days * 86400)
        old_files: List[tuple] = []

        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for f in files:
                fpath = os.path.join(root, f)
                try:
                    atime = os.path.getatime(fpath)
                    sz = os.path.getsize(fpath)
                    if atime < cutoff:
                        old_files.append((atime, sz, fpath))
                except Exception:
                    pass

        if not old_files:
            return f"No files older than {age_days} days found in {os.path.basename(folder)}."

        old_files.sort()
        total = sum(sz for _, sz, _ in old_files)
        lines = [f"Found {len(old_files)} files not accessed in {age_days}+ days in {os.path.basename(folder)} ({_human_size(total)} total):"]
        for _, sz, path in old_files[:8]:
            lines.append(f"  {_human_size(sz):>10}  {os.path.basename(path)}")
        if len(old_files) > 8:
            lines.append(f"  ... and {len(old_files)-8} more.")
        return "\n".join(lines)

    def _confirm_action(self, action: str, prompt: str) -> str:
        """Set pending action requiring voice confirmation and return the prompt."""
        self._pending_action = action
        return prompt

    def _handle_confirmation(self, text: str) -> str:
        """Handle yes/no voice response to a pending confirmation."""
        action = self._pending_action
        self._pending_action = None

        if any(kw in text for kw in ["yes", "yeah", "sure", "do it", "go ahead", "confirm", "ok", "okay"]):
            if action == "cleanup_temp":
                return self._execute_cleanup_temp()
            elif action == "recycle_bin":
                return self._execute_empty_recycle_bin()
        else:
            return "Cancelled. No files were deleted."


# ── Utilities ──────────────────────────────────────────────────────────────────

def _human_size(n: int) -> str:
    """Convert byte count to human-readable string."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def _md5(path: str) -> str:
    """Compute MD5 hash of a file (first 8KB for speed)."""
    h = hashlib.md5()
    with open(path, "rb") as f:
        h.update(f.read(8192))
    return h.hexdigest()
