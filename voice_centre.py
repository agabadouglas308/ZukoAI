# ── COLORS ────────────────────────────────────
BG      = "#0f1923"
SURFACE = "#162030"
CARD    = "#1c2a3a"
BORDER  = "#2a3f55"
ACCENT  = "#7c83fd"
ACCENT2 = "#00d4ff"
GREEN   = "#00e676"
RED     = "#ff5252"
ORANGE  = "#ffb300"
PURPLE  = "#b388ff"
WHITE   = "#f0f4ff"
GRAY    = "#607080"

GLOBAL_STYLE = f"""
QMainWindow, QWidget {{
    background: {BG};
    color: {WHITE};
    font-family: 'Segoe UI', Arial;
}}
QScrollBar:vertical {{
    background: {SURFACE};
    width: 8px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical {{
    background: {BORDER};
    border-radius: 4px;
    min-height: 20px;
}}
QScrollBar::handle:vertical:hover {{
    background: {ACCENT};
}}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{ height: 0; }}
QSlider::groove:horizontal {{
    background: {BORDER};
    height: 4px;
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {ACCENT};
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 8px;
}}
QSlider::sub-page:horizontal {{
    background: {ACCENT};
    border-radius: 2px;
}}
QComboBox {{
    background: {CARD};
    color: {WHITE};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 11px;
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background: {CARD};
    color: {WHITE};
    border: 1px solid {BORDER};
    selection-background-color: {ACCENT};
}}
"""

