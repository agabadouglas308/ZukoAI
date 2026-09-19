# ============================================
# ZUKO DAILY BRIEFING
# Assembles a personalised morning summary
# Runs every day at 7:00 AM automatically
# ============================================

from groq import Groq
from email_gmail import send_email
import sqlite3
import schedule
import requests
import feedparser
import threading
import time
import logging
from datetime import datetime

from config import GROQ_API_KEY, GMAIL_ADDRESS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

groq_client = Groq(api_key=GROQ_API_KEY)

MODEL = "qwen/qwen3.8-27b"


# ── REFLECTION HOOK ─────────────────────────────
def _reflection_context():
    try:
        import reflection_engine
        return reflection_engine.build_reflection_context("daily_briefing")
    except Exception:
        return ""


def _reflect(input_summary, output_summary):
    try:
        import reflection_engine
        reflection_engine.reflect_async(
            feature="daily_briefing",
            input_text=input_summary,
            output_text=output_summary,
        )
    except Exception:
        pass


# ── AI HELPER ───────────────────────────────────
def ask_ai(prompt, retries=3):
    sys = (
        "You are Zuko, the personal AI agent of Douglas, a self taught "
        "software engineering student from Tororo, Uganda. You write morning "
        "briefings that are calm, direct, motivating, and specific to his "
        "life and goals."
    )
    ctx = _reflection_context()
    if ctx:
        sys += "\n\n" + ctx

    for attempt in range(retries):
        try:
            response = groq_client.chat.completions.create(
                model=MODEL,
                max_tokens=1024,
                messages=[
                    {"role": "system", "content": sys},
                    {"role": "user", "content": prompt},
                ],
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.warning(f"Briefing AI attempt {attempt + 1} failed: {e}")
            if attempt < retries - 1:
                time.sleep(5)
            else:
                return f"AI unavailable: {e}"


# ── ASSIGNMENTS ─────────────────────────────────
def get_upcoming_assignments():
    try:
        conn = sqlite3.connect("assignments.db")
        cursor = conn.cursor()
        cursor.execute("""
            SELECT course, title, due_date, priority
            FROM assignments
            WHERE status = 'pending'
            AND due_date >= date('now')
            ORDER BY due_date ASC
            LIMIT 5
        """)
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return "No pending assignments."

        out = []
        for course, title, due, priority in rows:
            try:
                due_obj = datetime.strptime(due, "%Y-%m-%d")
                days = (due_obj - datetime.now()).days
                days_str = f"{days} day{'s' if days != 1 else ''} left"
            except Exception:
                days_str = "date unavailable"
            out.append(f"  {title} ({course}) | due {due} | {days_str} | priority {priority}")
        return "\n".join(out)
    except Exception as e:
        logger.warning(f"assignments read failed: {e}")
        return "Assignment database not available yet."


# ── JOB STATUS ──────────────────────────────────
def get_job_status():
    try:
        conn = sqlite3.connect("zuko_jobs.db")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM applications")
        total = cursor.fetchone()[0]
        conn.close()
        return f"{total} applications tracked."
    except Exception as e:
        logger.warning(f"job status read failed: {e}")
        return "No job applications tracked yet."


# ── TECH NEWS ───────────────────────────────────
def get_tech_news():
    feeds = [
        "https://techpoint.africa/feed",
        "https://feeds.feedburner.com/TechCrunch",
    ]
    news = []
    for feed_url in feeds:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:2]:
                title = getattr(entry, "title", None)
                if title:
                    news.append(f"  {title}")
            if len(news) >= 4:
                break
        except Exception as e:
            logger.warning(f"feed {feed_url} failed: {e}")
            continue
    return "\n".join(news[:4]) if news else "Tech news unavailable today."


# ── STOCKS ──────────────────────────────────────
def get_stocks():
    symbols = {
        "GOOGL": "Google",
        "MSFT": "Microsoft",
        "META": "Meta",
        "NVDA": "NVIDIA",
    }
    out = []
    headers = {"User-Agent": "Mozilla/5.0"}
    for symbol, name in symbols.items():
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
            response = requests.get(url, headers=headers, timeout=5)
            data = response.json()
            meta = data["chart"]["result"][0]["meta"]
            price = meta["regularMarketPrice"]
            prev = meta["chartPreviousClose"]
            change = price - prev
            arrow = "up" if change > 0 else "down"
            out.append(f"  {name} ({symbol}): ${price:.2f} {arrow} ${abs(change):.2f}")
        except Exception as e:
            logger.warning(f"stock {symbol} failed: {e}")
            continue
    return "\n".join(out) if out else "Stock data unavailable."


