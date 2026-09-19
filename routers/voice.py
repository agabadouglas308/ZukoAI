from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import threading
import logging

import voice_recognition

router = APIRouter()

_event_log: List[Dict[str, str]] = []
_MAX_LOG_ENTRIES = 50
_log_lock = threading.Lock()


def _voice_event_callback(event: str, data: str):
    with _log_lock:
        _event_log.append({"event": event, "data": data})
        if len(_event_log) > _MAX_LOG_ENTRIES:
            _event_log.pop(0)


class TestTextRequest(BaseModel):
    text: str = Field(default="Testing voice output from Zuko API.", max_length=500)


class CommandRequest(BaseModel):
    command: str = Field(..., min_length=1, max_length=1000)
    speak_response: bool = Field(default=True)


class VoiceSettings(BaseModel):
    speed: Optional[int] = Field(default=None, ge=80, le=300)
    volume: Optional[int] = Field(default=None, ge=0, le=100)
    mute: Optional[bool] = Field(default=None)


def _log_event(event: str, data: str):
    with _log_lock:
        _event_log.append({"event": event, "data": data})
        if len(_event_log) > _MAX_LOG_ENTRIES:
            _event_log.pop(0)


def _get_voice_recognition():
    return voice_recognition._voice_recognition


@router.post("/start", status_code=status.HTTP_200_OK)
def start_voice():
    try:
        if not voice_recognition._voice_recognition:
            voice_recognition.start_voice_recognition(callback=_voice_event_callback)
        else:
            if not voice_recognition._voice_recognition.running:
                voice_recognition._voice_recognition.callback = _voice_event_callback
                voice_recognition._voice_recognition.start()
        return {"status": "success", "message": "Voice recognition started."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start voice recognition: {str(e)}")


@router.post("/stop", status_code=status.HTTP_200_OK)
def stop_voice():
    try:
        voice_recognition.stop_voice_recognition()
        return {"status": "success", "message": "Voice recognition stopped."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stop voice recognition: {str(e)}")


@router.get("/status", response_model=Dict[str, Any])
def get_voice_status():
    vr = _get_voice_recognition()
    running = vr.running if vr else False
    return {
        "running": running,
        "wake_word_active": running,
        "listener_state": "active" if running else "inactive",
        "microphone": "available" if running else "unknown"
    }


@router.get("/log", response_model=List[Dict[str, str]])
def get_voice_log(limit: int = 20):
    with _log_lock:
        return _event_log[-limit:]


@router.get("/recent_commands", response_model=List[str])
def get_recent_commands():
    with _log_lock:
        commands = [entry["data"] for entry in _event_log if entry["event"] == "command"]
    return commands[-10:]


@router.post("/test_mic", status_code=status.HTTP_200_OK)
def test_microphone():
    try:
        from voice_input import test_microphone as tm
        ok, msg = tm()
        if not ok:
            raise HTTPException(status_code=500, detail=f"Microphone test failed: {msg}")
        _log_event("status", "Microphone test successful")
        return {"status": "success", "message": msg}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Microphone test error: {str(e)}")


@router.post("/test_voice", status_code=status.HTTP_200_OK)
def test_voice_output(request: TestTextRequest):
    try:
        from voice_output import speak_now
        speak_now(request.text)
        _log_event("status", f"Spoke: {request.text}")
        return {"status": "success", "message": f"Spoke: {request.text}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Voice test error: {str(e)}")


@router.post("/command", status_code=status.HTTP_200_OK)
def process_command_voice(request: CommandRequest):
    try:
        from command_centre import process_command
        result = process_command(request.command, callback=None)
        _log_event("command", request.command)
        _log_event("result", result[:100] if result else "No result")
        return {"status": "success", "command": request.command, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Command processing failed: {str(e)}")


@router.get("/microphones", response_model=List[str])
def list_microphones():
    try:
        from voice_input import list_microphones as lm
        return lm()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list microphones: {str(e)}")


@router.get("/voices", response_model=List[Dict[str, str]])
def list_voices():
    try:
        from voice_output import get_voices
        return get_voices()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list voices: {str(e)}")


@router.post("/settings", status_code=status.HTTP_200_OK)
def update_voice_settings(settings: VoiceSettings):
    try:
        from voice_output import set_speed, set_volume, toggle_mute, is_muted
        if settings.speed is not None:
            set_speed(settings.speed)
        if settings.volume is not None:
            set_volume(settings.volume / 100.0)
        if settings.mute is not None:
            if settings.mute and not is_muted():
                toggle_mute()
            elif not settings.mute and is_muted():
                toggle_mute()
        _log_event("status", "Voice settings updated")
        return {"status": "success", "message": "Voice settings updated."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update settings: {str(e)}")


@router.post("/wakeword/test", status_code=status.HTTP_200_OK)
def simulate_wake_word():
    try:
        vr = _get_voice_recognition()
        if not vr:
            raise HTTPException(status_code=400, detail="Voice recognition is not started.")
        vr._listen_for_command()
        return {"status": "success", "message": "Wake word simulated. Listening for command..."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to simulate wake word: {str(e)}")