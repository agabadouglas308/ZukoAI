import tkinter as tk
from tkinter import ttk
from typing import Optional

# ── ALL TAB IMPORTS ───────────────────────────
from tabs.email_tab          import setup_email_tab
from tabs.email_reader_tab   import setup_email_reader_tab
from tabs.jobs_tab           import setup_jobs_tab
from tabs.auto_tab           import setup_auto_tab
from tabs.linkedin_tab       import setup_linkedin_tab
from tabs.freelance_tab      import setup_freelance_tab
from tabs.tutor_tab          import setup_tutor_tab
from tabs.code_reviewer_tab  import setup_code_reviewer_tab
from tabs.adaptive_tab       import setup_adaptive_tab
from tabs.tracker_tab        import setup_tracker_tab
from tabs.progress_tab       import setup_progress_tab
from tabs.instagram_tab      import setup_instagram_tab
from tabs.telegram_tab       import setup_telegram_tab
from tabs.threads_tab        import setup_threads_tab
from tabs.whatsapp_tab       import setup_whatsapp_tab
from tabs.scheduler_tab      import setup_scheduler_tab
from tabs.analytics_tab      import setup_analytics_tab
from tabs.image_gen_tab      import setup_image_gen_tab
from tabs.briefing_tab       import setup_briefing_tab
from tabs.calendar_tab       import setup_calendar_tab
from tabs.weather_tab        import setup_weather_tab
from tabs.local_writer_tab   import setup_local_writer_tab
from tabs.caller_tab         import setup_caller_tab
from tabs.memory_tab         import setup_memory_tab
from tabs.command_tab       import setup_command_tab
from tabs.code_gen_tab       import setup_code_gen_tab
from tabs.alarm_tab       import setup_alarm_tab
from tabs.money_tab       import setup_money_tab
from tabs.voice_tab       import setup_voice_tab

# ── COLORS ────────────────────────────────────
BG          = "#1e1e2e"
SIDEBAR     = "#181825"
CARD        = "#2a2a3e"
ACCENT      = "#7c83fd"
ACCENT_DARK = "#5c63dd"
WHITE       = "#ffffff"
GRAY        = "#aaaaaa" 
DARK        = "#13131f"
GREEN       = "#4CAF50"

# ── MAIN WINDOW ───────────────────────────────
window = tk.Tk()
window.title("Zuko 1.0 — Your autonomous AI Agent")
window.geometry("1100x750")
window.configure(bg=BG)
window.resizable(True, True)

# ── MAIN LAYOUT ───────────────────────────────
main_frame = tk.Frame(window, bg=BG)
main_frame.pack(fill="both", expand=True)

# ── SIDEBAR ───────────────────────────────────
sidebar = tk.Frame(main_frame, bg=SIDEBAR, width=200)
sidebar.pack(side="left", fill="y")
sidebar.pack_propagate(False)

# Sidebar title
tk.Label(
    sidebar,
    text="Zuko 1.0",
    font=("Arial", 14, "bold"),
    bg=SIDEBAR, fg=WHITE
).pack(pady=15, padx=10)

tk.Label(
    sidebar,
    text="Built by Douglas 🇺🇬",
    font=("Arial", 8),
    bg=SIDEBAR, fg=GRAY
).pack(pady=0, padx=10)

ttk.Separator(sidebar, orient="horizontal").pack(
    fill="x", padx=10, pady=10
)

# ── CONTENT AREA ──────────────────────────────
content_area = tk.Frame(main_frame, bg=BG)
content_area.pack(side="left", fill="both", expand=True)

# ── CURRENT CONTENT FRAME ─────────────────────
current_frame: list[Optional[tk.Frame]] = [None]  # Allow None or Frame objects

def show_frame(setup_func):
    if current_frame[0]:
        current_frame[0].destroy()

    frame = tk.Frame(content_area, bg=BG)
    frame.pack(fill="both", expand=True)
    current_frame[0] = frame  # Assign the new frame to the list
    setup_func(frame, window)