# ── MIC VISUALIZER ────────────────────────────
class MicVisualizer(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(200, 200)
        self._active   = False
        self._level    = 0.0
        self._angle    = 0
        self._bars     = [0.2] * 12
        self._timer    = QTimer()
        self._timer.timeout.connect(self._update)
        self._timer.start(50)
        self.setStyleSheet(f"background: {CARD}; border-radius: 100px;")

    def set_active(self, active):
        self._active = active

    def set_level(self, level):
        self._level = min(1.0, max(0.0, level))

    def _update(self):
        import random
        self._angle = (self._angle + 3) % 360
        if self._active:
            for i in range(len(self._bars)):
                self._bars[i] = max(
                    0.1,
                    min(1.0, self._bars[i] +
                        random.uniform(-0.15, 0.15))
                )
        else:
            for i in range(len(self._bars)):
                self._bars[i] = max(
                    0.05,
                    self._bars[i] - 0.05
                )
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        cx = self.width()  // 2
        cy = self.height() // 2
        r  = 70

        # Background circle
        p.setBrush(QBrush(QColor(CARD)))
        p.setPen(Qt.NoPen)
        p.drawEllipse(cx - r, cy - r, r*2, r*2)

        # Outer glow ring
        if self._active:
            glow = QColor(ACCENT)
            glow.setAlpha(60)
            p.setBrush(QBrush(glow))
            p.drawEllipse(cx - r - 15, cy - r - 15,
                         (r+15)*2, (r+15)*2)

        # Bars around circle
        n_bars = len(self._bars)
        for i, bar in enumerate(self._bars):
            angle = math.radians(
                (i / n_bars) * 360 + self._angle
            )
            bar_h = int(bar * 35)
            color = QColor(ACCENT if self._active else BORDER)

            x1 = cx + int((r + 5)  * math.cos(angle))
            y1 = cy + int((r + 5)  * math.sin(angle))
            x2 = cx + int((r + 5 + bar_h) * math.cos(angle))
            y2 = cy + int((r + 5 + bar_h) * math.sin(angle))

            pen = QPen(color, 3, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.drawLine(x1, y1, x2, y2)

        # Center mic icon
        p.setPen(Qt.NoPen)
        center_color = QColor(ACCENT if self._active else GRAY)
        p.setBrush(QBrush(center_color))
        p.drawEllipse(cx - 25, cy - 25, 50, 50)

        p.setPen(QPen(QColor(WHITE), 2))
        p.setFont(QFont("Segoe UI", 16))
        p.drawText(cx - 9, cy + 7, "🎤")

        p.end()

# ── WORKER THREADS ────────────────────────────
class ListenerWorker(QThread):
    log_signal    = pyqtSignal(str)
    status_signal = pyqtSignal(str)
    wake_signal   = pyqtSignal(str)
    command_signal= pyqtSignal(str)
    ready_signal  = pyqtSignal(str)

    def run(self):
        from zuko_listener import start_listener

        def cb(event, data):
            if event == "log":
                self.log_signal.emit(data)
            elif event == "status":
                self.status_signal.emit(data)
            elif event == "wake":
                self.wake_signal.emit(data)
            elif event == "command":
                self.command_signal.emit(data)
            elif event == "ready":
                self.ready_signal.emit(data)

        start_listener(callback=cb)

class VoiceTestWorker(QThread):
    result = pyqtSignal(bool, str)

    def __init__(self, text):
        super().__init__()
        self.text = text

    def run(self):
        try:
            from voice_input import listen_once
            success, text = listen_once(timeout=5)
            self.result.emit(success, text)
        except Exception as e:
            self.result.emit(False, str(e))

class SpeakWorker(QThread):
    def __init__(self, text):
        super().__init__()
        self.text = text

    def run(self):
        try:
            from voice_output import speak_now
            speak_now(self.text)
        except Exception as e:
            print(f"Speak failed: {e}")

# ── MAIN VOICE CENTRE WINDOW ──────────────────
class VoiceCentre(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(
            "Zuko 1.0 — Voice Control Centre"
        )
        self.setMinimumSize(1100, 700)
        self.resize(1200, 750)
        self.setStyleSheet(GLOBAL_STYLE)

        # Initialize attributes
        self._listener_worker = None
        self._listener_active = False
        self._clock = QLabel("")
        self._listener_status = QLabel("")
        self._viz = MicVisualizer()
        self._status_lbl = QLabel("READY")
        self._sub_lbl = QLabel("")
        self._start_btn = QPushButton("Start")
        self._speed_slider = QSlider(Qt.Horizontal)
        self._speed_val = QLabel("150")
        self._vol_slider = QSlider(Qt.Horizontal)
        self._vol_val = QLabel("100%")
        self._mute_btn = QPushButton("🔊  Voice Enabled")
        self._ww_dot = QLabel("●")
        self._ww_status = QLabel("NOT LISTENING")
        self._log = QTextEdit()

        self._build()
        self._start_clock()

    def _build(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._topbar())

        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background: {BORDER};")
        root.addWidget(sep)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        body.addWidget(self._left_panel(),  1)

        vsep = QFrame()
        vsep.setFixedWidth(1)
        vsep.setStyleSheet(f"background: {BORDER};")
        body.addWidget(vsep)

        body.addWidget(self._right_panel(), 1)

        body_w = QWidget()
        body_w.setLayout(body)
        root.addWidget(body_w, 1)

        sep2 = QFrame()
        sep2.setFixedHeight(1)
        sep2.setStyleSheet(f"background: {BORDER};")
        root.addWidget(sep2)

        root.addWidget(self._bottom_bar())

    # ── TOP BAR ───────────────────────────────
    def _topbar(self):
        bar = QFrame()
        bar.setFixedHeight(64)
        bar.setStyleSheet(
            f"background: {SURFACE};"
        )
        row = QHBoxLayout(bar)
        row.setContentsMargins(20, 0, 20, 0)

        logo = QLabel("🎙️")
        logo.setFixedSize(44, 44)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet(f"""
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:1,
                stop:0 {RED}, stop:1 {PURPLE}
            );
            border-radius: 10px;
            font-size: 22px;
        """)
        row.addWidget(logo)
        row.addSpacing(14)

        col = QVBoxLayout()
        col.setSpacing(2)
        t1 = QLabel("ZUKO 1.0  —  VOICE CONTROL CENTRE")
        t1.setStyleSheet(f"color:{WHITE}; font-size:14px; font-weight:bold;")
        t2 = QLabel("Phase 2 Feature  ·  All voice systems")
        t2.setStyleSheet(f"color:{GRAY}; font-size:10px;")
        col.addWidget(t1)
        col.addWidget(t2)
        row.addLayout(col)
        row.addStretch()

        r_col = QVBoxLayout()
        r_col.setAlignment(Qt.AlignRight)
        self._clock = QLabel("")
        self._clock.setStyleSheet(
            f"color:{GRAY}; font-size:10px; font-family:Consolas;"
        )
        self._clock.setAlignment(Qt.AlignRight)

        self._listener_status = QLabel(
            "●  LISTENER INACTIVE"
        )
        self._listener_status.setStyleSheet(
            f"color:{ORANGE}; font-size:10px; font-weight:bold;"
        )
        self._listener_status.setAlignment(Qt.AlignRight)

        r_col.addWidget(self._clock)
        r_col.addWidget(self._listener_status)
        row.addLayout(r_col)
        return bar

    # ── LEFT PANEL ────────────────────────────
    def _left_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Mic visualizer
        viz_wrap = QHBoxLayout()
        self._viz = MicVisualizer()
        viz_wrap.addStretch()
        viz_wrap.addWidget(self._viz)
        viz_wrap.addStretch()
        layout.addLayout(viz_wrap)

        # Status label
        self._status_lbl = QLabel("READY")
        self._status_lbl.setAlignment(Qt.AlignCenter)
        self._status_lbl.setStyleSheet(f"""
            color: {WHITE};
            font-size: 18px;
            font-weight: bold;
            letter-spacing: 3px;
        """)
        layout.addWidget(self._status_lbl)

        self._sub_lbl = QLabel(
            "Start listener to activate voice control"
        )
        self._sub_lbl.setAlignment(Qt.AlignCenter)
        self._sub_lbl.setStyleSheet(
            f"color:{GRAY}; font-size:11px;"
        )
        layout.addWidget(self._sub_lbl)

        # Big start button
        self._start_btn = QPushButton(
            "  🎙️   START BACKGROUND LISTENER"
        )
        self._start_btn.setFixedHeight(52)
        self._start_btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {ACCENT}, stop:1 {PURPLE}
                );
                color: {WHITE};
                border: none;
                border-radius: 12px;
                font-size: 13px;
                font-weight: bold;
                letter-spacing: 1px;
            }}
            QPushButton:hover {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #5c63dd, stop:1 #9c27b0
                );
            }}
        """)
        self._start_btn.setCursor(Qt.PointingHandCursor)
        self._start_btn.clicked.connect(
            self._toggle_listener
        )
        layout.addWidget(self._start_btn)

        # Test buttons
        test_row = QHBoxLayout()
        test_row.setSpacing(10)

        for text, fn, bg, hv in [
            ("🎤  Test Mic",    self._test_mic,    CARD,   BORDER),
            ("🔊  Test Voice",  self._test_voice,  CARD,   BORDER),
            ("👋  Greet Me",    self._greet,       CARD,   BORDER),
        ]:
            b = QPushButton(text)
            b.setFixedHeight(40)
            b.setStyleSheet(f"""
                QPushButton {{
                    background: {bg};
                    color: {WHITE};
                    border: 1px solid {BORDER};
                    border-radius: 10px;
                    font-size: 11px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background: {hv};
                    border-color: {ACCENT};
                }}
            """)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(fn)
            test_row.addWidget(b)

        layout.addLayout(test_row)

        # Voice settings
        settings_frame = QFrame()
        settings_frame.setStyleSheet(f"""
            QFrame {{
                background: {CARD};
                border-radius: 12px;
                border: 1px solid {BORDER};
            }}
        """)
        sf_layout = QVBoxLayout(settings_frame)
        sf_layout.setContentsMargins(16, 14, 16, 14)
        sf_layout.setSpacing(12)

        title = QLabel("VOICE SETTINGS")
        title.setStyleSheet(
            f"color:{GRAY}; font-size:9px; font-weight:bold; letter-spacing:1px;"
        )
        sf_layout.addWidget(title)

        # Speed
        speed_row = QHBoxLayout()
        speed_lbl = QLabel("Speed:")
        speed_lbl.setStyleSheet(
            f"color:{WHITE}; font-size:11px;"
        )
        speed_lbl.setFixedWidth(60)

        self._speed_slider = QSlider(Qt.Horizontal)
        self._speed_slider.setRange(80, 300)
        self._speed_slider.setValue(150)
        self._speed_slider.valueChanged.connect(
            lambda v: self._set_speed(v)
        )

        self._speed_val = QLabel("150")
        self._speed_val.setStyleSheet(
            f"color:{ACCENT}; font-size:11px; font-weight:bold;"
        )
        self._speed_val.setFixedWidth(35)

        speed_row.addWidget(speed_lbl)
        speed_row.addWidget(self._speed_slider)
        speed_row.addWidget(self._speed_val)
        sf_layout.addLayout(speed_row)

        # Volume
        vol_row = QHBoxLayout()
        vol_lbl = QLabel("Volume:")
        vol_lbl.setStyleSheet(
            f"color:{WHITE}; font-size:11px;"
        )
        vol_lbl.setFixedWidth(60)

        self._vol_slider = QSlider(Qt.Horizontal)
        self._vol_slider.setRange(0, 100)
        self._vol_slider.setValue(100)
        self._vol_slider.valueChanged.connect(
            lambda v: self._set_volume(v)
        )

        self._vol_val = QLabel("100%")
        self._vol_val.setStyleSheet(
            f"color:{ACCENT}; font-size:11px; font-weight:bold;"
        )
        self._vol_val.setFixedWidth(35)

        vol_row.addWidget(vol_lbl)
        vol_row.addWidget(self._vol_slider)
        vol_row.addWidget(self._vol_val)
        sf_layout.addLayout(vol_row)

        # Mute toggle
        self._mute_btn = QPushButton("🔊  Voice Enabled")
        self._mute_btn.setFixedHeight(36)
        self._mute_btn.setStyleSheet(f"""
            QPushButton {{
                background: {CARD};
                color: {GREEN};
                border: 1px solid {GREEN};
                border-radius: 8px;
                font-size: 11px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: {GREEN}22;
            }}
        """)
        self._mute_btn.setCursor(Qt.PointingHandCursor)
        self._mute_btn.clicked.connect(self._toggle_mute)
        sf_layout.addWidget(self._mute_btn)

        layout.addWidget(settings_frame)
        layout.addStretch()
        return panel

    # ── RIGHT PANEL ───────────────────────────
    def _right_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        def section(title):
            lbl = QLabel(f"  {title}")
            lbl.setFixedHeight(38)
            lbl.setStyleSheet(f"""
                color: {GRAY};
                font-size: 9px;
                font-weight: bold;
                letter-spacing: 1.5px;
                background: {SURFACE};
                border-bottom: 1px solid {BORDER};
            """)
            return lbl

        # Wake word status
        layout.addWidget(section("WAKE WORD STATUS"))
        ww_frame = QFrame()
        ww_frame.setStyleSheet(
            f"background:{CARD}; border-bottom:1px solid {BORDER};"
        )
        ww_row = QHBoxLayout(ww_frame)
        ww_row.setContentsMargins(16, 14, 16, 14)

        self._ww_dot = QLabel("●")
        self._ww_dot.setStyleSheet(
            f"color:{ORANGE}; font-size:18px; background:transparent;"
        )

        ww_col = QVBoxLayout()
        self._ww_status = QLabel("NOT LISTENING")
        self._ww_status.setStyleSheet(
            f"color:{ORANGE}; font-size:11px; font-weight:bold;"
        )
        ww_hint = QLabel(
            "Say 'Hey Zuko' to activate from any app"
        )
        ww_hint.setStyleSheet(
            f"color:{GRAY}; font-size:9px;"
        )
        ww_col.addWidget(self._ww_status)
        ww_col.addWidget(ww_hint)

        ww_row.addWidget(self._ww_dot)
        ww_row.addSpacing(10)
        ww_row.addLayout(ww_col)
        ww_row.addStretch()
        layout.addWidget(ww_frame)

        # Live voice log
        layout.addWidget(section("VOICE LOG"))
        self._log = QTextEdit()
        self._log.setReadOnly(True)
        self._log.setStyleSheet(f"""
            QTextEdit {{
                background: #0a1218;
                color: {GREEN};
                border: none;
                padding: 12px;
                font-family: Consolas;
                font-size: 10px;
                line-height: 1.6;
            }}
        """)
        layout.addWidget(self._log, 1)

        # Recent commands
        layout.addWidget(section("RECENT COMMANDS"))
        self._commands = QTextEdit()
        self._commands.setReadOnly(True)
        self._commands.setFixedHeight(160)
        self._commands.setStyleSheet(f"""
            QTextEdit {{
                background: {CARD};
                color: {WHITE};
                border: none;
                padding: 12px;
                font-family: 'Segoe UI';
                font-size: 11px;
                line-height: 1.6;
            }}
        """)
        layout.addWidget(self._commands)

        # Wake words list
        layout.addWidget(section("SUPPORTED WAKE WORDS"))
        ww_list = QFrame()
        ww_list.setStyleSheet(
            f"background:{CARD}; border-top:1px solid {BORDER};"
        )
        ww_grid = QGridLayout(ww_list)
        ww_grid.setContentsMargins(16, 10, 16, 10)
        ww_grid.setSpacing(8)

        words = [
            "Hey Zuko", "Zuko",
            "OK Zuko", "Hey Zuko Wake Up",
            "Zuko Wake Up", "Zuko Listen"
        ]
        for i, w in enumerate(words):
            lbl = QLabel(f"  {w}")
            lbl.setStyleSheet(f"""
                background: {SURFACE};
                color: {ACCENT2};
                border: 1px solid {BORDER};
                border-radius: 6px;
                padding: 4px 10px;
                font-size: 10px;
                font-family: Consolas;
                font-weight: bold;
            """)
            ww_grid.addWidget(lbl, i//2, i%2)

        layout.addWidget(ww_list)
        return panel

    # ── BOTTOM BAR ────────────────────────────
    def _bottom_bar(self):
        bar = QFrame()
        bar.setFixedHeight(50)
        bar.setStyleSheet(f"background:{SURFACE};")

        row = QHBoxLayout(bar)
        row.setContentsMargins(20, 0, 20, 0)

        info = QLabel(
            "🇺🇬  Zuko 1.0  ·  Phase 2  ·  "
            "Voice Control Centre  ·  Built by Douglas"
        )
        info.setStyleSheet(f"color:{GRAY}; font-size:9px;")
        row.addWidget(info)
        row.addStretch()

        for text, fn, bg, hv in [
            ("🗑️  Clear Log", self._clear_log, CARD, BORDER),
            ("❌  Close",     self.close,      "#2d1515", "#c62828"),
        ]:
            b = QPushButton(text)
            b.setFixedHeight(32)
            b.setStyleSheet(f"""
                QPushButton {{
                    background: {bg};
                    color: {WHITE};
                    border: none;
                    border-radius: 8px;
                    padding: 0 16px;
                    font-size: 10px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background: {hv};
                }}
            """)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(fn)
            row.addWidget(b)
            row.addSpacing(6)

        return bar

    # ── HELPERS ───────────────────────────────
    def _log_msg(self, msg):
        t = datetime.now().strftime("%H:%M:%S")
        self._log.append(f"[{t}]  {msg}")
        self._log.moveCursor(QTextCursor.End)

    def _add_command(self, cmd):
        t = datetime.now().strftime("%H:%M")
        self._commands.append(f"[{t}]  {cmd}")
        self._commands.moveCursor(QTextCursor.End)

    def _set_status(self, text, color=WHITE):
        self._status_lbl.setText(text)
        self._status_lbl.setStyleSheet(f"""
            color: {color};
            font-size: 18px;
            font-weight: bold;
            letter-spacing: 3px;
        """)

    def _start_clock(self):
        t = QTimer(self)
        t.timeout.connect(
            lambda: self._clock.setText(
                datetime.now().strftime(
                    "%A  %d %B %Y  ·  %H:%M:%S"
                )
            )
        )
        t.start(1000)

    # ── ACTIONS ───────────────────────────────
    def _toggle_listener(self):
        if self._listener_active:
            self._stop_listener()
        else:
            self._start_listener()

    def _start_listener(self):
        try:
            from zuko_listener import start_listener
            start_listener()
        except ImportError as e:
            print(f"Import error: {e}")
        except Exception as e:
            print(f"Unexpected error: {e}")

    def _stop_listener(self):
        self._listener_active = False
        self._viz.set_active(False)
        self._set_status("STOPPED", ORANGE)
        self._sub_lbl.setText("Listener stopped")
        self._start_btn.setText(
            "  🎙️   START BACKGROUND LISTENER"
        )
        self._start_btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {ACCENT}, stop:1 {PURPLE}
                );
                color: {WHITE};
                border: none;
                border-radius: 12px;
                font-size: 13px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #5c63dd, stop:1 #9c27b0
                );
            }}
        """)
        self._listener_status.setText(
            "●  LISTENER INACTIVE"
        )
        self._listener_status.setStyleSheet(
            f"color:{ORANGE}; font-size:10px; font-weight:bold;"
        )
        self._ww_status.setText("NOT LISTENING")
        self._ww_status.setStyleSheet(
            f"color:{ORANGE}; font-size:11px; font-weight:bold;"
        )
        self._ww_dot.setStyleSheet(
            f"color:{ORANGE}; font-size:18px; background:transparent;"
        )
        if self._listener_worker:
            from zuko_listener import stop_listener
            stop_listener()
        self._log_msg("Listener stopped.")

    def _test_mic(self):
        self._set_status("TESTING MIC...", ORANGE)
        self._log_msg("Testing microphone...")
        self._viz.set_active(True)

        worker = VoiceTestWorker("")
        worker.result.connect(lambda ok, txt: (
            self._set_status(
                "MIC OK" if ok else "MIC ERROR",
                GREEN if ok else RED
            ),
            self._log_msg(
                f"Mic test: {'OK' if ok else 'FAILED'} — {txt}"
            ),
            self._viz.set_active(False)
        ))

        def run():
            from voice_input import test_microphone
            ok, msg = test_microphone()
            worker.result.emit(ok, msg)

        threading.Thread(target=run, daemon=True).start()

    def _test_voice(self):
        self._log_msg("Testing voice output...")
        self._set_status("SPEAKING...", ACCENT)
        worker = SpeakWorker(
            "Testing voice output. Zuko is working correctly Douglas."
        )
        worker.finished.connect(
            lambda: self._set_status("READY", WHITE)
        )
        worker.start()

    def _greet(self):
        self._log_msg("Playing greeting...")
        self._set_status("GREETING...", PURPLE)
        worker = SpeakWorker("")

        def run():
            from voice_tasks import voice_greeting
            voice_greeting()

        threading.Thread(target=run, daemon=True).start()
        QTimer.singleShot(
            4000,
            lambda: self._set_status("READY", WHITE)
        )

    def _set_speed(self, value):
        self._speed_val.setText(str(value))

    def _set_volume(self, value):
        self._vol_val.setText(f"{value}%")

    def _update_sub_label(self, text):
        self._sub_lbl.setText(text)

    def _clear_log(self):
        self._log.clear()
        self._log_msg("Log cleared.")

