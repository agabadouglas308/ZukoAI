# ============================================
# ZUKO ALARM SYSTEM
# One time and daily alarms
# Sound and voice notifications
# Default 7AM morning motivation alarm
# ============================================

import sqlite3
import schedule
import threading
import pyttsx3
import time
from datetime import datetime

# ── TEXT TO SPEECH ────────────────────────────
engine = pyttsx3.init()
engine.setProperty("rate", 150)
engine.setProperty("volume", 1.0)

def speak(text):
    try:
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"Speech failed: {e}")

# ── ALARM SOUND ───────────────────────────────
def play_alarm_sound():
    try:
        import winsound
        for _ in range(5):
            winsound.Beep(1000, 500)
            time.sleep(0.3)
    except Exception as e:
        print(f"Sound failed: {e}")

# ── DATABASE SETUP ────────────────────────────
def setup_database():
    conn   = sqlite3.connect("alarms.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alarms (
            id          INTEGER PRIMARY KEY,
            label       TEXT,
            message     TEXT,
            alarm_time  TEXT,
            alarm_type  TEXT,
            status      TEXT DEFAULT 'active',
            date_added  TEXT
        )
    """)
    conn.commit()
    conn.close()

setup_database()

# ── ADD ALARM ─────────────────────────────────
def add_alarm(
    label,
    message,
    alarm_time,
    alarm_type="one_time"
):
    conn   = sqlite3.connect("alarms.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO alarms
        (label, message, alarm_time,
         alarm_type, date_added)
        VALUES (?, ?, ?, ?, ?)
    """, (
        label, message, alarm_time,
        alarm_type,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()
    print(f"Alarm added: {label} at {alarm_time}")

# ── GET ALL ALARMS ────────────────────────────
def get_alarms():
    conn   = sqlite3.connect("alarms.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM alarms
        WHERE status = 'active'
        ORDER BY alarm_time ASC
    """)
    alarms = cursor.fetchall()
    conn.close()
    return alarms

# ── DELETE ALARM ──────────────────────────────
def delete_alarm(alarm_id):
    conn   = sqlite3.connect("alarms.db")
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE alarms
        SET status = 'deleted'
        WHERE id = ?
    """, (alarm_id,))
    conn.commit()
    conn.close()
    print(f"Alarm {alarm_id} deleted")

# ── FIRE ALARM ────────────────────────────────
def fire_alarm(
    label, message,
    alarm_id, alarm_type
):
    print(f"\n ALARM: {label}")
    print(f"Message: {message}")

    sound_thread = threading.Thread(
        target=play_alarm_sound,
        daemon=True
    )
    sound_thread.start()

    speak(f"Alarm. {label}. {message}")

    if alarm_type == "one_time":
        delete_alarm(alarm_id)
        print(f"One time alarm {label} completed.")

# ── CHECK ONE TIME ALARM ──────────────────────
fired_alarms = set()

def check_one_time_alarm(
    alarm_id,
    label,
    message,
    alarm_time,
    callback=None
):
    if alarm_id in fired_alarms:
        return schedule.CancelJob

    now = datetime.now().strftime("%H:%M")

    if now == alarm_time:
        fired_alarms.add(alarm_id)
        fire_alarm(
            label, message,
            alarm_id, "one_time"
        )
        if callback:
            callback(f"Alarm fired: {label}")
        return schedule.CancelJob

# ── SCHEDULE ALL ALARMS ───────────────────────
def schedule_alarms(callback=None):
    schedule.clear()
    alarms = get_alarms()

    for alarm in alarms:
        a_id    = alarm[0]
        label   = alarm[1]
        message = alarm[2]
        a_time  = alarm[3]
        a_type  = alarm[4]

        def make_job(
            aid=a_id,
            lbl=label,
            msg=message,
            atype=a_type
        ):
            def job():
                fire_alarm(lbl, msg, aid, atype)
                if callback:
                    callback(
                        f"Alarm fired: {lbl}"
                    )
            return job

        if a_type == "daily":
            schedule.every().day.at(
                a_time
            ).do(make_job())
            print(
                f"Daily alarm scheduled: "
                f"{label} at {a_time}"
            )
        else:
            schedule.every().minute.do(
                check_one_time_alarm,
                alarm_id=a_id,
                label=label,
                message=message,
                alarm_time=a_time,
                callback=callback
            )

# ── ADD DEFAULT 7AM ALARM ─────────────────────
def add_default_morning_alarm():
    conn   = sqlite3.connect("alarms.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id FROM alarms
        WHERE label = 'Morning Motivation'
        AND status  = 'active'
    """)
    existing = cursor.fetchone()
    conn.close()

    if not existing:
        add_alarm(
            label      = "Morning Motivation",
            message    = "God has given you another "
                        "day to retire them. "
                        "Make it count Douglas.",
            alarm_time = "07:00",
            alarm_type = "daily"
        )
        print("Default 7AM alarm added.")

add_default_morning_alarm()

# ── START ALARM SCHEDULER ─────────────────────
def start_alarm_scheduler(callback=None):
    schedule_alarms(callback)

    def run():
        print("Alarm scheduler started.")
        while True:
            schedule.run_pending()
            time.sleep(30)

    thread = threading.Thread(
        target=run, daemon=True
    )
    thread.start()
    print("Alarm system running.")