# ── GROUP DEFINITIONS ───────────────────────── 
groups = [
    {
        "name" : "📧 Communication",
        "color": "#2196F3",
        "items": [
            ("Email Sender",  lambda: show_frame(setup_email_tab)),
            ("Email Reader",  lambda: show_frame(setup_email_reader_tab)),
        ]
    },
    {
        "name" : "💼 Career",
        "color": "#4CAF50",
        "items": [
            ("Job Writer",    lambda: show_frame(setup_jobs_tab)),
            ("Auto Apply",    lambda: show_frame(setup_auto_tab)),
            ("LinkedIn",      lambda: show_frame(setup_linkedin_tab)),
            ("Freelance",     lambda: show_frame(setup_freelance_tab)),
        ]
    },
    {
        "name" : "🎓 Learning",
        "color": "#9C27B0",
        "items": [
            ("Tutor",         lambda: show_frame(setup_tutor_tab)),
            ("Code Review",   lambda: show_frame(setup_code_reviewer_tab)),
            ("Adaptive",      lambda: show_frame(setup_adaptive_tab)),
            ("Assignments",   lambda: show_frame(setup_tracker_tab)),
            ("Progress",      lambda: show_frame(setup_progress_tab)),
        ]
    },
    {
        "name" : "📱 Social Media",
        "color": "#E91E63",
        "items": [
            ("Instagram",     lambda: show_frame(setup_instagram_tab)),
            ("Telegram",      lambda: show_frame(setup_telegram_tab)),
            ("Threads",       lambda: show_frame(setup_threads_tab)),
            ("WhatsApp",      lambda: show_frame(setup_whatsapp_tab)),
            ("Scheduler",     lambda: show_frame(setup_scheduler_tab)),
            ("Analytics",     lambda: show_frame(setup_analytics_tab)),
        ]
    },
    {
        "name" : "🛠️ Developer",
        "color": "#FF9800",
        "items": [
            ("Image Gen",     lambda: show_frame(setup_image_gen_tab)),
            ("Code Generator",       lambda: show_frame(setup_code_gen_tab)),
        ]
    },
    {
        "name" : "📅 Productivity",
        "color": "#00BCD4",
        "items": [
            ("Daily Briefing",lambda: show_frame(setup_briefing_tab)),
             ("Alarms",lambda: show_frame(setup_alarm_tab)),
            ("Calendar",      lambda: show_frame(setup_calendar_tab)),
            ("Weather",       lambda: show_frame(setup_weather_tab)),
            ("Money",       lambda: show_frame(setup_money_tab)),
        ]
    },
    {
        "name" : "🌍 Local Tools",
        "color": "#8BC34A",
        "items": [
            ("Local Writer",  lambda: show_frame(setup_local_writer_tab)),
            ("Phone Caller",  lambda: show_frame(setup_caller_tab)),
        ]
    },
    {
        "name" : "🤖 Intelligence",
        "color": "#7c83fd",
        "items": [
            ("Memory",        lambda: show_frame(setup_memory_tab)),
            ("Command Centre",       lambda: show_frame(setup_command_tab)),
            ("Voice Centre",       lambda: show_frame(setup_voice_tab)),
        ]
    },
    
]

# ── BUILD SIDEBAR ─────────────────────────────
expanded_groups = {}

