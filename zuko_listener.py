import threading
import time
import sys
import os
from datetime import datetime
from voice_input  import listen_once
from voice_output import speak, start_voice_engine
from voice_tasks  import handle_voice_command, resolve_shortcut, voice_greeting
from wake_word    import create_detector

# ── STATE ─────────────────────────────────────
_running        = False
_listening      = False
_detector       = None
_callback       = None
_mcac_open_fn   = None

# ── LOG ───────────────────────────────────────
def _log(msg):
    t = datetime.now().strftime("%H:%M:%S")
    print(f"[{t}] LISTENER: {msg}")
    if _callback:
        _callback("log", msg)

# ── AFTER WAKE WORD ───────────────────────────
def _on_wake_word(detected_text):
    global _listening

    if _listening:
        return

    _listening = True
    _log("Wake word detected — activating...")

    if _callback:
        _callback("wake", "Hey Zuko detected!")

    speak("Yes Douglas?")
    time.sleep(0.5)

    _log("Listening for command...")
    if _callback:
        _callback("status", "Listening for command...")

    success, command = listen_once(
        timeout=6, phrase_limit=20
    )

    if success and command:
        _log(f"Command received: {command}")
        if _callback:
            _callback("command", command)

        command = resolve_shortcut(command)

        def route():
            handle_voice_command(
                command,
                callback=_callback
            )
            global _listening
            _listening = False
            if _callback:
                _callback("status", "Listening for Hey Zuko...")

        threading.Thread(
            target=route, daemon=True
        ).start()

    else:
        speak("I did not catch that Douglas. Try again.")
        _listening = False
        if _callback:
            _callback("status", "Listening for Hey Zuko...")

    _log("Ready for next wake word.")

# ── START LISTENER ────────────────────────────
def start_listener(callback=None):
    global _running, _detector, _callback

    _callback = callback
    _running  = True

    _log("Starting Zuko background listener...")

    if _callback:
        _callback("status", "Starting listener...")

    _detector = create_detector(_on_wake_word)

    _log("Background listener active.")
    _log("Waiting for wake word: Hey Zuko")

    if _callback:
        _callback("status", "Listening for Hey Zuko...")
        _callback("ready", "Background listener active")

    speak(
        "Background listener started. "
        "Say Hey Zuko whenever you need me."
    )

# ── STOP LISTENER ─────────────────────────────
def stop_listener():
    global _running, _detector
    _running = False
    if _detector:
        try:
            _detector.stop()
        except Exception:
            pass
    _log("Listener stopped.")

# ── STATUS ────────────────────────────────────
def is_running():  return _running
def is_listening(): return _listening

# ── RUN STANDALONE ────────────────────────────
if __name__ == "__main__":
    print("Starting Zuko Always-On Listener...")
    start_listener()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_listener()
        print("Listener stopped.")

