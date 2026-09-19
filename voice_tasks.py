from voice_output import speak
import threading

# ── VOICE COMMAND ROUTER ──────────────────────
def handle_voice_command(command, callback=None):
    command_lower = command.lower().strip()
    print(f"Voice command: {command}")

    speak(f"Got it. {_get_response_preview(command_lower)}")

    def run():
        try:
            from command_centre import process_command
            process_command(
                command, callback=callback
            )
        except Exception as e:
            speak(f"Sorry Douglas. Something went wrong. {str(e)[:50]}")
            if callback:
                callback("error", str(e), "voice")

    threading.Thread(target=run, daemon=True).start()

def _get_response_preview(command):
    if any(w in command for w in ["email", "send"]):
        return "Writing your email now."
    elif any(w in command for w in ["job", "apply", "work"]):
        return "Searching for jobs."
    elif any(w in command for w in ["teach", "explain", "what is"]):
        return "Let me explain that."
    elif any(w in command for w in ["weather", "temperature"]):
        return "Checking the weather."
    elif any(w in command for w in ["alarm", "wake me", "remind"]):
        return "Setting your alarm."
    elif any(w in command for w in ["instagram", "post", "caption"]):
        return "Writing your post."
    elif any(w in command for w in ["code", "program", "script"]):
        return "Writing the code."
    elif any(w in command for w in ["briefing", "morning"]):
        return "Preparing your briefing."
    elif any(w in command for w in ["assignment", "deadline", "homework"]):
        return "Checking your assignments."
    elif any(w in command for w in ["calendar", "schedule", "event"]):
        return "Opening your calendar."
    elif any(w in command for w in ["call", "phone", "ring"]):
        return "Getting ready to call."
    else:
        return "Processing your request."

# ── VOICE SHORTCUTS ───────────────────────────
VOICE_SHORTCUTS = {
    "open email"       : "open the email sender",
    "open jobs"        : "search for jobs in Uganda",
    "open tutor"       : "open the personal tutor",
    "open briefing"    : "give me my morning briefing",
    "what time is it"  : "tell me the current time",
    "how are you"      : "how are you doing zuko",
    "good morning"     : "give me my morning briefing",
    "help"             : "what can you do zuko",
}

def resolve_shortcut(command):
    lower = command.lower().strip()
    return VOICE_SHORTCUTS.get(lower, command)

# ── VOICE CONFIRMATION ────────────────────────
def confirm_action(action_description):
    speak(
        f"I am about to {action_description}. "
        f"Say yes to confirm or no to cancel."
    )

def voice_greeting():
    from datetime import datetime
    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good morning"
    elif hour < 17:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    speak(
        f"{greeting} Douglas. "
        f"Zuko is ready. "
        f"All features connected. "
        f"What do you need today?"
    )