def build_sidebar():
    item_buttons = []  # Define item_buttons as a list to store button references

    for group in groups:
        group_name  = group["name"]
        group_color = group["color"]
        items       = group["items"]

        # Group header button
        group_frame = tk.Frame(sidebar, bg=SIDEBAR)
        group_frame.pack(fill="x", padx=5, pady=1)

        is_expanded = tk.BooleanVar(value=False)
        expanded_groups[group_name] = is_expanded

        items_frame = tk.Frame(sidebar, bg=SIDEBAR)

        def make_toggle(gframe, iframe, expanded, gcolor):
            def toggle():
                if expanded.get():
                    iframe.pack_forget()
                    expanded.set(False)
                    gframe.configure(bg=SIDEBAR)
                else:
                    iframe.pack(fill="x", padx=5)
                    expanded.set(True)
                    # Ensure valid color names by removing invalid suffixes
                    valid_color = gcolor if len(gcolor) == 7 else gcolor[:7]
                    gframe.configure(bg=valid_color)
            return toggle

        toggle_fn = make_toggle(
            group_frame, items_frame, is_expanded, group_color
        )

        tk.Button(
            group_frame,
            text=group_name,
            command=toggle_fn,
            bg=SIDEBAR,
            fg=WHITE,
            font=("Arial", 10, "bold"),
            relief="flat",
            cursor="hand2",
            anchor="w",
            padx=10,
            pady=6,
            width=22
        ).pack(fill="x")

        # Group items
        for item_name, item_func in items:
            def make_item(func, color, btn):
                def handler():
                    func()
                    # Update active state
                    for b in item_buttons:
                        b.configure(bg=SIDEBAR)
                    btn.configure(bg=color + "44")
                return handler

            item_btn = tk.Button(
                items_frame,
                text=f"  → {item_name}",
                command=lambda: None,  # Placeholder for valid callable
                bg=SIDEBAR,
                fg=GRAY,
                font=("Arial", 9),
                relief="flat",
                cursor="hand2",
                anchor="w",
                padx=15,
                pady=4,
                width=22
            )
            item_btn.pack(fill="x")

            # Store reference for active state
            item_buttons.append(item_btn)

            item_btn.configure(
                command=make_item(
                    item_func, group_color, item_btn
                )
            )

            item_btn.bind(
                "<Enter>",
                lambda e, b=item_btn, c=group_color:
                b.configure(bg=c + "33", fg=WHITE)
            )
            item_btn.bind(
                "<Leave>",
                lambda e, b=item_btn:
                b.configure(bg=SIDEBAR, fg=GRAY)
            )

build_sidebar()

# ── WELCOME SCREEN ────────────────────────────
def show_welcome():
    if current_frame[0]:
        current_frame[0].destroy()

    frame = tk.Frame(content_area, bg=BG)
    frame.pack(fill="both", expand=True)
    current_frame[0] = frame

    tk.Label(
        frame,
        text="🤖",
        font=("Arial", 60),
        bg=BG
    ).pack(pady=40)

    tk.Label(
        frame,
        text="Welcome to Zuko 1.0",
        font=("Arial", 24, "bold"),
        bg=BG, fg=WHITE
    ).pack()

    tk.Label(
        frame,
        text="Your Personal AI Agent — Built by Douglas",
        font=("Arial", 12),
        bg=BG, fg=GRAY
    ).pack(pady=5)

    tk.Label(
        frame,
        text="Select a feature from the sidebar to get started",
        font=("Arial", 11),
        bg=BG, fg=GRAY
    ).pack(pady=20)

    # Stats
    stats_frame = tk.Frame(frame, bg=CARD)
    stats_frame.pack(pady=20, padx=40)

    stats = [
        ("37", "Features Built", GREEN),
        ("1",  "Remaining",      "#FF9800"),
        ("97%","Phase 1 Done",   ACCENT),
        ("0",  "Cost (UGX)",     "#4CAF50"),
    ]

    for value, label, color in stats:
        stat_box = tk.Frame(stats_frame, bg=DARK)
        stat_box.pack(side="left", padx=15, pady=15)

        tk.Label(
            stat_box,
            text=value,
            font=("Arial", 28, "bold"),
            bg=DARK, fg=color
        ).pack(padx=20, pady=10)

        tk.Label(
            stat_box,
            text=label,
            font=("Arial", 9),
            bg=DARK, fg=GRAY
        ).pack(padx=20, pady=5)

show_welcome()

# ── START ─────────────────────────────────────
window.mainloop()

