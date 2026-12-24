import sys
import os
import time
import base64
import io
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import load_config, save_config, ICON_FILE, APP_NAME, ensure_dirs, DATA_DIR
from icon_gen import generate_icon

from core.accounts import AccountsManager
from core.trading_accounts import TradingAccountsManager
from core.scheduler import Scheduler
from core.controller import AccountController
from core.resource_monitor import ResourceMonitor
from core.session import SessionStore
from core.binding import BindingView
from core.bind_dialog import BindingDialog
from core.account_dialog import AccountDialog
from core.profile import ProfileEditor
from core.analytics import Analytics
from core.generator import Generator
from core.chat import Chat
from core.console import Console
from core.screen import ScreenGrid
from core.automation import TikTokAutomation
from core.video import VideoBuilder
from core.voice import VoiceManager
from core.trends import TrendParser
from core.notify import Notifier
from core.publisher import Publisher
from core.banner import BannerManager
from core.trading import TradingAutomation
from core.trading_ai import TradingAI
from core.report import ReportDialog

try:
    from core.help import HelpDialog
except Exception:
    HelpDialog = None
try:
    from core.selfcheck import SelfCheckDialog
except Exception:
    SelfCheckDialog = None

try:
    from tray import TrayApp
    HAS_TRAY = True
except Exception:
    HAS_TRAY = False


BG = "#07070d"
BG2 = "#0d0d16"
CARD = "#12121c"
CARD_HOVER = "#1a1a28"
FG = "#eceaf6"
DIM = "#8a879c"
MUTED = "#55536a"
ACCENT = "#8b5cf6"
ACCENT2 = "#6366f1"
ACCENT_HOVER = "#a78bfa"
GREEN = "#22c55e"
RED = "#ef4444"
AMBER = "#f59e0b"
BORDER = "#1e1e2e"


