import ctypes
import threading
from ctypes import wintypes
from typing import Callable

MODIFIERS = {"alt": 0x1, "ctrl": 0x2, "strg": 0x2, "shift": 0x4, "win": 0x8}
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012


def _key_code(name: str) -> int:
    if len(name) == 1 and name.isalnum() and name.isascii():
        return ord(name.upper())
    if name[:1].upper() == "F" and name[1:].isdigit() and 1 <= int(name[1:]) <= 24:
        return 0x6F + int(name[1:])
    raise ValueError(f"Unbekannte Taste: {name!r}")


def parse_hotkey(text: str) -> tuple[int, int]:
    parts = [p.strip() for p in text.split("+") if p.strip()]
    if len(parts) < 2:
        raise ValueError("Ein Hotkey braucht mindestens einen Modifier und eine Taste")
    mods = 0
    for part in parts[:-1]:
        if part.lower() not in MODIFIERS:
            raise ValueError(f"Unbekannter Modifier: {part!r}")
        mods |= MODIFIERS[part.lower()]
    return mods, _key_code(parts[-1])


class HotkeyListener:
    """Globaler Hotkey ueber RegisterHotKey (kein Tastatur-Hook, anti-cheat-freundlich)."""

    def __init__(self, on_press: Callable[[], None]):
        self.on_press = on_press
        self._thread: threading.Thread | None = None
        self._thread_id = 0

    def start(self, hotkey: str) -> bool:
        self.stop()
        mods, vk = parse_hotkey(hotkey)
        ready = threading.Event()
        result: list[bool] = []

        def run():
            user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
            self._thread_id = kernel32.GetCurrentThreadId()
            ok = bool(user32.RegisterHotKey(None, 1, mods | MOD_NOREPEAT, vk))
            result.append(ok)
            ready.set()
            if not ok:
                return
            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY:
                    self.on_press()
            user32.UnregisterHotKey(None, 1)

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        ready.wait(2)
        return bool(result and result[0])

    def stop(self) -> None:
        if self._thread and self._thread.is_alive():
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
            self._thread.join(2)
        self._thread = None
