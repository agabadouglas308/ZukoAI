import threading
import logging
from typing import Callable, Optional

from wake_word import create_detector
from voice_input import listen_once
from voice_output import speak
from command_centre import process_command

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class VoiceRecognition:
    def __init__(self, callback: Optional[Callable] = None):
        self.callback = callback
        self.running = False
        self.detector = None
        self.command_thread = None

    def _notify(self, event: str, data: str):
        if self.callback:
            try:
                self.callback(event, data)
            except Exception as e:
                logger.error(f"Callback error: {e}")

    def start(self):
        if self.running:
            return
        self.running = True

        def on_wake_word(text: str):
            self._notify("wake", text)
            self._listen_for_command()

        try:
            self.detector = create_detector(on_wake_word)
        except Exception as e:
            logger.error(f"Failed to create wake word detector: {e}")
            self.running = False
            return

        if not self.detector:
            logger.error("Failed to create wake word detector.")
            self.running = False
            return

        self.detector.start()
        self._notify("status", "Wake word detector started.")
        logger.info("Voice recognition started.")

    def stop(self):
        self.running = False
        if self.detector:
            try:
                self.detector.stop()
            except Exception:
                pass
            self.detector = None
        self._notify("status", "Voice recognition stopped.")

    def _listen_for_command(self):
        def run():
            try:
                self._notify("status", "Listening for command...")
                success, command = listen_once(timeout=5, phrase_limit=15)
                if success:
                    self._notify("command", command)
                    self._process_command(command)
                else:
                    self._notify("status", command)
            except Exception as e:
                logger.exception("Command listening error")
                self._notify("error", str(e))

        self.command_thread = threading.Thread(target=run, daemon=True)
        self.command_thread.start()

    def _process_command(self, command: str):
        def process_callback(event, data, feature=None):
            if event == "thinking":
                self._notify("thinking", data)
            elif event == "result":
                self._notify("result", data)
            else:
                self._notify("status", data)

        try:
            speak(f"Processing your command: {command}")
            result = process_command(command, callback=process_callback)
            if not self.callback:
                self._notify("result", result)
        except Exception as e:
            logger.exception("Command processing error")
            self._notify("error", str(e))


_voice_recognition = None


def start_voice_recognition(callback: Optional[Callable] = None):
    global _voice_recognition
    if _voice_recognition is None:
        _voice_recognition = VoiceRecognition(callback)
    if not _voice_recognition.running:
        _voice_recognition.start()
    return _voice_recognition


def stop_voice_recognition():
    global _voice_recognition
    if _voice_recognition:
        _voice_recognition.stop()
        _voice_recognition = None
