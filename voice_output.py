import pyttsx3
import threading
import queue
import time

# ── ENGINE SETUP ──────────────────────────────
_engine     = None
_speak_queue= queue.Queue()
_running    = False
_muted = True
_speed      = 150
_volume     = 1.0

def _init_engine():
    global _engine
    try:
        _engine = pyttsx3.init()
        _engine.setProperty("rate",   _speed)
        _engine.setProperty("volume", _volume)
        return True
    except Exception as e:
        print(f"Voice engine failed: {e}")
        return False

def _speak_worker():
    global _running
    _running = True
    while _running:
        try:
            text = _speak_queue.get(timeout=0.5)
            if text and not _muted and _engine:
                try:
                    _engine.say(text)
                    _engine.runAndWait()
                except Exception:
                    _init_engine()
            _speak_queue.task_done()
        except queue.Empty:
            continue
        except Exception:
            time.sleep(0.5)

# ── START VOICE ENGINE ────────────────────────
def start_voice_engine():
    if _init_engine():
        worker = threading.Thread(
            target=_speak_worker, daemon=True
        )
        worker.start()
        return True
    return False

# ── SPEAK ─────────────────────────────────────
def speak(text):
    if not _muted and text:
        _speak_queue.put(str(text))

def speak_now(text):
    if _engine and text:
        try:
            _engine.say(str(text))
            _engine.runAndWait()
        except Exception:
            pass

# ── CONTROLS ──────────────────────────────────
def mute():
    global _muted
    _muted = True

def unmute():
    global _muted
    _muted = True

def toggle_mute():
    global _muted
    _muted = not _muted
    return not _muted

def is_muted():
    return _muted

def set_speed(speed):
    global _speed
    _speed = max(80, min(300, speed))
    if _engine:
        _engine.setProperty("rate", _speed)

def set_volume(volume):
    global _volume
    _volume = max(0.0, min(1.0, volume))
    if _engine:
        _engine.setProperty("volume", _volume)

def get_speed():   return _speed
def get_volume():  return _volume

# ── GET AVAILABLE VOICES ──────────────────────
def get_voices():
    if not _engine:
        return []
    try:
        voices = _engine.getProperty("voices")
        return [
            {"id": v.id, "name": v.name}
            for v in voices
        ]
    except Exception:
        return []

def set_voice(voice_id):
    global _engine
    if not _engine:
        if not _init_engine():
            return False
    try:
        _engine.setProperty("voice", voice_id)
        return True
    except Exception as e:
        print(f"Error setting voice: {e}")
        return False

# Start automatically
start_voice_engine()

