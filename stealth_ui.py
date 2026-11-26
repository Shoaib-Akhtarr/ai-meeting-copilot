import ctypes
import threading
import customtkinter as ctk
import tkinter as tk
import warnings
import re
from config import WDA_EXCLUDEFROMCAPTURE
from audio_capture import get_available_output_devices
from app_detector import detect_meeting_software

warnings.filterwarnings("ignore")

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class StealthUI(ctk.CTk):
    """
    Liquid Glass Meeting Copilot UI.
    Aesthetic based strictly on translucent white liquid glass with no yellow or multi-color noise.
    """
    def __init__(self, on_start_meeting=None, on_ask_manual=None, on_device_selected=None, on_clear_memory=None):
        super().__init__()
        self.on_start_meeting = on_start_meeting
        self.on_ask_manual = on_ask_manual
        self.on_device_selected = on_device_selected
        self.on_clear_memory = on_clear_memory

        self.title("Stealth Copilot")
        self.geometry("520x680+120+60")
        
        # Transparent borderless overlay
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.94)

        self._drag_data = {"x": 0, "y": 0}
        self.is_compact = False
        self.is_meeting_active = False
        self.current_answer_text = ""
        self.detected_app_name = "Scanning..."

        self._build_liquid_glass_ui()
        self.update()
        self.apply_stealth_affinity()

        threading.Thread(target=self._initial_software_scan, daemon=True).start()

    def apply_stealth_affinity(self):
        """Exclude window from screen capture (Zoom, Google Meet, Teams, OBS, Discord)."""
        try:
            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()
            res = ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
            if res:
                print(f"[Liquid Glass HUD] Protected HWND {hwnd} from screen capture!")
            else:
                err = ctypes.GetLastError()
                print(f"[Liquid Glass HUD] Affinity code 0, error: {err}")
        except Exception as e:
            print(f"[Liquid Glass HUD] Display affinity error: {e}")

    def _build_liquid_glass_ui(self):
        # Outer Liquid Glass Container Frame
        self.master_frame = ctk.CTkFrame(
            self,
            corner_radius=26,
            fg_color="#f8fafc",
            border_color="#ffffff",
            border_width=2
        )
        self.master_frame.pack(fill="both", expand=True, padx=2, pady=2)

        # ---------------- 1. Top Bar: 3 Dots + Navigation ----------------
        self.header = ctk.CTkFrame(self.master_frame, height=44, corner_radius=18, fg_color="#ffffff")
        self.header.pack(fill="x", padx=10, pady=(10, 6))
        self.header.bind("<ButtonPress-1>", self._start_move)
        self.header.bind("<ButtonRelease-1>", self._stop_move)
        self.header.bind("<B1-Motion>", self._do_move)

        # 3 minimal dots matching reference image
        dots_box = ctk.CTkFrame(self.header, fg_color="transparent")
        dots_box.pack(side="left", padx=(12, 6))
        dots_box.bind("<ButtonPress-1>", self._start_move)
        dots_box.bind("<B1-Motion>", self._do_move)

        ctk.CTkLabel(dots_box, text="●", text_color="#0f172a", font=("Segoe UI", 12)).pack(side="left", padx=1)
        ctk.CTkLabel(dots_box, text="●", text_color="#94a3b8", font=("Segoe UI", 12)).pack(side="left", padx=1)
        ctk.CTkLabel(dots_box, text="●", text_color="#cbd5e1", font=("Segoe UI", 12)).pack(side="left", padx=1)

        # Clean title
        self.title_lbl = ctk.CTkLabel(self.header, text="STEALTH COPILOT", text_color="#0f172a", font=("Segoe UI", 11, "bold"))
        self.title_lbl.pack(side="left", padx=6)
        self.title_lbl.bind("<ButtonPress-1>", self._start_move)
        self.title_lbl.bind("<B1-Motion>", self._do_move)

        # Close Button
        close_btn = ctk.CTkButton(
            self.header, text="✕", width=28, height=28, corner_radius=14,
            fg_color="#f1f5f9", text_color="#0f172a", hover_color="#fee2e2",
            font=("Segoe UI", 11, "bold"), command=self.destroy
        )
        close_btn.pack(side="right", padx=6, pady=6)

        # Compact Button
        self.compact_btn = ctk.CTkButton(
            self.header, text="—", width=28, height=28, corner_radius=14,
            fg_color="#f1f5f9", text_color="#0f172a", hover_color="#e2e8f0",
            font=("Segoe UI", 11, "bold"), command=self.toggle_compact
        )
        self.compact_btn.pack(side="right", padx=2, pady=6)

        # Pure White Stealth Badge
        badge = ctk.CTkLabel(
            self.header, text="🛡️ Invisible", text_color="#0f172a",
            fg_color="#f1f5f9", corner_radius=12, font=("Segoe UI", 10, "bold"), padx=8, pady=3
        )
        badge.pack(side="right", padx=6)
        badge.bind("<ButtonPress-1>", self._start_move)
        badge.bind("<B1-Motion>", self._do_move)

        # ---------------- 2. Subbar (Audio, Glass Opacity, Mode) ----------------
        self.subbar = ctk.CTkFrame(self.master_frame, height=36, corner_radius=14, fg_color="#ffffff")
        self.subbar.pack(fill="x", padx=10, pady=(0, 6))

        dev_lbl = ctk.CTkLabel(self.subbar, text="Audio:", text_color="#0f172a", font=("Segoe UI", 11, "bold"))
        dev_lbl.pack(side="left", padx=(10, 4))

        devices = get_available_output_devices()
        self.device_map = {"Default (Auto)": None}
        device_names = ["Default (Auto)"]
        for d in devices:
            name = d["name"]
            device_names.append(name)
            self.device_map[name] = d["id"]

        self.device_dropdown = ctk.CTkComboBox(
            self.subbar, values=device_names, width=170, height=26, corner_radius=13,
            fg_color="#f8fafc", text_color="#0f172a", dropdown_text_color="#0f172a",
            button_color="#e2e8f0", button_hover_color="#cbd5e1", command=self._on_device_changed
        )
        self.device_dropdown.set("Default (Auto)")
        self.device_dropdown.pack(side="left", padx=2)

        op_lbl = ctk.CTkLabel(self.subbar, text="Glass:", text_color="#0f172a", font=("Segoe UI", 11, "bold"))
        op_lbl.pack(side="left", padx=(10, 4))

        self.opacity_slider = ctk.CTkSlider(
            self.subbar, from_=30, to=100, number_of_steps=70, width=80, height=14,
            progress_color="#0f172a", button_color="#0f172a", button_hover_color="#334155",
            command=self._on_opacity_slide
        )
        self.opacity_slider.set(94)
        self.opacity_slider.pack(side="left", padx=2, fill="x", expand=True)

        self.toggle_view_btn = ctk.CTkButton(
            self.subbar, text="Briefing", width=68, height=26, corner_radius=13,
            fg_color="#f1f5f9", text_color="#0f172a", hover_color="#e2e8f0",
            font=("Segoe UI", 10, "bold"), command=self.toggle_setup_view
        )
        self.toggle_view_btn.pack(side="right", padx=(2, 6))

        self.clear_btn = ctk.CTkButton(
            self.subbar, text="Clear", width=52, height=26, corner_radius=13,
            fg_color="#f1f5f9", text_color="#0f172a", hover_color="#e2e8f0",
            font=("Segoe UI", 10, "bold"), command=self._clear_memory
        )
        self.clear_btn.pack(side="right", padx=2)

        # Screen Viewport
        self.screens_frame = ctk.CTkFrame(self.master_frame, corner_radius=18, fg_color="transparent")
        self.screens_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self._build_setup_screen()
        self._build_live_screen()

        self.live_screen_frame.pack_forget()
        self.setup_screen_frame.pack(fill="both", expand=True)

    def _initial_software_scan(self):
        try:
            app_name, _ = detect_meeting_software()
            self.detected_app_name = app_name
            self.after(0, lambda: self._update_detected_badge(app_name))
        except Exception:
            pass

    def _update_detected_badge(self, app_name: str):
        if hasattr(self, "detected_preview_lbl"):
            self.detected_preview_lbl.configure(text=f"Target: {app_name}")

    # ---------------- 3. View 1: Briefing Setup ----------------
    def _build_setup_screen(self):
        self.setup_screen_frame = ctk.CTkFrame(self.screens_frame, fg_color="transparent")

        title_box = ctk.CTkFrame(self.setup_screen_frame, fg_color="transparent")
        title_box.pack(fill="x", side="top", pady=(2, 4))

        h1 = ctk.CTkLabel(title_box, text="Ground Truth & Briefing Notes", text_color="#0f172a", font=("Segoe UI", 13, "bold"))
        h1.pack(anchor="w")

        sub = ctk.CTkLabel(
            title_box,
            text="Provide your resume summary or talking points so Groq tailors every answer accurately.",
            text_color="#64748b", font=("Segoe UI", 10), justify="left"
        )
        sub.pack(anchor="w", pady=(1, 2))

        # Preset Pills (Basic White)
        preset_frame = ctk.CTkFrame(self.setup_screen_frame, fg_color="transparent")
        preset_frame.pack(fill="x", side="top", pady=(2, 6))

        ctk.CTkButton(
            preset_frame, text="Tech Preset", width=100, height=26, corner_radius=13,
            fg_color="#ffffff", text_color="#0f172a", hover_color="#f1f5f9", font=("Segoe UI", 10, "bold"),
            command=self._preset_tech_interview
        ).pack(side="left", padx=(0, 4))

        ctk.CTkButton(
            preset_frame, text="Client Preset", width=95, height=26, corner_radius=13,
            fg_color="#ffffff", text_color="#0f172a", hover_color="#f1f5f9", font=("Segoe UI", 10, "bold"),
            command=self._preset_client_call
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            preset_frame, text="Clear", width=55, height=26, corner_radius=13,
            fg_color="#ffffff", text_color="#0f172a", hover_color="#f1f5f9", font=("Segoe UI", 10, "bold"),
            command=lambda: self.pre_meeting_text.delete("1.0", "end")
        ).pack(side="left", padx=4)

        # Action Station (Pinned to bottom first)
        self.action_card = ctk.CTkFrame(
            self.setup_screen_frame, corner_radius=20, fg_color="#ffffff",
            border_color="#e2e8f0", border_width=1
        )
        self.action_card.pack(fill="x", side="bottom", pady=(8, 2), padx=2)

        self.detected_preview_lbl = ctk.CTkLabel(
            self.action_card, text="Target: Scanning running meeting software...",
            text_color="#0f172a", font=("Segoe UI", 11, "bold")
        )
        self.detected_preview_lbl.pack(anchor="w", padx=14, pady=(10, 4))

        # White Pill Button matching reference image ("Discover More" style)
        self.start_meeting_btn = ctk.CTkButton(
            self.action_card,
            text="Start Meeting (Connect Audio & Copilot)",
            height=46,
            corner_radius=23,
            fg_color="#0f172a",
            hover_color="#1e293b",
            text_color="#ffffff",
            font=("Segoe UI", 12, "bold"),
            cursor="hand2",
            command=self._on_start_meeting_clicked
        )
        self.start_meeting_btn.pack(fill="x", padx=14, pady=(2, 10))

        # Central text area
        text_card = ctk.CTkFrame(self.setup_screen_frame, corner_radius=18, fg_color="#ffffff", border_color="#e2e8f0", border_width=1)
        text_card.pack(fill="both", expand=True, side="top", pady=(2, 4), padx=2)

        self.pre_meeting_text = ctk.CTkTextbox(
            text_card,
            fg_color="#ffffff",
            text_color="#0f172a",
            font=("Segoe UI", 11),
            corner_radius=14,
            wrap="word",
            activate_scrollbars=True
        )
        self.pre_meeting_text.pack(fill="both", expand=True, padx=10, pady=10)
        self.pre_meeting_text.insert(
            "1.0",
            "Role: Senior Full Stack Engineer\n"
            "Experience: 5+ years with Python, Fast-paced APIs, React, AWS, Docker, and PostgreSQL.\n"
            "Key Project: Architected a real-time event streaming platform handling 25,000 requests/sec with 99.99% uptime.\n"
            "Target Company: Building scalable cloud products with high reliability.\n"
            "Talking Points: Emphasize clean code, systematic debugging, leadership, and proactive problem solving."
        )

    # ---------------- 4. View 2: Live Teleprompter HUD ----------------
    def _build_live_screen(self):
        self.live_screen_frame = ctk.CTkFrame(self.screens_frame, fg_color="transparent")

        # Top status strip (Pure white liquid glass)
        self.live_banner = ctk.CTkFrame(self.live_screen_frame, corner_radius=14, fg_color="#ffffff", border_color="#e2e8f0", border_width=1)
        self.live_banner.pack(fill="x", pady=(0, 6))

        self.detected_app_lbl = ctk.CTkLabel(self.live_banner, text="Live Call: Detecting...", text_color="#0f172a", font=("Segoe UI", 11, "bold"))
        self.detected_app_lbl.pack(side="left", padx=12, pady=7)

        ctk.CTkButton(
            self.live_banner, text="Recheck", width=65, height=22, corner_radius=11,
            fg_color="#f1f5f9", text_color="#0f172a", hover_color="#e2e8f0",
            font=("Segoe UI", 9, "bold"), command=self.refresh_software_detection
        ).pack(side="right", padx=8, pady=4)

        # Question Card (Pure White Glass)
        self.q_container = ctk.CTkFrame(self.live_screen_frame, corner_radius=18, fg_color="#ffffff", border_color="#e2e8f0", border_width=1)
        self.q_container.pack(fill="x", pady=(2, 6))

        q_head = ctk.CTkLabel(self.q_container, text="CALLER QUESTION (CLEAN INTENT):", text_color="#64748b", font=("Segoe UI", 9, "bold"))
        q_head.pack(anchor="w", padx=12, pady=(8, 2))

        self.question_text = ctk.CTkTextbox(
            self.q_container, height=65, fg_color="#f8fafc", text_color="#0f172a",
            font=("Segoe UI", 11, "bold"), corner_radius=12, wrap="word"
        )
        self.question_text.pack(fill="x", padx=10, pady=(0, 10))
        self.question_text.insert("1.0", "Listening for questions from your call...")

        # Teleprompter Card (Pure White Glass)
        self.a_container = ctk.CTkFrame(self.live_screen_frame, corner_radius=18, fg_color="#ffffff", border_color="#e2e8f0", border_width=1)
        self.a_container.pack(fill="both", expand=True, pady=(2, 4))

        a_head = ctk.CTkLabel(self.a_container, text="PROFESSIONAL ANSWER (RECITE DIRECTLY):", text_color="#0f172a", font=("Segoe UI", 10, "bold"))
        a_head.pack(anchor="w", padx=12, pady=(8, 2))

        self.answer_text = ctk.CTkTextbox(
            self.a_container, fg_color="#ffffff", text_color="#0f172a",
            font=("Segoe UI", 11), corner_radius=12, wrap="word"
        )
        self.answer_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Manual Input Bar
        self.input_container = ctk.CTkFrame(self.live_screen_frame, fg_color="transparent")
        self.input_container.pack(fill="x", side="bottom", pady=(4, 2))

        self.input_entry = ctk.CTkEntry(
            self.input_container, height=36, corner_radius=18, fg_color="#ffffff",
            text_color="#0f172a", placeholder_text="Type question manually...",
            placeholder_text_color="#94a3b8", font=("Segoe UI", 11)
        )
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.input_entry.bind("<Return>", self._handle_manual_enter)

        ctk.CTkButton(
            self.input_container, text="Ask", width=70, height=36, corner_radius=18,
            fg_color="#0f172a", hover_color="#1e293b", text_color="#ffffff",
            font=("Segoe UI", 11, "bold"), command=self._handle_manual_enter
        ).pack(side="right")

    # ---------------- Logic & Helpers ----------------
    def _preset_tech_interview(self):
        self.pre_meeting_text.delete("1.0", "end")
        self.pre_meeting_text.insert(
            "1.0",
            "ROLE: Senior Software Engineer\n"
            "BACKGROUND: 6 years building microservices with Python, FastAPI, Node.js, and PostgreSQL.\n"
            "CORE STRENGTHS: System architecture, caching strategies (Redis), asynchronous queues, and database indexing.\n"
            "METRIC TO MENTION: Cut API latency by 45% using database query indexing and connection pooling.\n"
            "STYLE: Direct, confident, emphasize engineering tradeoffs and practical best practices."
        )

    def _preset_client_call(self):
        self.pre_meeting_text.delete("1.0", "end")
        self.pre_meeting_text.insert(
            "1.0",
            "MEETING TYPE: Client Discovery & Strategy Call\n"
            "CLIENT: Fintech Enterprise exploring AI integration\n"
            "GOALS: Understand their pain points, demonstrate security compliance, and propose iterative MVP delivery.\n"
            "OUR VALUE PROP: Fast time-to-market, high security, guaranteed reliability, and custom integrations.\n"
            "STYLE: Consultative, empathetic, high-level business impact over raw technical jargon."
        )

    def _on_start_meeting_clicked(self):
        self.start_meeting_btn.configure(text="Connecting...", fg_color="#334155", state="disabled")
        self.update_idletasks()

        context_data = self.pre_meeting_text.get("1.0", "end").strip()

        app_name, details = detect_meeting_software()
        self.detected_app_name = app_name
        self.detected_app_lbl.configure(text=f"Live: {app_name}")
        self.title_lbl.configure(text=f"COPILOT • {app_name.upper()}")

        self.setup_screen_frame.pack_forget()
        self.live_screen_frame.pack(fill="both", expand=True)
        self.is_meeting_active = True
        self.toggle_view_btn.configure(text="Briefing")

        self.start_meeting_btn.configure(text="Start Meeting (Connect Audio & Copilot)", fg_color="#0f172a", state="normal")

        if self.on_start_meeting:
            threading.Thread(target=self.on_start_meeting, args=(context_data, app_name), daemon=True).start()

    def refresh_software_detection(self):
        app_name, details = detect_meeting_software()
        self.detected_app_name = app_name
        self.detected_app_lbl.configure(text=f"Live: {app_name}")

    def toggle_setup_view(self):
        if self.is_meeting_active:
            self.live_screen_frame.pack_forget()
            self.setup_screen_frame.pack(fill="both", expand=True)
            self.is_meeting_active = False
            self.toggle_view_btn.configure(text="Live HUD")
        else:
            self._on_start_meeting_clicked()

    def _start_move(self, event):
        self._drag_data["x"] = event.x
        self._drag_data["y"] = event.y

    def _stop_move(self, event):
        self._drag_data["x"] = None
        self._drag_data["y"] = None

    def _do_move(self, event):
        deltax = event.x - self._drag_data["x"]
        deltay = event.y - self._drag_data["y"]
        x = self.winfo_x() + deltax
        y = self.winfo_y() + deltay
        self.geometry(f"+{x}+{y}")

    def _on_opacity_slide(self, val):
        alpha = float(val) / 100.0
        self.attributes("-alpha", alpha)

    def _on_device_changed(self, choice=None):
        name = self.device_dropdown.get()
        dev_id = self.device_map.get(name)
        if self.on_device_selected:
            self.on_device_selected(dev_id)

    def _clear_memory(self):
        self.question_text.delete("1.0", "end")
        self.question_text.insert("1.0", "(Context cleared. Ready for next question...)")
        self.answer_text.delete("1.0", "end")
        self.current_answer_text = ""
        if self.on_clear_memory:
            self.on_clear_memory()

    def toggle_compact(self):
        if not self.is_compact:
            self.q_container.pack_forget()
            self.input_container.pack_forget()
            self.geometry(f"{self.winfo_width()}x340")
            self.compact_btn.configure(text="＋")
            self.is_compact = True
        else:
            self.q_container.pack(fill="x", pady=(2, 6), before=self.a_container)
            self.input_container.pack(fill="x", side="bottom", pady=(4, 2))
            self.geometry(f"{self.winfo_width()}x680")
            self.compact_btn.configure(text="—")
            self.is_compact = False

    def set_status(self, text: str, color: str = None):
        pass

    def show_question(self, text: str):
        self.question_text.delete("1.0", "end")
        self.question_text.insert("1.0", text)
        self.answer_text.delete("1.0", "end")
        self.current_answer_text = ""

    def show_raw_question(self, raw_text: str):
        self.question_text.delete("1.0", "end")
        self.question_text.insert("1.0", f"Hearing voice:\n\"{raw_text}\"\n(Relating & deducing true question...)")
        self.answer_text.delete("1.0", "end")
        self.current_answer_text = ""

    def update_clean_question(self, clean_question: str, raw_text: str = None):
        self.question_text.delete("1.0", "end")
        txt = f"{clean_question}\n"
        if raw_text and raw_text != clean_question:
            txt += f"[Heard: \"{raw_text[:60]}...\"]"
        self.question_text.insert("1.0", txt)

    def set_answer_text(self, text: str):
        self.current_answer_text = text
        self.answer_text.delete("1.0", "end")
        self.answer_text.insert("1.0", text)

    def append_answer_chunk(self, chunk: str):
        self.current_answer_text += chunk
        self.answer_text.insert("end", chunk)
        self.answer_text.see("end")

    def finish_answer(self):
        pass

    def _handle_manual_enter(self, event=None):
        q = self.input_entry.get().strip()
        if not q:
            return
        self.input_entry.delete(0, "end")
        self.show_question(f"[Manual Question]: {q}")
        if self.on_ask_manual:
            self.on_ask_manual(q)