# ── PROGRESS ────────────────────────────────────
def get_zuko_progress():
    try:
        import outcome_tracker
        board = outcome_tracker.get_feature_scoreboard("7d")
        total_features = len(board)
        healthy = sum(1 for f in board if f["status"] == "healthy")
    except Exception:
        total_features = 0
        healthy = 0

    return (
        f"  Features tracked : {total_features}\n"
        f"  Healthy          : {healthy}\n"
        f"  Phase            : autonomy layer\n"
        f"  Target           : August 2026"
    )


# ── MOTIVATION ──────────────────────────────────
def get_motivation():
    return ask_ai("""
    Write one short motivational paragraph for Douglas, a self taught
    software engineering student from Tororo, Uganda, building an AI agent
    called Zuko before his first university semester.

    Context: his father is skeptical of the career path, he works on a
    borrowed laptop, and he builds with no budget.

    Under 60 words. Plain text. No quotes.
    """)


# ── FOCUS PLAN ──────────────────────────────────
def get_focus_plan(assignments, job_status):
    return ask_ai(f"""
    Create a focused daily plan for Douglas.

    Pending assignments:
    {assignments}

    Job status:
    {job_status}

    He is building Zuko and preparing for university in August 2026.

    Give exactly 3 specific focus items for today, numbered 1 through 3.
    Keep it under 80 words. Be concrete, not generic.
    """)


# ── ASSEMBLE ────────────────────────────────────
def assemble_briefing():
    now = datetime.now()
    date = now.strftime("%A %d %B %Y")
    time_str = now.strftime("%I:%M %p")

    logger.info("Collecting briefing data...")

    assignments = get_upcoming_assignments()
    job_status = get_job_status()
    news = get_tech_news()
    stocks = get_stocks()
    progress = get_zuko_progress()
    motivation = get_motivation()
    focus = get_focus_plan(assignments, job_status)

    line = "-" * 46

    briefing = f"""ZUKO DAILY BRIEFING
{line}

Good morning Douglas.
{date} at {time_str}
Tororo, Uganda

{line}
ASSIGNMENTS DUE SOON
{line}
{assignments}

{line}
JOB APPLICATIONS
{line}
{job_status}

{line}
TECH NEWS TODAY
{line}
{news}

{line}
STOCK EXCHANGE
{line}
{stocks}

{line}
ZUKO PROGRESS
{line}
{progress}

{line}
YOUR FOCUS FOR TODAY
{line}
{focus}

{line}
MOTIVATION
{line}
{motivation}

{line}
Have a productive day.
Built by you. Running for you.
Zuko 1.0
{line}
"""
    _reflect(
        input_summary=f"briefing assembled on {date}",
        output_summary=briefing[:1500],
    )
    return briefing


# ── SEND ────────────────────────────────────────
def send_briefing(callback=None):
    def update(msg):
        logger.info(msg)
        if callback:
            callback(msg)

    update("Assembling morning briefing...")
    briefing = assemble_briefing()

    update("Sending briefing email...")
    try:
        send_email(
            GMAIL_ADDRESS,
            f"Zuko Morning Briefing - {datetime.now().strftime('%A %d %B')}",
            briefing,
        )
        update("Briefing email sent.")
    except Exception as e:
        update(f"Email failed: {e}")

    return briefing


# ── SCHEDULER ───────────────────────────────────
def start_scheduler(callback=None):
    schedule.every().day.at("07:00").do(send_briefing, callback=callback)

    def run():
        logger.info("Daily briefing scheduler started. Runs at 07:00 daily.")
        while True:
            schedule.run_pending()
            time.sleep(60)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()


# ── TEST ────────────────────────────────────────
if __name__ == "__main__":
    print("Sending test briefing now...")
    briefing = send_briefing()
    print("\nBriefing content:")
    print(briefing)
