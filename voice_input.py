import speech_recognition as sr
import sounddevice as sd
import numpy as np
import threading
import time
import wave
import io

recognizer = sr.Recognizer()
recognizer.energy_threshold = 300
recognizer.dynamic_energy_threshold = True
recognizer.pause_threshold = 0.8

SAMPLE_RATE = 16000


def _record_audio(duration=5, silence_timeout=2):
    """Record audio from microphone using sounddevice.
    Stops early if silence is detected after speech begins.
    Returns a speech_recognition AudioData object."""
    print(f"Recording for up to {duration}s...")

    audio_chunks = []
    silence_start = None
    speech_started = False
    chunk_duration = 0.1  # 100ms chunks
    samples_per_chunk = int(SAMPLE_RATE * chunk_duration)
    start_time = time.time()

    def callback(indata, frames, time_info, status):
        nonlocal silence_start, speech_started
        if status:
            print(f"Audio status: {status}")
        audio_chunks.append(indata.copy())

        # Simple energy-based speech detection
        energy = np.abs(indata).mean()
        if energy > 0.01:
            speech_started = True
            silence_start = None
        elif speech_started:
            if silence_start is None:
                silence_start = time.time()
            elif time.time() - silence_start > silence_timeout:
                raise sd.CallbackStop()

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype='int16',
                        blocksize=samples_per_chunk, callback=callback):
        while time.time() - start_time < duration:
            sd.sleep(100)
            if speech_started and silence_start and time.time() - silence_start > silence_timeout:
                break

    if not audio_chunks:
        return None

    audio_data = np.concatenate(audio_chunks, axis=0).flatten()

    # Convert to WAV bytes for speech_recognition
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(audio_data.tobytes())
    buf.seek(0)

    return sr.AudioData(buf.read(), SAMPLE_RATE, 2)


def listen_once(timeout=5, phrase_limit=15, callback=None):
    try:
        if callback:
            callback("status", "Listening...")

        audio = _record_audio(duration=phrase_limit, silence_timeout=2)
        if audio is None:
            msg = "No speech detected. Try again."
            if callback:
                callback("error", msg)
            return False, msg

        if callback:
            callback("status", "Processing...")

        text = recognizer.recognize_google(audio)

        if callback:
            callback("result", text)
        return True, text

    except sr.UnknownValueError:
        msg = "Could not understand. Speak clearly."
        if callback:
            callback("error", msg)
        return False, msg
    except sr.RequestError as e:
        msg = f"Speech service error: {e}"
        if callback:
            callback("error", msg)
        return False, msg
    except Exception as e:
        msg = f"Microphone error: {e}"
        if callback:
            callback("error", msg)
        return False, msg


class ContinuousListener:
    def __init__(self, callback):
        self.callback = callback
        self.running = False
        self._thread = None

    def start(self):
        self.running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False

    def _run(self):
        while self.running:
            try:
                success, text = listen_once(timeout=3, phrase_limit=15)
                if success and text:
                    self.callback("voice_command", text)
            except Exception:
                time.sleep(1)


def test_microphone():
    try:
        # Quick 1-second recording test
        audio = _record_audio(duration=1, silence_timeout=1)
        if audio:
            return True, "Microphone working correctly."
        return False, "No audio captured."
    except Exception as e:
        return False, f"Microphone error: {e}"


def list_microphones():
    try:
        devices = sd.query_devices()
        return [d['name'] for d in devices if d['max_input_channels'] > 0]
    except Exception as e:
        return [f"Error: {e}"]
