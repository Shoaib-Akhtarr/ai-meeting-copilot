import subprocess
import ctypes
from typing import Tuple, List

KNOWN_MEETING_PROCESSES = {
    "zoom.exe": "Zoom Meeting",
    "cpthost.exe": "Zoom Meeting",
    "teams.exe": "Microsoft Teams",
    "ms-teams.exe": "Microsoft Teams",
    "discord.exe": "Discord Call",
    "slack.exe": "Slack Huddle / Call",
    "webex.exe": "Cisco Webex",
    "ciscowebexstart.exe": "Cisco Webex",
    "skype.exe": "Skype Call",
}

BROWSERS = {
    "chrome.exe": "Google Chrome",
    "msedge.exe": "Microsoft Edge",
    "brave.exe": "Brave Browser",
    "firefox.exe": "Mozilla Firefox",
    "opera.exe": "Opera Browser",
}


def get_visible_window_titles() -> List[str]:
    """Retrieve all visible top-level window titles using Win32 API."""
    user32 = ctypes.windll.user32
    titles = []

    def enum_windows_proc(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                title = buff.value.strip()
                if title:
                    titles.append(title)
        return True

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    user32.EnumWindows(WNDENUMPROC(enum_windows_proc), 0)
    return titles


def detect_meeting_software() -> Tuple[str, str]:
    """
    Scans active system processes and window titles.
    Returns (software_name, detection_details).
    """
    # 1. First inspect window titles for explicit meeting titles
    try:
        window_titles = get_visible_window_titles()
        for title in window_titles:
            lower = title.lower()
            if "meet -" in lower or "google meet" in lower:
                return ("Google Meet", f"Active window: '{title[:40]}...'")
            if "zoom meeting" in lower or "zoom webinar" in lower:
                return ("Zoom", f"Active window: '{title[:40]}...'")
            if "microsoft teams" in lower or "teams meeting" in lower:
                return ("Microsoft Teams", f"Active window: '{title[:40]}...'")
            if "discord" in lower and ("voice" in lower or "call" in lower):
                return ("Discord", f"Active window: '{title[:40]}...'")
    except Exception as e:
        print(f"Window title check error: {e}")

    # 2. Inspect running processes via tasklist
    try:
        raw_output = subprocess.check_output(
            "tasklist /fo csv /nh",
            shell=True,
            stderr=subprocess.DEVNULL
        ).decode("utf-8", errors="ignore")
        
        proc_names = set()
        for line in raw_output.splitlines():
            parts = line.split(",")
            if parts and len(parts) > 0:
                pname = parts[0].strip(' "').lower()
                proc_names.add(pname)

        # Match against known meeting tools
        for proc, name in KNOWN_MEETING_PROCESSES.items():
            if proc in proc_names:
                return (name, f"Process detected: {proc}")

        # Check if browser is running (common for Google Meet / Web Zoom)
        for proc, name in BROWSERS.items():
            if proc in proc_names:
                return (f"{name} (Google Meet / Web Call)", f"Browser running: {proc}")

    except Exception as e:
        print(f"Process scan error: {e}")

    return ("System Audio (Universal)", "Listening to all default speaker output")