class VortexApp:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        ensure_dirs()

        self.console = Console()
        self.accounts = AccountsManager()
        self.trading_accounts = TradingAccountsManager()
        self.session_store = SessionStore(DATA_DIR)
        self.binding_view = BindingView(self.accounts, self.session_store)

        self.scheduler = Scheduler(self.accounts, self.log)
        self.automation = TikTokAutomation(self.log, self.notify,
                                           headless=False, data_dir=DATA_DIR)
        self.profile_editor = ProfileEditor(self.automation, self.log, DATA_DIR / "avatars")
        self.controller = AccountController(self.automation, self.accounts, self.log)
        self.chat = Chat(log_cb=self.log, config_file=DATA_DIR / "chat_config.json")
        self.generator = Generator(self.log, chat=self.chat)
        self.voice = VoiceManager(self.log, DATA_DIR / "voices")
        self.video_builder = VideoBuilder(self.log, DATA_DIR / "videos", voice=self.voice)
        self.trend_parser = TrendParser(self.log)
        self.notifier = Notifier(self.log, enabled=self.cfg["settings"].get("notifications", True))
        self.publisher = Publisher(self.automation, self.accounts,
                                   self.scheduler, self.notifier,
                                   self.log, DATA_DIR / "queue")
        self.banners = BannerManager(self.log, DATA_DIR / "banners")
        self.analytics = Analytics(self.log, DATA_DIR / "analytics", chat=self.chat)
        self.screen = ScreenGrid(40)

        self.trading_ai = TradingAI(self.log, DATA_DIR / "trading")
        self.trading = TradingAutomation(self.log, self.trading_ai,
                                         headless=False, data_dir=DATA_DIR / "trading")

        self.resource_monitor = ResourceMonitor(
            threshold=95, log_cb=self.log,
            on_high=self._on_high_load,
            on_normal=self._on_normal_load,
        )
        self.scheduler.register_publish_callback(self._on_publish_tick)

        if not ICON_FILE.exists():
            try:
                generate_icon(ICON_FILE)
            except Exception:
                pass

        self.root.title(APP_NAME)
        self.root.geometry("1380x880")
        self.root.minsize(1180, 740)
        self.root.configure(bg=BG)

        try:
            from PIL import Image, ImageTk
            img = Image.open(ICON_FILE)
            self._icon = ImageTk.PhotoImage(img)
            self.root.iconphoto(True, self._icon)
        except Exception:
            pass

        self._setup_styles()
        self._build_layout()

        if self.cfg["settings"].get("auto_vpn"):
            self.root.after(1500, self._check_vpn)

        self.tray = None
        if HAS_TRAY:
            try:
                self.tray = TrayApp(ICON_FILE, self.show_window, self.quit_app)
                self.tray.run()
            except Exception:
                self.tray = None

        self.root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)
        self.root.after(100, self._start_background)
        self.root.after(1500, self._update_chat_status)
        self._tick_scheduler()
        self._autosave_loop()
        self.root.after(300, self._screen_refresh_loop)

    # ---------- ЛОГИ ----------
    def log(self, text):
        try:
            self.console.log(text)
            self.root.after(0, self._append_console, text)
            self.root.after(0, self._append_status, text)
        except Exception:
            pass

    def notify(self, title, message):
        try:
            self.notifier.notify(title, message)
        except Exception:
            pass

    def _append_console(self, text):
        try:
            self.console_log.insert("end", text + "\n")
            self.console_log.see("end")
        except Exception:
            pass

    def _append_status(self, text):
        try:
            self.status_var.set(text)
        except Exception:
            pass

    # ---------- СТИЛИ ----------
    def _setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=CARD)
        style.configure("Side.TFrame", background=BG2)
        style.configure("TLabel", background=BG, foreground=FG, font=("Segoe UI", 10))
        style.configure("Dim.TLabel", background=BG, foreground=DIM, font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=BG, foreground="#ffffff", font=("Segoe UI", 22, "bold"))
        style.configure("H1.TLabel", background=BG, foreground="#ffffff", font=("Segoe UI", 14, "bold"))
        style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",
                        font=("Segoe UI", 10, "bold"), borderwidth=0, focuscolor=ACCENT)
        style.map("Accent.TButton", background=[("active", ACCENT_HOVER)])
        style.configure("Ghost.TButton", background=CARD, foreground=FG,
                        font=("Segoe UI", 10), borderwidth=0, focuscolor=CARD)
        style.map("Ghost.TButton", background=[("active", CARD_HOVER)])
        style.configure("Danger.TButton", background=RED, foreground="#ffffff",
                        font=("Segoe UI", 10, "bold"), borderwidth=0)
        style.map("Danger.TButton", background=[("active", "#dc2626")])
        style.configure("Treeview", background=CARD, foreground=FG, fieldbackground=CARD,
                        borderwidth=0, font=("Segoe UI", 9), rowheight=28)
        style.configure("Treeview.Heading", background=BG2, foreground=DIM,
                        font=("Segoe UI", 9, "bold"), borderwidth=0)
        style.map("Treeview", background=[("selected", ACCENT2)])
        style.configure("TEntry", fieldbackground=CARD, foreground=FG,
                        bordercolor=BORDER, insertcolor=FG, padding=8)
        style.configure("TCombobox", fieldbackground=CARD, foreground=FG,
                        bordercolor=BORDER, padding=6)

    # ---------- LAYOUT ----------
    def _build_layout(self):
        top = tk.Frame(self.root, bg=BG2, height=52)
        top.pack(fill="x", side="top")
        top.pack_propagate(False)

        tk.Label(top, text="VORTEX Studio", bg=BG2, fg="#ffffff",
                 font=("Segoe UI", 13, "bold")).pack(side="left", padx=18)
        tk.Label(top, text="·  TikTok + Trading · 24/7", bg=BG2, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left")

        right = tk.Frame(top, bg=BG2)
        right.pack(side="right", padx=12)
        ttk.Button(right, text="❓", style="Ghost.TButton", width=3,
                   command=self._open_help).pack(side="right", padx=3)
        ttk.Button(right, text="🛡", style="Ghost.TButton", width=3,
                   command=self._open_selfcheck).pack(side="right", padx=3)

        wrap = tk.Frame(self.root, bg=BG)
        wrap.pack(fill="both", expand=True)

        self.sidebar = tk.Frame(wrap, bg=BG2, width=210)
        self.sidebar.pack(fill="y", side="left")
        self.sidebar.pack_propagate(False)

        tk.Label(self.sidebar, text="РАЗДЕЛЫ", bg=BG2, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=18, pady=(18, 8))

        self.nav_buttons = {}
        self.pages = {}
        self.current_page = None

        nav_items = [
            ("accounts", "👥  Аккаунты"),
            ("generation", "🎬  Генерация"),
            ("publishing", "📤  Публикация"),
            ("analytics", "📊  Аналитика"),
            ("trading", "📈  График"),
            ("chat", "💬  Чат"),
            ("screen", "🖥  Экран"),
            ("console", "🧾  Консоль"),
            ("settings", "⚙  Настройки"),
        ]
        for key, label in nav_items:
            btn = tk.Button(self.sidebar, text=label, anchor="w",
                            bg=BG2, fg=DIM, font=("Segoe UI", 10),
                            bd=0, activebackground=CARD_HOVER, activeforeground=FG,
                            cursor="hand2", padx=18, pady=10,
                            command=lambda k=key: self._show_page(k))
            btn.pack(fill="x")
            self.nav_buttons[key] = btn

        self.content = tk.Frame(wrap, bg=BG)
        self.content.pack(fill="both", expand=True, side="left")

        self._build_accounts_page()
        self._build_generation_page()
        self._build_publishing_page()
        self._build_analytics_page()
        self._build_trading_page()
        self._build_chat_page()
        self._build_settings_page()
        self._build_console_page()
        self._build_screen_page()

        self._show_page("accounts")
        self._build_action_bar()

    def _build_action_bar(self):
        bar = tk.Frame(self.root, bg=BG2, height=56)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        left = tk.Frame(bar, bg=BG2)
        left.pack(side="left", padx=12, pady=8)

        ttk.Button(left, text="▶  Старт", style="Accent.TButton",
                   command=self._on_start).pack(side="left", padx=3)
        ttk.Button(left, text="■  Стоп", style="Ghost.TButton",
                   command=self._on_stop).pack(side="left", padx=3)
        ttk.Button(left, text="⟳  Перезапуск", style="Ghost.TButton",
                   command=self._on_restart).pack(side="left", padx=3)
        ttk.Button(left, text="🌙  Тишина", style="Ghost.TButton",
                   command=self._on_silence).pack(side="left", padx=3)
        ttk.Button(left, text="📊  Отчёт", style="Ghost.TButton",
                   command=self._open_report).pack(side="left", padx=3)
        ttk.Button(left, text="🔗  Привязка", style="Ghost.TButton",
                   command=self._open_binding).pack(side="left", padx=3)

        right = tk.Frame(bar, bg=BG2)
        right.pack(side="right", padx=12, pady=8)
        ttk.Button(right, text="Админ", style="Ghost.TButton",
                   command=self._admin_login).pack(side="right", padx=3)

        self.status_var = tk.StringVar(value="Готово к работе")
        tk.Label(bar, textvariable=self.status_var, bg=BG2, fg=DIM,
                 font=("Segoe UI", 9)).pack(side="right", padx=12)

    # ---------- СТРАНИЦЫ ----------
    def _page_frame(self, key):
        f = tk.Frame(self.content, bg=BG)
        self.pages[key] = f
        return f

    def _show_page(self, key):
        for k, f in self.pages.items():
            if k == key:
                f.pack(fill="both", expand=True, padx=24, pady=20)
            else:
                f.pack_forget()
        for k, b in self.nav_buttons.items():
            b.configure(bg=CARD if k == key else BG2, fg=FG if k == key else DIM)
        self.current_page = key

    # ---------- АККАУНТЫ ----------
    def _build_accounts_page(self):
        f = self._page_frame("accounts")
        tk.Label(f, text="Аккаунты TikTok", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Добавляй аккаунты, ставь темы и баннеры, запускай прогрев.",
                 bg=BG, fg=DIM, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 16))

        top = tk.Frame(f, bg=BG)
        top.pack(fill="x", pady=(0, 12))
        ttk.Button(top, text="+ Добавить аккаунт", style="Accent.TButton",
                   command=self._open_account_dialog).pack(side="left")
        ttk.Button(top, text="🖼 Баннер", style="Ghost.TButton",
                   command=self._set_banner_dialog).pack(side="left", padx=6)
        ttk.Button(top, text="👤 Профиль", style="Ghost.TButton",
                   command=self._edit_profile_dialog).pack(side="left", padx=6)
        ttk.Button(top, text="Удалить", style="Ghost.TButton",
                   command=self._delete_account_dialog).pack(side="left", padx=6)

        cols = ("username", "topic", "status", "interval", "best_time", "banner")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=14)
        for c, t in zip(cols, ["Аккаунт", "Тема", "Статус", "Интервал", "Лучшее время", "Баннер"]):
            tree.heading(c, text=t)
            tree.column(c, width=200 if c == "topic" else 140, anchor="w")
        tree.pack(fill="both", expand=True, pady=8)
        tree.bind("<Double-1>", lambda e: self._open_binding())
        self.accounts_tree = tree
        self._refresh_accounts()

    def _refresh_accounts(self):
        try:
            for row in self.accounts_tree.get_children():
                self.accounts_tree.delete(row)
            for acc in self.accounts.list():
                self.accounts_tree.insert("", "end", values=(
                    acc.get("username", "—"), acc.get("topic", "—"),
                    acc.get("status", "—"), f"{acc.get('interval', 3)}/день",
                    acc.get("best_time", "авто"),
                    "✓" if acc.get("banner") else "—",
                ))
        except Exception:
            pass

    # ---------- ГЕНЕРАЦИЯ ----------
    def _build_generation_page(self):
        f = self._page_frame("generation")
        tk.Label(f, text="Генерация видео", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Парсер трендов + LLM-сценарий + SAPI/XTTS озвучка + moviepy монтаж.",
                 bg=BG, fg=DIM, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 16))

        row = tk.Frame(f, bg=BG)
        row.pack(fill="x")
        tk.Label(row, text="Тема:", bg=BG, fg=FG, font=("Segoe UI", 10)).pack(side="left")
        self.topic_entry = ttk.Entry(row, width=60)
        self.topic_entry.pack(side="left", padx=8, fill="x", expand=True)
        self.var_quality_4k = tk.BooleanVar(value=False)
        tk.Checkbutton(row, text="4K", variable=self.var_quality_4k,
                       bg=BG, fg=FG, selectcolor=CARD,
                       activebackground=BG, activeforeground=FG).pack(side="left", padx=6)
        ttk.Button(row, text="Сгенерировать", style="Accent.TButton",
                   command=self._generate_video).pack(side="left")

        self.gen_log = tk.Text(f, bg=CARD, fg=FG, bd=0,
                               insertbackground=ACCENT, height=20, wrap="word",
                               font=("Consolas", 9), padx=12, pady=10)
        self.gen_log.pack(fill="both", expand=True, pady=(12, 0))

    # ---------- ПУБЛИКАЦИЯ ----------
    def _build_publishing_page(self):
        f = self._page_frame("publishing")
        tk.Label(f, text="Публикация и расписание", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Окна: 9:00 · 12:00 · 15:00 · 18:00 · 21:00. Ночью пауза 23:00–03:00.",
                 bg=BG, fg=DIM, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 16))
        self.publishing_list = tk.Frame(f, bg=BG)
        self.publishing_list.pack(fill="both", expand=True)
        self._refresh_publishing()

    def _refresh_publishing(self):
        try:
            for w in self.publishing_list.winfo_children():
                w.destroy()
            for acc in self.accounts.list():
                row = tk.Frame(self.publishing_list, bg=CARD)
                row.pack(fill="x", pady=4)
                tk.Label(row, text=f"@{acc.get('username','—')}", bg=CARD, fg=FG,
                         font=("Segoe UI", 10, "bold")).pack(side="left", padx=12, pady=10)
                tk.Label(row, text=f"{acc.get('interval', 3)} видео/день", bg=CARD, fg=DIM,
                         font=("Segoe UI", 9)).pack(side="right", padx=12)
        except Exception:
            pass

    # ---------- АНАЛИТИКА ----------
    def _build_analytics_page(self):
        f = self._page_frame("analytics")
        tk.Label(f, text="Аналитика", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Просмотры · лайки · комментарии · репосты",
                 bg=BG, fg=DIM, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 16))

        cols = ("video", "views", "likes", "comments", "reposts")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=14)
        for c, t in zip(cols, ["Видео", "Просмотры", "Лайки", "Комментарии", "Репосты"]):
            tree.heading(c, text=t)
            tree.column(c, width=180, anchor="w")
        tree.pack(fill="both", expand=True)
        self.analytics_tree = tree
        self.recommend_label = tk.Label(f, text="", bg=BG, fg=DIM,
                                        font=("Segoe UI", 9), wraplength=1000, justify="left")
        self.recommend_label.pack(anchor="w", pady=(10, 0))
        self._refresh_analytics()

    def _refresh_analytics(self):
        try:
            for row in self.analytics_tree.get_children():
                self.analytics_tree.delete(row)
            for v in self.analytics.list():
                self.analytics_tree.insert("", "end", values=(
                    v.get("video", "—"), v.get("views", 0),
                    v.get("likes", 0), v.get("comments", 0), v.get("reposts", 0),
                ))
            self.recommend_label.config(text="  ".join(self.analytics.recommendations()))
        except Exception:
            pass

    # ---------- ГРАФИК ----------
    def _build_trading_page(self):
        f = self._page_frame("trading")
        tk.Label(f, text="График — ИИ-трейдер", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Приоритет USD/JPY OTC. Демо и реальный счёт. Чтение цены с экрана.",
                 bg=BG, fg=DIM, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 16))

        top = tk.Frame(f, bg=BG)
        top.pack(fill="x", pady=(0, 8))
        ttk.Button(top, text="+ Добавить брокера", style="Accent.TButton",
                   command=self._open_trading_dialog).pack(side="left")
        ttk.Button(top, text="▶ Учить ИИ", style="Ghost.TButton",
                   command=self._start_trading_learning).pack(side="left", padx=6)
        ttk.Button(top, text="■ Стоп", style="Ghost.TButton",
                   command=self._stop_trading).pack(side="left", padx=6)
        ttk.Button(top, text="Экран", style="Ghost.TButton",
                   command=self._open_trading_screen).pack(side="left", padx=6)
        ttk.Button(top, text="Удалить", style="Ghost.TButton",
                   command=self._delete_trading_dialog).pack(side="left", padx=6)

        cols = ("name", "broker_url", "mode", "withdraw", "status", "errors")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=10)
        for c, t in zip(cols, ["Название", "Брокер", "Режим", "Вывод", "Статус", "Ошибок"]):
            tree.heading(c, text=t)
            tree.column(c, width=180, anchor="w")
        tree.pack(fill="both", expand=True, pady=8)
        self.trading_tree = tree
        self._refresh_trading()

        tk.Label(f, text="Лог:", bg=BG, fg=DIM, font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 4))
        self.trading_log = tk.Text(f, bg=CARD, fg=FG, bd=0, height=10, wrap="word",
                                   font=("Consolas", 9), padx=12, pady=10)
        self.trading_log.pack(fill="both", expand=True)

    def _refresh_trading(self):
        try:
            for row in self.trading_tree.get_children():
                self.trading_tree.delete(row)
            for acc in self.trading_accounts.list():
                self.trading_tree.insert("", "end", values=(
                    acc.get("name", "—"), acc.get("broker_url", "—"),
                    acc.get("mode", "demo"), acc.get("withdraw_amount", 0),
                    acc.get("status", "—"), len(acc.get("errors", [])),
                ))
        except Exception:
            pass

    # ---------- ЧАТ ----------
    def _build_chat_page(self):
        f = self._page_frame("chat")
        tk.Label(f, text="Чат с ИИ", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Напиши — ИИ ответит.", bg=BG, fg=DIM,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 4))
        self.chat_status_label = tk.Label(f, text="", bg=BG, fg=MUTED,
                                          font=("Segoe UI", 8))
        self.chat_status_label.pack(anchor="w", pady=(0, 16))

        self.chat_log = tk.Text(f, bg=CARD, fg=FG, bd=0, height=16, wrap="word",
                                font=("Consolas", 9), padx=12, pady=10)
        self.chat_log.pack(fill="both", expand=True)

        row = tk.Frame(f, bg=BG)
        row.pack(fill="x", pady=(8, 0))
        self.chat_entry = ttk.Entry(row)
        self.chat_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.chat_entry.bind("<Return>", lambda e: self._send_chat())
        ttk.Button(row, text="Отправить", style="Accent.TButton",
                   command=self._send_chat).pack(side="left")

    def _update_chat_status(self):
        try:
            if hasattr(self, "chat_status_label"):
                self.chat_status_label.config(text=self.chat.status())
        except Exception:
            pass

    def _send_chat(self):
        text = self.chat_entry.get().strip()
        if not text:
            return
        self.chat_log.insert("end", f"\nВы: {text}\n")
        self.chat_log.see("end")
        self.chat_entry.delete(0, "end")

        def worker():
            reply = self.chat.send(text)
            self.root.after(0, lambda: (
                self.chat_log.insert("end", f"VORTEX: {reply}\n"),
                self.chat_log.see("end"),
            ))

        threading.Thread(target=worker, daemon=True).start()

    # ---------- НАСТРОЙКИ ----------
    def _build_settings_page(self):
        f = self._page_frame("settings")
        tk.Label(f, text="Настройки", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(0, 12))

        s = self.cfg["settings"]
        self.var_auto_vpn = tk.BooleanVar(value=s.get("auto_vpn", True))
        self.var_notify = tk.BooleanVar(value=s.get("notifications", True))
        tk.Checkbutton(f, text="Автозапуск VPN, если выключен", variable=self.var_auto_vpn,
                       bg=BG, fg=FG, selectcolor=CARD, activebackground=BG,
                       activeforeground=FG, font=("Segoe UI", 10)).pack(anchor="w", pady=4)
        tk.Checkbutton(f, text="Уведомления", variable=self.var_notify,
                       bg=BG, fg=FG, selectcolor=CARD, activebackground=BG,
                       activeforeground=FG, font=("Segoe UI", 10)).pack(anchor="w", pady=4)

        for line in [
            "Пауза: 23:00–03:00 · Тишина: 20 мин",
            "Лимит: 100 TikTok · 30 График",
            "Порог ресурсов: 95% · Автосохранение: 10 мин",
            "Прогрев: 24 часа на аккаунт",
        ]:
            tk.Label(f, text=line, bg=BG, fg=DIM, font=("Segoe UI", 9)).pack(anchor="w", pady=2)

        ttk.Button(f, text="Сохранить", style="Accent.TButton",
                   command=self._save_settings).pack(anchor="w", pady=16)

    def _save_settings(self):
        self.cfg["settings"]["auto_vpn"] = bool(self.var_auto_vpn.get())
        self.cfg["settings"]["notifications"] = bool(self.var_notify.get())
        save_config(self.cfg)
        messagebox.showinfo(APP_NAME, "Настройки сохранены.")

    # ---------- КОНСОЛЬ ----------
    def _build_console_page(self):
        f = self._page_frame("console")
        tk.Label(f, text="Консоль", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Логи работы и ошибок.", bg=BG, fg=DIM,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 16))
        self.console_log = tk.Text(f, bg=CARD, fg=FG, bd=0, height=20, wrap="word",
                                   font=("Consolas", 9), padx=12, pady=10)
        self.console_log.pack(fill="both", expand=True)

    # ---------- ЭКРАН ----------
    def _build_screen_page(self):
        f = self._page_frame("screen")
        tk.Label(f, text="Экран активности", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Сетка до 40 окон. Живая трансляция через CDP. Клик — на весь экран.",
                 bg=BG, fg=DIM, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 16))
        self.screen_grid = tk.Frame(f, bg=BG)
        self.screen_grid.pack(fill="both", expand=True)
        self.screen_windows = []

    def _screen_refresh_loop(self):
        try:
            accs = self.accounts.list()
            for a in accs:
                u = a.get("username")
                if u and u not in self.automation._cdp:
                    threading.Thread(target=self.automation.start_screencast,
                                     args=(u,), daemon=True).start()

            from PIL import Image, ImageTk

            if len(self.screen_windows) == len(accs) and self.screen_windows:
                for i, a in enumerate(accs):
                    u = a.get("username")
                    if not u: continue
                    frame_b64 = self.automation.get_frame(u)
                    lbl = self.screen_windows[i].get("img_label")
                    if frame_b64 and lbl is not None:
                        try:
                            im = Image.open(io.BytesIO(base64.b64decode(frame_b64)))
                            im.thumbnail((280, 190))
                            photo = ImageTk.PhotoImage(im)
                            lbl.configure(image=photo, text="")
                            lbl.image = photo
                        except Exception:
                            pass
                self._reschedule_screen()
                return

            for w in self.screen_windows:
                try: w["frame"].destroy()
                except Exception: pass
            self.screen_windows = []

            for i in range(40):
                box = tk.Frame(self.screen_grid, bg=CARD, bd=0,
                               highlightbackground=BORDER, highlightthickness=1,
                               cursor="hand2")
                box.grid(row=i // 8, column=i % 8, padx=4, pady=4, sticky="nsew")

                img_label = None
                if i < len(accs):
                    a = accs[i]
                    u = a.get("username", "—")
                    frame_b64 = self.automation.get_frame(u)
                    if frame_b64:
                        try:
                            im = Image.open(io.BytesIO(base64.b64decode(frame_b64)))
                            im.thumbnail((280, 190))
                            photo = ImageTk.PhotoImage(im)
                            img_label = tk.Label(box, image=photo, bg=CARD)
                            img_label.image = photo
                            img_label.pack(expand=True, fill="both")
                        except Exception:
                            img_label = None
                    if img_label is None:
                        img_label = tk.Label(box, text="", bg=CARD)
                        img_label.pack(expand=True, fill="both")
                else:
                    img_label = tk.Label(box, text="", bg=CARD)
                    img_label.pack(expand=True, fill="both")

                for w in box.winfo_children():
                    w.bind("<Button-1>", lambda e, idx=i: self._open_screen_full(idx))
                box.bind("<Button-1>", lambda e, idx=i: self._open_screen_full(idx))
                self.screen_windows.append({"frame": box, "img_label": img_label})

            for r in range(5):
                self.screen_grid.rowconfigure(r, weight=1)
            for c in range(8):
                self.screen_grid.columnconfigure(c, weight=1)
        except Exception as e:
            self.log(f"[Screen] Ошибка: {e}")
        self._reschedule_screen()

    def _reschedule_screen(self):
        try:
            self.root.after(300, self._screen_refresh_loop)
        except Exception:
            pass

    def _open_screen_full(self, index):
        win = tk.Toplevel(self.root)
        win.title(f"Экран #{index+1}")
        win.attributes("-fullscreen", True)
        win.configure(bg="#000000")

        accs = self.accounts.list()
        acc = accs[index] if index < len(accs) else None
        username = acc.get("username") if acc else None

        img_label = tk.Label(win, bg="#000000")
        img_label.pack(fill="both", expand=True)
        info = tk.Label(win, text="", bg="#000000", fg=FG, font=("Segoe UI", 10))
        info.pack(side="bottom", pady=6)

        from PIL import Image, ImageTk
        stop_flag = {"run": True}

        def refresh():
            if not stop_flag["run"] or username is None:
                return
            frame_b64 = self.automation.get_frame(username)
            if frame_b64:
                try:
                    im = Image.open(io.BytesIO(base64.b64decode(frame_b64)))
                    w_win = win.winfo_width()
                    h_win = win.winfo_height()
                    if w_win > 10 and h_win > 10:
                        scale = min(w_win / im.width, h_win / im.height)
                        im = im.resize((max(1, int(im.width * scale)),
                                        max(1, int(im.height * scale))))
                    photo = ImageTk.PhotoImage(im)
                    img_label.configure(image=photo)
                    img_label.image = photo
                except Exception:
                    pass
            try:
                win.after(150, refresh)
            except Exception:
                pass

        if acc:
            info.configure(text=f"@{acc.get('username','—')} · {acc.get('topic','—')} · {acc.get('status','—')}")
        else:
            info.configure(text=f"Окно #{index+1}")

        refresh()

        def close(_e=None):
            stop_flag["run"] = False
            win.destroy()

        win.bind("<Escape>", close)
        ttk.Button(win, text="Закрыть (Esc)", style="Accent.TButton",
                   command=close).place(relx=0.5, rely=0.97, anchor="s")

    # ---------- ДЕЙСТВИЯ ----------
    def _admin_login(self):
        code = self.cfg.get("admin_code") or "6767"
        ans = messagebox.askstring(APP_NAME, "Введите код администратора:")
        if ans and ans.strip() == str(code):
            self.cfg["registered"] = True
            save_config(self.cfg)
            messagebox.showinfo(APP_NAME, "Добро пожаловать, администратор.")
            self.log("[Admin] Вход выполнен")
        else:
            messagebox.showerror(APP_NAME, "Неверный код.")

    def _check_vpn(self):
        try:
            ok = False
            try:
                from vpn_hook import ensure_vpn
                ok = ensure_vpn(self.cfg["settings"].get("vpn_app", "Hiddify"))
            except Exception:
                ok = False
            self.log("[VPN] активен" if ok else "[VPN] не активен")
        except Exception as e:
            self.log(f"[VPN] Ошибка: {e}")

    def _on_start(self):
        if not self.automation.start():
            messagebox.showerror(APP_NAME, "Playwright не установлен.")
            return
        self.controller.start_all()
        self.scheduler.start()
        for acc in self.accounts.list():
            u = acc.get("username")
            if u:
                self.session_store.touch(u)
                self.screen.add(u)
        self.log("[UI] Старт всех ботов (по очереди)")
        self.status_var.set("Работает")

    def _on_stop(self):
        self.controller.stop_all()
        self.scheduler.stop()
        self.log("[UI] Стоп всех ботов (по очереди)")
        self.status_var.set("Остановлено")

    def _on_restart(self):
        self.controller.restart_all()
        self.log("[UI] Перезапуск страниц (по очереди)")

    def _on_silence(self):
        self.controller.start_silence()
        self.log("[UI] Режим тишины 20 минут")

    def _open_report(self):
        try:
            ReportDialog(self.root, self.analytics, self.log)
        except Exception as e:
            self.log(f"[Report] Ошибка: {e}")

    def _open_binding(self):
        try:
            BindingDialog(self.root, self.binding_view, self.log)
        except Exception as e:
            self.log(f"[Binding] Ошибка: {e}")

    def _open_help(self):
        if not HelpDialog:
            messagebox.showinfo(APP_NAME, "help.py не найден.")
            return
        try:
            HelpDialog(self.root)
        except Exception as e:
            self.log(f"[Help] Ошибка: {e}")

    def _open_selfcheck(self):
        if not SelfCheckDialog:
            messagebox.showinfo(APP_NAME, "selfcheck.py не найден.")
            return
        try:
            SelfCheckDialog(self.root, self.log)
        except Exception as e:
            self.log(f"[Selfcheck] Ошибка: {e}")

    def _open_account_dialog(self):
        AccountDialog(self.root, self.accounts, self.profile_editor,
                      self.log, on_saved=self._on_account_saved)

    def _on_account_saved(self, username):
        self._refresh_accounts()
        self._refresh_publishing()
        self.session_store.start(username)
        self.screen.add(username)
        acc = self.accounts.get(username)
        if acc and (acc.get("nickname") or acc.get("bio") or acc.get("avatar")):
            def apply():
                try:
                    ok = self.profile_editor.apply_profile(
                        username, nickname=acc.get("nickname"),
                        bio=acc.get("bio"), avatar_path=acc.get("avatar"))
                    if ok:
                        self.accounts.set_profile_applied(username, True)
                        self.log(f"[Аккаунт] {username} — профиль применён")
                except Exception as e:
                    self.log(f"[Аккаунт] Ошибка применения профиля: {e}")
            threading.Thread(target=apply, daemon=True).start()
        self.log(f"[Аккаунт] {username} — добавлен, прогрев 24ч")

    def _delete_account_dialog(self):
        sel = self.accounts_tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, "Выбери аккаунт.")
            return
        values = self.accounts_tree.item(sel[0], "values")
        username = values[0] if values else None
        if not username:
            return
        if messagebox.askyesno(APP_NAME, f"Удалить аккаунт {username}?"):
            self.accounts.remove(username)
            self.screen.remove(username)
            self._refresh_accounts()
            self._refresh_publishing()

    def _set_banner_dialog(self):
        sel = self.accounts_tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, "Выбери аккаунт.")
            return
        values = self.accounts_tree.item(sel[0], "values")
        username = values[0] if values else None
        if not username:
            return
        path = filedialog.askopenfilename(
            title="Выбери баннер",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp"), ("All", "*.*")])
        if not path:
            return
        saved = self.banners.set_banner(username, path)
        if saved:
            self.accounts.set_banner(username, saved)
            self._refresh_accounts()
            self.log(f"[Баннер] {username} — установлен")
            messagebox.showinfo(APP_NAME, "Баннер установлен.")

    def _edit_profile_dialog(self):
        sel = self.accounts_tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, "Выбери аккаунт.")
            return
        values = self.accounts_tree.item(sel[0], "values")
        username = values[0] if values else None
        if not username:
            return
        acc = self.accounts.get(username)
        if not acc:
            return
        win = tk.Toplevel(self.root)
        win.title(f"Профиль @{username}")
        win.geometry("520x460")
        win.configure(bg=BG)
        tk.Label(win, text=f"Редактирование @{username}", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=20, pady=(16, 10))
        tk.Label(win, text="Ник:", bg=BG, fg=FG, font=("Segoe UI", 10)).pack(anchor="w", padx=20)
        e_nick = ttk.Entry(win, width=46)
        e_nick.insert(0, acc.get("nickname", ""))
        e_nick.pack(padx=20, pady=4)
        tk.Label(win, text="Описание:", bg=BG, fg=FG, font=("Segoe UI", 10)).pack(anchor="w", padx=20, pady=(8, 0))
        e_bio = ttk.Entry(win, width=46)
        e_bio.insert(0, acc.get("bio", ""))
        e_bio.pack(padx=20, pady=4)
        tk.Label(win, text="Аватарка (.png):", bg=BG, fg=FG, font=("Segoe UI", 10)).pack(anchor="w", padx=20, pady=(8, 0))
        avatar_var = tk.StringVar(value=acc.get("avatar", ""))
        row = tk.Frame(win, bg=BG)
        row.pack(anchor="w", padx=20, pady=4)
        tk.Label(row, textvariable=avatar_var, bg=BG, fg=DIM, font=("Segoe UI", 9)).pack(side="left", padx=(0, 8))

        def pick():
            p = filedialog.askopenfilename(filetypes=[("PNG", "*.png")])
            if p:
                avatar_var.set(p)

        ttk.Button(row, text="Выбрать", style="Ghost.TButton", command=pick).pack(side="left")
        var_apply_now = tk.BooleanVar(value=True)
        tk.Checkbutton(win, text="Применить в TikTok прямо сейчас", variable=var_apply_now,
                       bg=BG, fg=FG, selectcolor=CARD, activebackground=BG,
                       activeforeground=FG, font=("Segoe UI", 9)).pack(anchor="w", padx=20, pady=(10, 6))

        def save():
            nick = e_nick.get().strip() or username
            bio = e_bio.get().strip()
            av = avatar_var.get()
            self.accounts.update(username, nickname=nick, bio=bio, avatar=av)
            self._refresh_accounts()
            if var_apply_now.get():
                def apply():
                    try:
                        ok = self.profile_editor.apply_profile(
                            username, nickname=nick, bio=bio, avatar_path=av or None)
                        if ok:
                            self.accounts.set_profile_applied(username, True)
                            self.log(f"[Профиль] {username} — применён в TikTok")
                    except Exception as e:
                        self.log(f"[Профиль] Ошибка применения: {e}")
                threading.Thread(target=apply, daemon=True).start()
            win.destroy()
            self.log(f"[Профиль] {username} — сохранён")

        ttk.Button(win, text="Сохранить", style="Accent.TButton", command=save).pack(pady=14)

    def _open_trading_dialog(self):
        win = tk.Toplevel(self.root)
        win.title("Добавить брокера")
        win.geometry("540x680")
        win.configure(bg=BG)
        tk.Label(win, text="Брокер", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=20, pady=(16, 8))

        def field(label, default=""):
            tk.Label(win, text=label, bg=BG, fg=FG, font=("Segoe UI", 10)).pack(anchor="w", padx=20, pady=(8, 2))
            e = ttk.Entry(win, width=50)
            if default:
                e.insert(0, default)
            e.pack(anchor="w", padx=20, pady=4)
            return e

        e_name = field("Название:")
        e_url = field("Ссылка на брокера:", "https://binodex.io/trade/features")
        e_mail = field("Почта:")
        e_pass = field("Пароль:")
        e_sum = field("Сумма вывода:")
        e_wallet = field("Кошелёк:")

        tk.Label(win, text="Режим:", bg=BG, fg=FG, font=("Segoe UI", 10)).pack(anchor="w", padx=20, pady=(8, 2))
        mode_var = tk.StringVar(value="demo")
        mode_row = tk.Frame(win, bg=BG)
        mode_row.pack(anchor="w", padx=20, pady=4)
        tk.Radiobutton(mode_row, text="Демо", variable=mode_var, value="demo",
                       bg=BG, fg=FG, selectcolor=CARD, activebackground=BG,
                       activeforeground=FG).pack(side="left")
        tk.Radiobutton(mode_row, text="Реальный", variable=mode_var, value="real",
                       bg=BG, fg=FG, selectcolor=CARD, activebackground=BG,
                       activeforeground=FG).pack(side="left", padx=10)

        def save():
            name = e_name.get().strip()
            if not name or not e_url.get().strip():
                messagebox.showerror(APP_NAME, "Введи название и ссылку.")
                return
            try:
                withdraw = float(e_sum.get() or 0)
            except Exception:
                withdraw = 0
            acc = self.trading_accounts.add(
                name=name, broker_url=e_url.get().strip(),
                email=e_mail.get().strip(), password=e_pass.get().strip(),
                withdraw_amount=withdraw, wallet=e_wallet.get().strip(),
                mode=mode_var.get(),
            )
            if not acc:
                messagebox.showwarning(APP_NAME, "Лимит 30 аккаунтов графика.")
                return
            self._refresh_trading()
            win.destroy()
            self.log(f"[График] Добавлен {name} (mode={mode_var.get()})")

        ttk.Button(win, text="Сохранить", style="Accent.TButton", command=save).pack(pady=16)

    def _delete_trading_dialog(self):
        sel = self.trading_tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, "Выбери запись.")
            return
        values = self.trading_tree.item(sel[0], "values")
        name = values[0] if values else None
        if not name:
            return
        if messagebox.askyesno(APP_NAME, f"Удалить {name}?"):
            self.trading_accounts.remove(name)
            self._refresh_trading()

    def _start_trading_learning(self):
        accs = self.trading_accounts.list()
        if not accs:
            messagebox.showinfo(APP_NAME, "Сначала добавь брокера.")
            return
        self.trading_log.insert("end", "[Trading] Запуск обучения ИИ...\n")

        def worker():
            for acc in accs:
                name = acc.get("name")
                url = acc.get("broker_url")
                mode = acc.get("mode", "demo")
                self._tlog(f"[Trading] {name} — открываю {url} (mode={mode})")
                try:
                    if self.trading.start():
                        self.trading.open_account(name, url, acc.get("email"),
                                                  acc.get("password"), mode=mode)
                        if mode == "demo":
                            self.trading.replenish_demo(name, 20000)
                except Exception as e:
                    self._tlog(f"[Trading] Ошибка {name}: {e}")
                    self.trading_ai.remember_error(f"{name}: {e}")
            for step in range(120):
                for acc in accs:
                    res = self.trading.tick(acc.get("name"))
                    if res:
                        self._tlog(
                            f"[Trading] {acc.get('name')} — {res.get('pair','—')} · "
                            f"{res['strategy']} → {'профит' if res['success'] else 'убыток'} {res['profit']}"
                        )
                time.sleep(20)

        threading.Thread(target=worker, daemon=True).start()

    def _tlog(self, text):
        try:
            self.root.after(0, lambda: (
                self.trading_log.insert("end", text + "\n"),
                self.trading_log.see("end"),
            ))
        except Exception:
            pass

    def _stop_trading(self):
        try:
            self.trading.stop()
            self._tlog("[Trading] Остановлено")
        except Exception:
            pass

    def _open_trading_screen(self):
        win = tk.Toplevel(self.root)
        win.title("Экран торговли")
        win.geometry("1000x700")
        win.configure(bg=BG)
        tk.Label(win, text="Экран торговли", bg=BG, fg="#ffffff",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=20, pady=(16, 8))
        txt = tk.Text(win, bg=CARD, fg=FG, bd=0, wrap="word",
                      font=("Consolas", 9), padx=12, pady=10)
        txt.pack(fill="both", expand=True, padx=20, pady=8)
        accs = self.trading_accounts.list()
        if not accs:
            txt.insert("1.0", "Нет брокеров.")
        else:
            lines = [f"• {a.get('name')} — {a.get('broker_url')} | mode={a.get('mode','demo')} | статус={a.get('status')}" for a in accs]
            lines.append("")
            lines.append(f"Ошибок: {len(self.trading_ai.errors)}")
            lines.append(f"Результатов: {len(self.trading_ai.results)}")
            txt.insert("1.0", "\n".join(lines))
        txt.config(state="disabled")

    def _generate_video(self):
        topic = self.topic_entry.get().strip()
        if not topic:
            messagebox.showwarning(APP_NAME, "Введи тему.")
            return
        quality = "4k" if self.var_quality_4k.get() else "fhd"
        self.gen_log.insert("end", f"\n[Генерация] Тема: {topic} · {quality}\n")
        self.gen_log.see("end")

        def progress(p):
            self.root.after(0, lambda: (
                self.gen_log.insert("end", f"[Анализ] {p}%\n"),
                self.gen_log.see("end"),
            ))

        def run():
            info = None
            try:
                self.trend_parser.start(headless=True)
                info = self.generator.analyze_topic(topic, progress_cb=progress,
                                                    trend_parser=self.trend_parser)
                self.trend_parser.stop()
            except Exception as e:
                self.root.after(0, lambda: self.gen_log.insert("end", f"[Анализ] Ошибка: {e}\n"))
                try: self.trend_parser.stop()
                except Exception: pass
                info = self.generator.analyze_topic(topic, progress_cb=progress)

            hashtags = self.generator.smart_hashtags(topic, info)
            plan = self.generator.build_video_plan(
                topic, (info or {}).get("best_duration", 15) or 15, hashtags=hashtags)
            self.root.after(0, lambda: self.gen_log.insert(
                "end", f"[План] {plan['duration']}с, хэштеги: {' '.join(plan['hashtags'][:5])}\n"))

            accs = self.accounts.list()
            banner = accs[0].get("banner") if accs else None
            video_path = self.video_builder.build(topic, plan, banner_path=banner, quality=quality)
            if video_path:
                caption = f"{topic} " + " ".join(plan.get("hashtags", [])[:5])
                if accs:
                    self.publisher.enqueue(accs[0]["username"], video_path, caption, banner)
                self.root.after(0, lambda: (
                    self.gen_log.insert("end", f"[Готово] Видео: {video_path}\n"),
                    self.gen_log.see("end"),
                ))
                self.log(f"[Видео] Создано: {video_path}")
            else:
                self.root.after(0, lambda: (
                    self.gen_log.insert("end", "[Ошибка] Видео не собрано\n"),
                    self.gen_log.see("end"),
                ))

        threading.Thread(target=run, daemon=True).start()

    # ---------- СЛУЖЕБНЫЕ ----------
    def _on_publish_tick(self, when):
        self.log(f"[Публикация] Тик в {when.strftime('%H:%M')}")
        try:
            threading.Thread(target=self.publisher.process_tick,
                             args=(DATA_DIR,), daemon=True).start()
        except Exception as e:
            self.log(f"[Публикация] Ошибка: {e}")

    def _on_high_load(self):
        self.log("[Resource] Высокая нагрузка — снижаю активность")
        try: self.controller.stop_all()
        except Exception: pass

    def _on_normal_load(self):
        self.log("[Resource] Норма — возвращаю активность")
        try: self.controller.start_all()
        except Exception: pass

    def _start_background(self):
        self.log("[Система] VORTEX Studio запущен.")
        try: self.resource_monitor.start()
        except Exception: pass
        try: self.chat._ensure_provider()
        except Exception: pass

    def _tick_scheduler(self):
        try: self.scheduler.tick()
        except Exception: pass
        try: self.controller.check_night_pause()
        except Exception: pass
        try: self.root.after(60000, self._tick_scheduler)
        except Exception: pass

    def _autosave_loop(self):
        try: save_config(self.cfg)
        except Exception: pass
        try: self.root.after(600000, self._autosave_loop)
        except Exception: pass

    def show_window(self):
        try:
            self.root.deiconify()
            self.root.lift()
        except Exception: pass

    def hide_to_tray(self):
        try: self.root.withdraw()
        except Exception: pass

    def quit_app(self):
        try: save_config(self.cfg)
        except Exception: pass
        try: self.automation.stop()
        except Exception: pass
        try: self.trading.stop()
        except Exception: pass
        try: self.resource_monitor.stop()
        except Exception: pass
        try: self.root.destroy()
        except Exception: pass


def main():
    root = tk.Tk()
    app = VortexApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
