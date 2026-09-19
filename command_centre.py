from groq import Groq
import threading
import pyttsx3
import logging
from memory import save_message as save_message_db, ask_ai_with_memory, start_auto_promote
import tool_discovery
import outcome_tracker
import prompt_lab
import time as _time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

groq_client = Groq(api_key=GROQ_API_KEY) if (GROQ_API_KEY := __import__("config").GROQ_API_KEY) else None

# ── TEXT TO SPEECH (disabled by default) ───────
try:
    engine = pyttsx3.init()
    engine.setProperty("rate", 150)
    engine.setProperty("volume", 1.0)
    voice_enabled = [False]
except Exception as e:
    logger.warning(f"TTS unavailable: {e}")
    engine = None
    voice_enabled = [False]


def speak(text):
    if not voice_enabled[0] or engine is None:
        return
    try:
        engine.say(text)
        engine.runAndWait()
    except Exception:
        pass


def toggle_voice():
    voice_enabled[0] = not voice_enabled[0]
    return voice_enabled[0]


# ── ROUTE COMMAND ───────────────────────────────
def route_command(command):
    c = command.lower()

    if any(w in c for w in ["send email", "write email", "email to", "compose email", "send a mail"]):
        return "email"
    if any(w in c for w in ["read email", "check email", "inbox", "unread", "read my mail"]):
        return "email_reader"
    if any(w in c for w in ["instagram", "insta post"]):
        return "instagram"
    if any(w in c for w in ["telegram"]):
        return "telegram"
    if any(w in c for w in ["threads"]):
        return "threads"
    if any(w in c for w in ["whatsapp", "wp status"]):
        return "whatsapp"
    if any(w in c for w in ["linkedin"]):
        return "linkedin"
    if any(w in c for w in ["youtube", "shorts script"]):
        return "youtube"
    if any(w in c for w in ["apply for job", "cover letter", "job application"]):
        return "jobs"
    if any(w in c for w in ["search jobs", "find jobs", "auto apply", "look for jobs"]):
        return "auto_apply"
    if any(w in c for w in ["generate cv", "write cv", "make resume"]):
        return "cv"
    if any(w in c for w in ["teach me", "explain", "tutor"]):
        return "tutor"
    if any(w in c for w in ["review code", "check my code", "debug"]):
        return "code_reviewer"
    if any(w in c for w in ["assignment", "homework", "deadline"]):
        return "assignments"
    if any(w in c for w in ["briefing", "morning summary", "daily update"]):
        return "briefing"
    if any(w in c for w in ["calendar", "schedule event", "book time"]):
        return "calendar"
    if any(w in c for w in ["weather", "temperature", "forecast"]):
        return "weather"
    if any(w in c for w in ["mobile money", "transaction"]):
        return "mobile_money"
    if any(w in c for w in ["analytics", "followers", "unfollower"]):
        return "analytics"
    if any(w in c for w in ["schedule post", "post later"]):
        return "scheduler"
    if any(w in c for w in ["generate image", "create image", "draw me"]):
        return "image_gen"
    if any(w in c for w in ["swahili", "luganda", "translate to"]):
        return "local_writer"
    if any(w in c for w in ["call ", "phone ", "dial "]):
        return "phone"
    if any(w in c for w in ["remember", "what do you know", "my memory"]):
        return "memory"

    return "general"


# ── EXECUTE FEATURE ─────────────────────────────
def execute_feature(feature, command, role="member"):
    logger.info(f"Executing feature: {feature}")
    try:
        if feature == "general":
            reply, _context = ask_ai_with_memory(command, role)
            return reply

        # Feature-specific routing falls back to general AI with context
        context = f"User asked: {command}\nFeature requested: {feature}"
        reply, _context = ask_ai_with_memory(context, role)
        return reply

    except Exception as e:
        logger.error(f"Feature {feature} failed: {e}")
        return f"Error processing {feature}: {e}"


# ── PROCESS COMMAND ─────────────────────────────
def process_command(command, callback=None, role="member", feature=None, prompt=None):
    if not command.strip():
        return "Please provide a command."

    if feature is None:
        feature = route_command(command)
    if prompt is None:
        prompt = command

    save_message_db(role, "user", command, feature)

    thinking = {
        "email": "Writing your email",
        "instagram": "Writing Instagram caption",
        "telegram": "Writing Telegram post",
        "weather": "Checking weather",
        "analytics": "Loading analytics",
        "mobile_money": "Checking transactions",
        "briefing": "Assembling briefing",
        "jobs": "Searching jobs",
        "auto_apply": "Searching jobs",
        "tutor": "Preparing explanation",
        "code_reviewer": "Reviewing code",
        "assignments": "Checking assignments",
        "calendar": "Opening calendar",
        "memory": "Reading memory",
        "image_gen": "Preparing image",
    }.get(feature, "Processing your command")

    if callback:
        callback("thinking", thinking, feature)

    _t0 = _time.time()
    result = execute_feature(feature, prompt, role)
    _duration_ms = (_time.time() - _t0) * 1000

    try:
        outcome_tracker.record_from_result(
            feature=f"command/{feature}",
            result=result,
            duration_ms=_duration_ms,
            role=role,
            input_summary=command,
        )
    except Exception as _e:
        logger.warning(f"outcome tracking failed: {_e}")


    if not result or not str(result).strip():
        result = "Zuko could not generate a response. Please try again."

    # Detect failure and propose a tool
    if _is_failure(result):
        try:
            proposal = tool_discovery.propose_tool(command, role)
            result += (
                f"\n\nTool Proposal:\n"
                f"Name: {proposal['name']}\n"
                f"Type: {proposal['tool_type']}\n"
                f"Source: {proposal['source_url']}\n"
                f"Description: {proposal['description']}\n"
                f"Risk: {proposal['risk_level']}\n"
                f"Install: {proposal['install_guide']}\n\n"
                f"Approve or test in the Tools page."
            )
        except Exception as e:
            logger.error(f"Tool proposal failed: {e}")

    save_message_db(role, "assistant", result, feature)

    if callback:
        callback("result", result, feature)

    # Kick the auto promote thread if not running
    try:
        start_auto_promote()
    except Exception:
        pass

    return result


def _is_failure(result: str) -> bool:
    if not result or not str(result).strip():
        return True
    lower = str(result).lower()
    markers = ["modulenotfound", "module not found", "traceback", "connection refused", "error processing"]
    return any(m in lower for m in markers)
