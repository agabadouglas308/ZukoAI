import threading
import time
import speech_recognition as sr

# ── WAKE WORD CONFIG ──────────────────────────
WAKE_WORDS = [
    "hey zuko",
    "zuko",
    "hey zuko wake up",
    "zuko wake up",
    "ok zuko",
]

PICOVOICE_KEY = ""  # Set your Picovoice access key here for Porcupine

# ── SIMPLE KEYWORD DETECTOR ───────────────────
# Works without Picovoice API key
class SimpleWakeWordDetector:
    def __init__(self, on_wake_word):
        self.on_wake_word = on_wake_word
        self.running      = False
        self.recognizer   = sr.Recognizer()
        self.recognizer.energy_threshold    = 300
        self.recognizer.pause_threshold     = 0.5

    def start(self):
        self.running = True
        thread = threading.Thread(
            target=self._listen_loop,
            daemon=True
        )
        thread.start()
        print("Wake word detector started.")
        print(f"Say: {WAKE_WORDS[0]}")

    def stop(self):
        self.running = False

    def _listen_loop(self):
        while self.running:
            try:
                with sr.Microphone() as source:
                    self.recognizer.adjust_for_ambient_noise(
                        source, duration=0.3
                    )
                    audio = self.recognizer.listen(
                        source,
                        timeout=2,
                        phrase_time_limit=4
                    )

                text = self.recognizer.recognize_google(
                    audio
                ).lower().strip()

                print(f"Heard: {text}")

                for wake_word in WAKE_WORDS:
                    if wake_word in text:
                        print(f"Wake word detected: {text}")
                        self.on_wake_word(text)
                        time.sleep(2)
                        break

            except sr.WaitTimeoutError:
                continue
            except sr.UnknownValueError:
                continue
            except Exception as e:
                print(f"Wake word error: {e}")
                time.sleep(1)

# ── PORCUPINE DETECTOR ────────────────────────
# Requires Picovoice API key — more accurate
class PorcupineWakeWordDetector:
    def __init__(self, on_wake_word):
        self.on_wake_word = on_wake_word
        self.running      = False
        self.porcupine    = None

    def start(self):
        try:
            import pvporcupine
            import pyaudio
            import struct

            self.porcupine = pvporcupine.create(
                access_key=PICOVOICE_KEY,
                keywords=["zuko"]
            )

            self.running = True
            thread = threading.Thread(
                target=self._listen_loop,
                daemon=True
            )
            thread.start()
            print("Porcupine wake word detector started.")
            return True

        except Exception as e:
            print(f"Porcupine failed: {e}")
            print("Falling back to simple detector.")
            return False

    def stop(self):
        self.running = False
        if self.porcupine:
            self.porcupine.delete()

    def _listen_loop(self):
        pa     = pyaudio.PyAudio()
        stream = pa.open(
            rate=self.porcupine.sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=self.porcupine.frame_length
        )

        try:
            while self.running:
                pcm = stream.read(
                    self.porcupine.frame_length,
                    exception_on_overflow=False
                )
                pcm = struct.unpack_from(
                    "h" * self.porcupine.frame_length, pcm
                )
                result = self.porcupine.process(pcm)
                if result >= 0:
                    print("Hey Zuko detected!")
                    self.on_wake_word("hey zuko")
                    time.sleep(2)
        finally:
            stream.close()
            pa.terminate()

# ── FACTORY ───────────────────────────────────
def create_detector(on_wake_word):
    detector = None
    if PICOVOICE_KEY:
        detector = PorcupineWakeWordDetector(on_wake_word)
        if detector.start():
            return detector
    detector = SimpleWakeWordDetector(on_wake_word)
    detector.start()
    return detector

