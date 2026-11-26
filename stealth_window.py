import sys
import ctypes
from PyQt6.QtCore import Qt, QPoint, pyqtSignal, QObject
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextBrowser,
    QLineEdit, QPushButton, QSlider, QComboBox, QFrame, QGraphicsDropShadowEffect
)
from PyQt6.QtGui import QColor, QFont, QIcon
from config import WDA_EXCLUDEFROMCAPTURE
from audio_capture import get_available_output_devices


class CommSignals(QObject):
    """Thread-safe signals for updating the GUI from background audio/AI threads."""
    status_updated = pyqtSignal(str)
    transcription_ready = pyqtSignal(str)
    answer_chunk = pyqtSignal(str)
    answer_finished = pyqtSignal()
    device_changed = pyqtSignal(str)


class StealthWindow(QWidget):
    def __init__(self, signals: CommSignals, on_ask_manual=None, on_device_selected=None, on_clear_memory=None):
        super().__init__()
        self.signals = signals
        self.on_ask_manual = on_ask_manual
        self.on_device_selected = on_device_selected
        self.on_clear_memory = on_clear_memory

        self.drag_position = QPoint()
        self.is_minimized_view = False
        self.current_answer_text = ""

        self._setup_window_properties()
        self._build_ui()
        self._connect_signals()

    def _setup_window_properties(self):
        # Frameless, Always on Top, Clean Tool window
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.SubWindow
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(520, 620)
        self.setMinimumSize(420, 300)

    def showEvent(self, event):
        super().showEvent(event)
        self.apply_stealth_protection()

    def apply_stealth_protection(self):
        """
        Uses Windows Desktop Window Manager to exclude this window from screen capture/shares.
        Invisible on Zoom, Google Meet, Microsoft Teams, Discord, OBS, Snipping tool, etc.
        """
        try:
            hwnd = int(self.winId())
            res = ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
            if res:
                print(f"[Stealth] Window HWND {hwnd} successfully hidden from screen capture!")
            else:
                err = ctypes.GetLastError()
                print(f"[Stealth] Warning: SetWindowDisplayAffinity returned 0, error code: {err}")
        except Exception as e:
            print(f"[Stealth] Failed to set window display affinity: {e}")

    def _build_ui(self):
        # Outer layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # Central Container Frame with modern glass dark style
        self.container = QFrame(self)
        self.container.setObjectName("container")
        self.container.setStyleSheet("""
            QFrame#container {
                background-color: rgba(22, 27, 34, 0.95);
                border: 1px solid rgba(88, 166, 255, 0.3);
                border-radius: 12px;
            }
            QLabel {
                color: #e6edf3;
                font-family: 'Segoe UI', sans-serif;
            }
            QPushButton {
                background-color: #21262d;
                color: #c9d1d9;
                border: 1px solid #30363d;
                border-radius: 6px;
                padding: 4px 10px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #30363d;
                color: #ffffff;
                border-color: #8b949e;
            }
            QPushButton#closeBtn:hover {
                background-color: #da3633;
                border-color: #f85149;
                color: #ffffff;
            }
            QComboBox {
                background-color: #161b22;
                color: #8b949e;
                border: 1px solid #30363d;
                border-radius: 4px;
                padding: 2px 6px;
                font-size: 11px;
            }
            QLineEdit {
                background-color: #0d1117;
                color: #ffffff;
                border: 1px solid #30363d;
                border-radius: 6px;
                padding: 6px 10px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #58a6ff;
            }
            QTextBrowser {
                background-color: #0d1117;
                color: #e6edf3;
                border: 1px solid #30363d;
                border-radius: 8px;
                padding: 8px;
                font-size: 13px;
                line-height: 1.4;
            }
            QSlider::groove:horizontal {
                height: 4px;
                background: #30363d;
                border-radius: 2px;
            }
            QSlider::sub-page:horizontal {
                background: #58a6ff;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #ffffff;
                width: 12px;
                margin-top: -4px;
                margin-bottom: -4px;
                border-radius: 6px;
            }
        """)

        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(14, 12, 14, 12)
        container_layout.setSpacing(10)

        # 1. Header (Draggable)
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)

        # Status indicator dot
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet("color: #3fb950; font-size: 14px;")
        header_layout.addWidget(self.status_dot)

        # Title
        self.title_label = QLabel("Stealth Copilot")
        self.title_label.setStyleSheet("font-weight: bold; font-size: 13px; color: #58a6ff;")
        header_layout.addWidget(self.title_label)

        # Status text
        self.status_label = QLabel("Listening to call...")
        self.status_label.setStyleSheet("font-size: 11px; color: #8b949e;")
        header_layout.addWidget(self.status_label)

        header_layout.addStretch()

        # Stealth Tag Badge
        badge = QLabel("🛡️ Hidden from call")
        badge.setStyleSheet("font-size: 10px; color: #3fb950; background: rgba(63, 185, 80, 0.15); border-radius: 4px; padding: 2px 6px;")
        header_layout.addWidget(badge)

        # Minimize/Collapse Button
        self.min_btn = QPushButton("—")
        self.min_btn.setFixedSize(24, 24)
        self.min_btn.clicked.connect(self.toggle_compact_mode)
        header_layout.addWidget(self.min_btn)

        # Close Button
        close_btn = QPushButton("✕")
        close_btn.setObjectName("closeBtn")
        close_btn.setFixedSize(24, 24)
        close_btn.clicked.connect(self.close)
        header_layout.addWidget(close_btn)

        container_layout.addLayout(header_layout)

        # 2. Controls Row (Device Selection, Opacity, Clear Memory)
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(8)

        # Device combo
        self.device_combo = QComboBox()
        self.device_combo.addItem("Default Device (Auto)", "")
        try:
            for dev in get_available_output_devices():
                self.device_combo.addItem(f"🔊 {dev['name']}", dev['id'])
        except Exception:
            pass
        self.device_combo.currentIndexChanged.connect(self._on_device_selection_changed)
        controls_layout.addWidget(self.device_combo, stretch=2)

        # Opacity slider
        opacity_lbl = QLabel("Opacity:")
        opacity_lbl.setStyleSheet("font-size: 11px; color: #8b949e;")
        controls_layout.addWidget(opacity_lbl)

        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(30, 100)
        self.opacity_slider.setValue(95)
        self.opacity_slider.setFixedWidth(80)
        self.opacity_slider.valueChanged.connect(self._on_opacity_change)
        controls_layout.addWidget(self.opacity_slider)

        # Clear Memory Button
        clear_btn = QPushButton("Clear Context")
        clear_btn.setStyleSheet("font-size: 11px; padding: 3px 8px;")
        clear_btn.clicked.connect(self._clear_context)
        controls_layout.addWidget(clear_btn)

        container_layout.addLayout(controls_layout)

        # 3. Transcribed Question Display
        q_label = QLabel("Caller Asked:")
        q_label.setStyleSheet("font-size: 11px; font-weight: bold; color: #8b949e;")
        container_layout.addWidget(q_label)

        self.question_box = QTextBrowser()
        self.question_box.setMaximumHeight(80)
        self.question_box.setPlaceholderText("Waiting for caller voice from call (or type below)...")
        container_layout.addWidget(self.question_box)

        # 4. AI Answer Teleprompter Display
        a_label = QLabel("Copilot Teleprompter:")
        a_label.setStyleSheet("font-size: 11px; font-weight: bold; color: #58a6ff;")
        container_layout.addWidget(a_label)

        self.answer_box = QTextBrowser()
        self.answer_box.setPlaceholderText("Instant AI suggestions and talking points will stream here...")
        self.answer_box.setOpenExternalLinks(True)
        container_layout.addWidget(self.answer_box, stretch=1)

        # 5. Manual Input Box (Emergency/Manual Ask)
        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Type a question manually or press Enter...")
        self.input_field.returnPressed.connect(self._handle_manual_submit)
        input_layout.addWidget(self.input_field)

        ask_btn = QPushButton("Ask Groq")
        ask_btn.setStyleSheet("background-color: #238636; color: white; font-weight: bold; border-color: #2ea043;")
        ask_btn.clicked.connect(self._handle_manual_submit)
        input_layout.addWidget(ask_btn)

        container_layout.addLayout(input_layout)
        main_layout.addWidget(self.container)

    def _connect_signals(self):
        self.signals.status_updated.connect(self.update_status)
        self.signals.transcription_ready.connect(self.on_transcription_received)
        self.signals.answer_chunk.connect(self.on_answer_chunk_received)
        self.signals.answer_finished.connect(self.on_answer_finished)

    def _on_opacity_change(self, val):
        alpha = val / 100.0
        self.setWindowOpacity(alpha)

    def _on_device_selection_changed(self, index):
        dev_id = self.device_combo.currentData()
        if self.on_device_selected:
            self.on_device_selected(dev_id)

    def _clear_context(self):
        self.question_box.clear()
        self.answer_box.clear()
        self.current_answer_text = ""
        if self.on_clear_memory:
            self.on_clear_memory()
        self.update_status("Memory cleared", color="#8b949e")

    def toggle_compact_mode(self):
        if not self.is_minimized_view:
            self.question_box.hide()
            self.input_field.parentWidget().hide() if self.input_field.parentWidget() else None
            self.resize(self.width(), 320)
            self.min_btn.setText("＋")
            self.is_minimized_view = True
        else:
            self.question_box.show()
            self.resize(self.width(), 620)
            self.min_btn.setText("—")
            self.is_minimized_view = False

    def update_status(self, text: str, color: str = None):
        self.status_label.setText(text)
        if color:
            self.status_dot.setStyleSheet(f"color: {color}; font-size: 14px;")
        elif "talking" in text.lower():
            self.status_dot.setStyleSheet("color: #d29922; font-size: 14px;") # orange
        elif "answering" in text.lower() or "thinking" in text.lower():
            self.status_dot.setStyleSheet("color: #58a6ff; font-size: 14px;") # blue
        elif "error" in text.lower():
            self.status_dot.setStyleSheet("color: #f85149; font-size: 14px;") # red
        else:
            self.status_dot.setStyleSheet("color: #3fb950; font-size: 14px;") # green

    def on_transcription_received(self, text: str):
        self.question_box.setPlainText(text)
        self.current_answer_text = ""
        self.answer_box.clear()
        self.update_status("Groq thinking...", color="#58a6ff")

    def on_answer_chunk_received(self, chunk: str):
        self.current_answer_text += chunk
        # Convert simple markdown to html
        html = self._format_markdown_html(self.current_answer_text)
        self.answer_box.setHtml(html)
        # Auto scroll to bottom
        cursor = self.answer_box.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.answer_box.setTextCursor(cursor)

    def on_answer_finished(self):
        self.update_status("Ready / Listening...", color="#3fb950")

    def _format_markdown_html(self, text: str) -> str:
        # Simple fast markdown formatter for bold and lists
        import html
        escaped = html.escape(text)
        # Replace **bold**
        import re
        formatted = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', escaped)
        formatted = formatted.replace('\n', '<br>')
        return f"<div style='font-family: Segoe UI, sans-serif; font-size: 13px; color: #e6edf3;'>{formatted}</div>"

    def _handle_manual_submit(self):
        text = self.input_field.text().strip()
        if not text:
            return
        self.input_field.clear()
        self.on_transcription_received(text)
        if self.on_ask_manual:
            self.on_ask_manual(text)

    # Enable window dragging by header
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()
