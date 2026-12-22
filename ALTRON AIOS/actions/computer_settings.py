import os
import platform
import subprocess
import time
from ctypes import cast, POINTER

try:
    import screen_brightness_control as sbc
except ImportError:
    sbc = None

try:
    import pythoncom
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
except ImportError:
    AudioUtilities = None
    pythoncom = None

try:
    import pyautogui
    pyautogui.FAILSAFE = False
except ImportError:
    pyautogui = None


# --- BRIGHTNESS CONTROLS ---

def set_brightness(level: int) -> str:
    level = max(0, min(100, int(level)))
    if sbc is not None:
        try:
            sbc.set_brightness(level)
            return f"Brightness set to {level}%."
        except Exception:
            pass

    if platform.system() == "Windows":
        try:
            cmd = f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, {level})"
            subprocess.run(["powershell", "-Command", cmd], capture_output=True, timeout=3)
            return f"Brightness set to {level}%."
        except Exception as e:
            return f"Failed to set brightness: {e}"

    return "Brightness control not supported on this driver."


def get_brightness() -> str:
    if sbc is not None:
        try:
            current = sbc.get_brightness()
            return f"Current brightness is {current}%."
        except Exception:
            pass
    return "Brightness status unavailable."


# --- VOLUME CONTROLS ---

def set_volume(level: int) -> str:
    if platform.system() != "Windows":
        return "Volume control is configured for Windows."
    
    if AudioUtilities is None:
        return "Error: Volume dependencies not installed."

    try:
        if pythoncom:
            try:
                pythoncom.CoInitialize()
            except Exception:
                pass

        level = max(0, min(100, int(level)))
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        
        scalar_val = level / 100.0
        volume.SetMasterScalarVolume(scalar_val, None)
        return f"Volume set to {level}%."
    except Exception as e:
        return f"Failed to adjust volume: {e}"


def mute_volume(mute: bool = True) -> str:
    if AudioUtilities is None:
        return "Error: Volume dependencies not installed."
    try:
        if pythoncom:
            try:
                pythoncom.CoInitialize()
            except Exception:
                pass

        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        volume.SetMute(1 if mute else 0, None)
        state = "muted" if mute else "unmuted"
        return f"System audio {state}."
    except Exception as e:
        return f"Failed to change mute state: {e}"


# --- WINDOW MANAGEMENT ---

def take_screenshot(filepath: str = "screenshot.png") -> str:
    if pyautogui is None: return "Error: 'pyautogui' not installed."
    try:
        pyautogui.screenshot().save(filepath)
        return f"Screenshot saved to {filepath}."
    except Exception as e:
        return f"Failed screenshot: {e}"

def minimize_window() -> str:
    if pyautogui: pyautogui.hotkey("win", "down")
    return "Window minimized."

def maximize_window() -> str:
    if pyautogui: pyautogui.hotkey("win", "up")
    return "Window maximized."

def close_window() -> str:
    if pyautogui: pyautogui.hotkey("alt", "f4")
    return "Window closed."


# --- MAIN DISPATCHER ---

def computer_settings(*args, **kwargs) -> str:
    payload = {}
    if args and isinstance(args[0], dict):
        payload.update(args[0])
    payload.update(kwargs)

    if "parameters" in payload and isinstance(payload["parameters"], dict):
        payload.update(payload.pop("parameters"))

    cmd_parts = [str(v) for v in payload.values() if isinstance(v, str)]
    cmd_parts.extend([str(k) for k in payload.keys()])
    combined_str = " ".join(cmd_parts).lower()

    val = None
    for key in ["value", "level", "percentage", "val"]:
        if key in payload and payload[key] is not None:
            try:
                val = int(float(payload[key]))
                break
            except (ValueError, TypeError):
                pass

    if "brightness" in combined_str or "screen_brightness" in combined_str:
        if val is not None:
            return set_brightness(val)
        return get_brightness()

    elif "volume" in combined_str or "sound" in combined_str or "audio" in combined_str:
        if "unmute" in combined_str:
            return mute_volume(mute=False)
        elif "mute" in combined_str:
            return mute_volume(mute=True)
        elif val is not None:
            return set_volume(val)
        return "Volume level percentage required."

    elif "unmute" in combined_str:
        return mute_volume(mute=False)

    elif "mute" in combined_str:
        return mute_volume(mute=True)

    elif "screenshot" in combined_str:
        return take_screenshot()

    elif "minimize" in combined_str:
        return minimize_window()

    elif "maximize" in combined_str:
        return maximize_window()

    elif "close" in combined_str:
        return close_window()

    if val is not None:
        if "bright" in combined_str:
            return set_brightness(val)
        return set_volume(val)

    return f"Executed computer_settings: {payload}"