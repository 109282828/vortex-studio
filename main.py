import sys
import os
import time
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


class VortexApp:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        ensure_dirs()

        # --- модули ---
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
        self.generator = Generator(self.log)
        self.video_builder = VideoBuilder(self.log, DATA_DIR / "videos")
        self.trend_parser = TrendParser(self.log)
        self.notifier = Notifier(self.log, enabled=self.cfg["settings"].get("notifications", True))
        self.publisher = Publisher(self.automation, self.accounts,
                                   self.scheduler, self.notifier,
                                   self.log, DATA_DIR / "queue")
        self.banners = BannerManager(self.log, DATA_DIR / "banners")
        self.analytics = Analytics(self.log, DATA_DIR / "analytics")
        self.chat = Chat()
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
        self.root.geometry("1340x860")
        self.root.minsize(1100, 700)
        self.root.configure(bg="#0a0a10")

        try:
            from PIL import Image, ImageTk
            img = Image.open(ICON_FILE)
            self._icon = ImageTk.PhotoImage(img)
            self.root.iconphoto(True, self._icon)
        except Exception:
            pass

        self._setup_styles()
        self._build_header()
        self._build_tabs()

        if self.cfg["settings"].get("auto_vpn"):
            self.root.after(1200, self._check_vpn)

        self.tray = None
        if HAS_TRAY:
            try:
                self.tray = TrayApp(ICON_FILE, self.show_window, self.quit_app)
                self.tray.run()
            except Exception:
                self.tray = None

        self.root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)
        self.root.after(200, self._start_background)
        self._tick_scheduler()
        self._autosave_loop()
        self._screen_refresh_loop()

    # ---------- ЛОГИ ----------
    def log(self, text):
        try:
            self.console.log(text)
            self._append_console(text)
            self._append_status(text)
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
        bg = "#0a0a10"
        card = "#12121a"
        fg = "#e8e6f2"
        dim = "#8b8a99"
        accent = "#8b5cf6"
        style.configure("TFrame", background=bg)
        style.configure("Card.TFrame", background=card)
        style.configure("TLabel", background=bg, foreground=fg, font=("Segoe UI", 10))
        style.configure("Dim.TLabel", background=bg, foreground=dim, font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=bg, foreground="#ffffff", font=("Segoe UI", 20, "bold"))
        style.configure("Accent.TButton", background=accent, foreground="#ffffff",
                        font=("Segoe UI", 10, "bold"), borderwidth=0)
        style.map("Accent.TButton", background=[("active", "#a78bfa")])
        style.configure("Ghost.TButton", background=card, foreground=fg,
                        font=("Segoe UI", 10), borderwidth=0)
        style.map("Ghost.TButton", background=[("active", "#1a1a25")])
        style.configure("TNotebook", background=bg, borderwidth=0)
        style.configure("TNotebook.Tab", background=card, foreground=dim,
                        padding=[14, 8], font=("Segoe UI", 10))
        style.map("TNotebook.Tab",
                  background=[("selected", "#1a1a25")],
                  foreground=[("selected", "#ffffff")])

    # ---------- ШАПКА ----------
    def _build_header(self):
        top = ttk.Frame(self.root)
        top.pack(fill="x", padx=20, pady=(14, 6))

        left = ttk.Frame(top)
        left.pack(side="left")
        ttk.Label(left, text="VORTEX Studio", style="Title.TLabel").pack(side="left")
        ttk.Label(left, text="TikTok + Trading automation · 24/7",
                  style="Dim.TLabel").pack(side="left", padx=14, pady=(8, 0))

        right = ttk.Frame(top)
        right.pack(side="right")
        ttk.Button(right, text="Зайти как админ", style="Accent.TButton",
                   command=self._admin_login).pack(side="right", padx=4)
        ttk.Button(right, text="Настройки", style="Ghost.TButton",
                   command=lambda: self._select_tab("Настройки")).pack(side="right", padx=4)
        ttk.Button(right, text="🛡 Проверка", style="Ghost.TButton",
                   command=self._open_selfcheck).pack(side="right", padx=4)
        ttk.Button(right, text="❓ Помощь", style="Ghost.TButton",
                   command=self._open_help).pack(side="right", padx=4)

        bar = ttk.Frame(self.root)
        bar.pack(fill="x", padx=20, pady=(0, 6))
        ttk.Button(bar, text="▶ Старт", style="Accent.TButton",
                   command=self._on_start).pack(side="left", padx=4)
        ttk.Button(bar, text="■ Стоп", style="Ghost.TButton",
                   command=self._on_stop).pack(side="left", padx=4)
        ttk.Button(bar, text="⟳ Перезапуск", style="Ghost.TButton",
                   command=self._on_restart).pack(side="left", padx=4)
        ttk.Button(bar, text="🌙 Тишина", style="Ghost.TButton",
                   command=self._on_silence).pack(side="left", padx=4)
        ttk.Button(bar, text="📊 Отчёт", style="Ghost.TButton",
                   command=self._open_report).pack(side="left", padx=4)
        ttk.Button(bar, text="🔗 Привязка", style="Ghost.TButton",
                   command=self._open_binding).pack(side="left", padx=4)
        self.status_var = tk.StringVar(value="Готово к работе")
        ttk.Label(bar, textvariable=self.status_var, style="Dim.TLabel").pack(side="right", padx=8)

    # ---------- ВКЛАДКИ ----------
    def _build_tabs(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=10)
        self.tabs = {}
        for name in ["Аккаунты", "Генерация", "Публикация", "Аналитика",
                     "График", "Чат", "Настройки", "Консоль", "Экран"]:
            frame = ttk.Frame(self.notebook, padding=16)
            self.notebook.add(frame, text=name)
            self.tabs[name] = frame

        self._render_accounts_tab()
        self._render_generation_tab()
        self._render_publishing_tab()
        self._render_analytics_tab()
        self._render_trading_tab()
        self._render_chat_tab()
        self._render_settings_tab()
        self._render_console_tab()
        self._render_screen_tab()

    # ---------- АККАУНТЫ ----------
    def _render_accounts_tab(self):
        f = self.tabs["Аккаунты"]
        ttk.Label(f, text="Аккаунты TikTok", style="Title.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(f, text="До 30 аккаунтов. У каждого своя тема, баннер, интервал, время.",
                  style="Dim.TLabel").pack(anchor="w", pady=(0, 12))
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 8))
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
            tree.column(c, width=200 if c == "topic" else 130, anchor="w")
        tree.pack(fill="both", expand=True, pady=8)
        tree.bind("<Double-1>", lambda e: self._open_binding())
        self.accounts_tree = tree
        self._refresh_accounts()

    # ---------- ГЕНЕРАЦИЯ ----------
    def _render_generation_tab(self):
        f = self.tabs["Генерация"]
        ttk.Label(f, text="ИИ-генерация видео", style="Title.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(f, text="Введи тему — ИИ проанализирует тренды TikTok, соберёт видео с озвучкой и баннером.",
                  style="Dim.TLabel").pack(anchor="w", pady=(0, 12))
        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Label(row, text="Тема:", style="TLabel").pack(side="left")
        self.topic_entry = ttk.Entry(row, width=60)
        self.topic_entry.pack(side="left", padx=8, fill="x", expand=True)
        self.var_quality_4k = tk.BooleanVar(value=False)
        ttk.Checkbutton(row, text="4K", variable=self.var_quality_4k).pack(side="left", padx=6)
        ttk.Button(row, text="Сгенерировать", style="Accent.TButton",
                   command=self._generate_video).pack(side="left")

        self.gen_log = tk.Text(f, bg="#12121a", fg="#e8e6f2", bd=0,
                               insertbackground="#8b5cf6", height=20, wrap="word")
        self.gen_log.pack(fill="both", expand=True, pady=(12, 0))

    # ---------- ПУБЛИКАЦИЯ ----------
    def _render_publishing_tab(self):
        f = self.tabs["Публикация"]
        ttk.Label(f, text="Публикация и расписание", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="3–4 видео в день, время подбирает ИИ. Пауза 23:00–03:00 по МСК.",
                  style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        self.publishing_list = ttk.Frame(f)
        self.publishing_list.pack(fill="both", expand=True)
        self._refresh_publishing()

    # ---------- АНАЛИТИКА ----------
    def _render_analytics_tab(self):
        f = self.tabs["Аналитика"]
        ttk.Label(f, text="Аналитика", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="Просмотры · лайки · комментарии · репосты · лидерство",
                  style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        cols = ("video", "views", "likes", "comments", "reposts")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=14)
        for c, t in zip(cols, ["Видео", "Просмотры", "Лайки", "Комментарии", "Репосты"]):
            tree.heading(c, text=t)
            tree.column(c, width=180, anchor="w")
        tree.pack(fill="both", expand=True)
        self.analytics_tree = tree
        self.recommend_label = ttk.Label(f, text="", style="Dim.TLabel", wraplength=900)
        self.recommend_label.pack(anchor="w", pady=(10, 0))
        self._refresh_analytics()

    # ---------- ГРАФИК ----------
    def _render_trading_tab(self):
        f = self.tabs["График"]
        ttk.Label(f, text="График — ИИ-трейдер", style="Title.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(f, text="До 30 брокеров. ИИ учится, запоминает ошибки, не повторяет.",
                  style="Dim.TLabel").pack(anchor="w", pady=(0, 12))
        top = ttk.Frame(f)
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

        ttk.Label(f, text="Лог обучения ИИ:", style="TLabel").pack(anchor="w", pady=(8, 4))
        self.trading_log = tk.Text(f, bg="#12121a", fg="#e8e6f2", bd=0, height=10, wrap="word")
        self.trading_log.pack(fill="both", expand=True)

    # ---------- ЧАТ ----------
    def _render_chat_tab(self):
        f = self.tabs["Чат"]
        ttk.Label(f, text="Чат с ИИ", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="Напиши — ИИ ответит и объяснит, что делает.", style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        self.chat_log = tk.Text(f, bg="#12121a", fg="#e8e6f2", bd=0, height=16, wrap="word")
        self.chat_log.pack(fill="both", expand=True)
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(8, 0))
        self.chat_entry = ttk.Entry(row)
        self.chat_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.chat_entry.bind("<Return>", lambda e: self._send_chat())
        ttk.Button(row, text="Отправить", style="Accent.TButton",
                   command=self._send_chat).pack(side="left")

    # ---------- НАСТРОЙКИ ----------
    def _render_settings_tab(self):
        f = self.tabs["Настройки"]
        ttk.Label(f, text="Настройки", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        s = self.cfg["settings"]
        self.var_auto_vpn = tk.BooleanVar(value=s.get("auto_vpn", True))
        self.var_notify = tk.BooleanVar(value=s.get("notifications", True))
        ttk.Checkbutton(f, text="Автозапуск VPN, если выключен", variable=self.var_auto_vpn).pack(anchor="w", pady=4)
        ttk.Checkbutton(f, text="Уведомления", variable=self.var_notify).pack(anchor="w", pady=4)
        ttk.Label(f, text="Пауза: 23:00–03:00", style="Dim.TLabel").pack(anchor="w", pady=(12, 0))
        ttk.Label(f, text="Тишина: 20 минут", style="Dim.TLabel").pack(anchor="w")
        ttk.Label(f, text="Лимит TikTok: 30 · График: 30", style="Dim.TLabel").pack(anchor="w")
        ttk.Label(f, text="Порог ресурсов: 95%", style="Dim.TLabel").pack(anchor="w")
        ttk.Label(f, text="Автосохранение: каждые 10 минут", style="Dim.TLabel").pack(anchor="w")
        ttk.Button(f, text="Сохранить", style="Accent.TButton", command=self._save_settings).pack(anchor="w", pady=16)

    # ---------- КОНСОЛЬ ----------
    def _render_console_tab(self):
        f = self.tabs["Консоль"]
        ttk.Label(f, text="Консоль и самовосстановление", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="Здесь видно ошибки и попытки их исправить.", style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        self.console_log = tk.Text(f, bg="#12121a", fg="#e8e6f2", bd=0, height=20, wrap="word")
        self.console_log.pack(fill="both", expand=True)

    # ---------- ЭКРАН ----------
    def _render_screen_tab(self):
        f = self.tabs["Экран"]
        ttk.Label(f, text="Экран активности", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="Сетка до 40 окон. Клик на окно — откроется на весь экран.",
                  style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        grid = ttk.Frame(f)
        grid.pack(fill="both", expand=True)
        self.screen_windows = []
        for i in range(40):
            box = tk.Frame(grid, bg="#12121a", bd=0,
                           highlightbackground="#242433", highlightthickness=1,
                           cursor="hand2")
            box.grid(row=i // 8, column=i % 8, padx=4, pady=4, sticky="nsew")
            title = tk.Label(box, text=f"Окно #{i+1}", bg="#12121a", fg="#e8e6f2",
                             font=("Segoe UI", 8, "bold"))
            title.pack(anchor="w", padx=6, pady=(4, 0))
            body = tk.Label(box, text="Ожидание аккаунта", bg="#12121a", fg="#8b8a99",
                            font=("Segoe UI", 8))
            body.pack(expand=True, fill="both")
            box.bind("<Button-1>", lambda e, idx=i: self._open_screen_full(idx))
            title.bind("<Button-1>", lambda e, idx=i: self._open_screen_full(idx))
            body.bind("<Button-1>", lambda e, idx=i: self._open_screen_full(idx))
            self.screen_windows.append({"title": title, "body": body})
        for r in range(5):
            grid.rowconfigure(r, weight=1)
        for c in range(8):
            grid.columnconfigure(c, weight=1)

    def _screen_refresh_loop(self):
        try:
            accs = self.accounts.list()
            for i, w in enumerate(self.screen_windows):
                if i < len(accs):
                    a = accs[i]
                    w["title"].config(text=f"@{a.get('username','—')}")
                    w["body"].config(text=f"Статус: {a.get('status','—')}\nТема: {a.get('topic','—')}")
                else:
                    w["title"].config(text=f"Окно #{i+1}")
                    w["body"].config(text="Ожидание аккаунта")
        except Exception:
            pass
        try:
            self.root.after(5000, self._screen_refresh_loop)
        except Exception:
            pass

    # ---------- ДЕЙСТВИЯ ----------
    def _select_tab(self, name):
        try:
            self.notebook.select(self.tabs[name])
        except Exception:
            pass

    def _admin_login(self):
        if self.cfg.get("registered"):
            messagebox.showinfo(APP_NAME, "Вы уже авторизованы как администратор.")
            return
        code = self.cfg.get("admin_code") or "6767"
        self.cfg["admin_code"] = code
        save_config(self.cfg)
        ans = messagebox.askstring(APP_NAME, "Введите код администратора:")
        if ans is None:
            return
        if ans.strip() == str(code):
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
                ok = ensure_vpn(self.cfg["settings"].get("vpn_app", "Happ"))
            except Exception:
                ok = False
            self.log("[VPN] активен" if ok else "[VPN] не активен")
        except Exception as e:
            self.log(f"[VPN] Ошибка: {e}")

    def _on_start(self):
        if not self.automation.start():
            messagebox.showerror(APP_NAME, "Playwright не установлен. Установи: python -m playwright install chromium")
            return
        self.controller.start_all()
        self.scheduler.start()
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
            messagebox.showinfo(APP_NAME, "Файл help.py не найден. Залей его в проект.")
            return
        try:
            HelpDialog(self.root)
        except Exception as e:
            self.log(f"[Help] Ошибка: {e}")

    def _open_selfcheck(self):
        if not SelfCheckDialog:
            messagebox.showinfo(APP_NAME, "Файл selfcheck.py не найден. Залей его в проект.")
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
        self.log(f"[Аккаунт] {username} — добавлен, прогрев 24 часа")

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
            self._refresh_accounts()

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
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp"), ("All", "*.*")]
        )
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
        win.geometry("480x420")
        win.configure(bg="#0a0a10")
        ttk.Label(win, text=f"Редактирование @{username}", style="Title.TLabel").pack(anchor="w", padx=16, pady=(14, 8))
        ttk.Label(win, text="Ник:").pack(anchor="w", padx=16)
        e_nick = ttk.Entry(win, width=42)
        e_nick.insert(0, acc.get("nickname", ""))
        e_nick.pack(padx=16, pady=4)
        ttk.Label(win, text="Описание:").pack(anchor="w", padx=16, pady=(8, 0))
        e_bio = ttk.Entry(win, width=42)
        e_bio.insert(0, acc.get("bio", ""))
        e_bio.pack(padx=16, pady=4)
        ttk.Label(win, text="Аватарка (.png):").pack(anchor="w", padx=16, pady=(8, 0))
        avatar_var = tk.StringVar(value=acc.get("avatar", ""))
        row = ttk.Frame(win)
        row.pack(anchor="w", padx=16, pady=4)
        ttk.Label(row, textvariable=avatar_var, style="Dim.TLabel").pack(side="left", padx=(0, 8))

        def pick():
            p = filedialog.askopenfilename(filetypes=[("PNG", "*.png")])
            if p:
                avatar_var.set(p)

        ttk.Button(row, text="Выбрать", style="Ghost.TButton", command=pick).pack(side="left")

        def save():
            self.accounts.update(
                username,
                nickname=e_nick.get().strip() or username,
                bio=e_bio.get().strip(),
                avatar=avatar_var.get(),
            )
            self._refresh_accounts()
            win.destroy()
            self.log(f"[Профиль] {username} — сохранён (применится при запуске)")

        ttk.Button(win, text="Сохранить", style="Accent.TButton", command=save).pack(pady=14)

    def _open_trading_dialog(self):
        win = tk.Toplevel(self.root)
        win.title("Добавить брокера")
        win.geometry("520x640")
        win.configure(bg="#0a0a10")
        ttk.Label(win, text="Брокер", style="Title.TLabel").pack(anchor="w", padx=18, pady=(16, 8))
        ttk.Label(win, text="Название:").pack(anchor="w", padx=18)
        e_name = ttk.Entry(win, width=46)
        e_name.pack(anchor="w", padx=18, pady=4)
        ttk.Label(win, text="Ссылка на брокера:").pack(anchor="w", padx=18, pady=(8, 0))
        e_url = ttk.Entry(win, width=46)
        e_url.pack(anchor="w", padx=18, pady=4)
        ttk.Label(win, text="Почта:").pack(anchor="w", padx=18, pady=(8, 0))
        e_mail = ttk.Entry(win, width=46)
        e_mail.pack(anchor="w", padx=18, pady=4)
        ttk.Label(win, text="Пароль:").pack(anchor="w", padx=18, pady=(8, 0))
        e_pass = ttk.Entry(win, width=46, show="*")
        e_pass.pack(anchor="w", padx=18, pady=4)
        ttk.Label(win, text="Сумма вывода:").pack(anchor="w", padx=18, pady=(8, 0))
        e_sum = ttk.Entry(win, width=46)
        e_sum.pack(anchor="w", padx=18, pady=4)
        ttk.Label(win, text="Кошелёк:").pack(anchor="w", padx=18, pady=(8, 0))
        e_wallet = ttk.Entry(win, width=46)
        e_wallet.pack(anchor="w", padx=18, pady=4)
        ttk.Label(win, text="Режим:").pack(anchor="w", padx=18, pady=(8, 0))
        c_mode = ttk.Combobox(win, values=["demo", "real"], state="readonly", width=43)
        c_mode.set("demo")
        c_mode.pack(anchor="w", padx=18, pady=4)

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
                name=name,
                broker_url=e_url.get().strip(),
                email=e_mail.get().strip(),
                password=e_pass.get().strip(),
                withdraw_amount=withdraw,
                wallet=e_wallet.get().strip(),
                mode=c_mode.get() or "demo",
            )
            if not acc:
                messagebox.showwarning(APP_NAME, "Лимит 30 аккаунтов графика.")
                return
            self._refresh_trading()
            win.destroy()
            self.log(f"[График] Добавлен {name}")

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
                self._tlog(f"[Trading] {name} — открываю {url}")
                try:
                    if self.trading.start():
                        self.trading.open_account(name, url, acc.get("email"), acc.get("password"))
                except Exception as e:
                    self._tlog(f"[Trading] Ошибка {name}: {e}")
            for step in range(120):
                for acc in accs:
                    res = self.trading.tick(acc.get("name"))
                    if res:
                        self._tlog(f"[Trading] {acc.get('name')} — {res['strategy']} → "
                                   f"{'профит' if res['success'] else 'убыток'} {res['profit']}")
                time.sleep(2)

        threading.Thread(target=worker, daemon=True).start()

    def _tlog(self, text):
        try:
            self.trading_log.insert("end", text + "\n")
            self.trading_log.see("end")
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
        win.configure(bg="#0a0a10")
        ttk.Label(win, text="Экран торговли", style="Title.TLabel").pack(anchor="w", padx=16, pady=(14, 8))
        txt = tk.Text(win, bg="#12121a", fg="#e8e6f2", bd=0, wrap="word")
        txt.pack(fill="both", expand=True, padx=16, pady=8)
        accs = self.trading_accounts.list()
        if not accs:
            txt.insert("1.0", "Нет брокеров. Добавь брокера во вкладке «График».")
        else:
            lines = []
            for a in accs:
                lines.append(f"• {a.get('name')} — {a.get('broker_url')} | режим: {a.get('mode')} | статус: {a.get('status')}")
            lines.append("")
            lines.append("ИИ учится, запоминает ошибки, не повторяет.")
            lines.append(f"Ошибок запомнено: {len(self.trading_ai.errors)}")
            txt.insert("1.0", "\n".join(lines))
        txt.config(state="disabled")

    def _refresh_accounts(self):
        try:
            for row in self.accounts_tree.get_children():
                self.accounts_tree.delete(row)
            for acc in self.accounts.list():
                banner_flag = "✓" if acc.get("banner") else "—"
                self.accounts_tree.insert("", "end", values=(
                    acc.get("username", "—"),
                    acc.get("topic", "—"),
                    acc.get("status", "—"),
                    f"{acc.get('interval', 3)}/день",
                    acc.get("best_time", "авто"),
                    banner_flag,
                ))
        except Exception:
            pass

    def _refresh_publishing(self):
        try:
            for w in self.publishing_list.winfo_children():
                w.destroy()
            for acc in self.accounts.list():
                ttk.Label(self.publishing_list,
                          text=f"• {acc.get('username', '—')} — {acc.get('interval', 3)}/день").pack(anchor="w")
        except Exception:
            pass

    def _refresh_analytics(self):
        try:
            for row in self.analytics_tree.get_children():
                self.analytics_tree.delete(row)
            for v in self.analytics.list():
                self.analytics_tree.insert("", "end", values=(
                    v.get("video", "—"),
                    v.get("views", 0),
                    v.get("likes", 0),
                    v.get("comments", 0),
                    v.get("reposts", 0),
                ))
            recs = self.analytics.recommendations()
            self.recommend_label.config(text="  ".join(recs))
        except Exception:
            pass

    def _refresh_trading(self):
        try:
            for row in self.trading_tree.get_children():
                self.trading_tree.delete(row)
            for acc in self.trading_accounts.list():
                self.trading_tree.insert("", "end", values=(
                    acc.get("name", "—"),
                    acc.get("broker_url", "—"),
                    acc.get("mode", "demo"),
                    acc.get("withdraw_amount", 0),
                    acc.get("status", "—"),
                    len(acc.get("errors", [])),
                ))
        except Exception:
            pass

    def _open_screen_full(self, index):
        win = tk.Toplevel(self.root)
        win.title(f"Экран #{index+1}")
        win.attributes("-fullscreen", True)
        win.configure(bg="#0a0a10")
        accs = self.accounts.list()
        acc = accs[index] if index < len(accs) else None
        title = f"@{acc.get('username','—')}" if acc else f"Окно #{index+1}"
        ttk.Label(win, text=title, style="Title.TLabel").pack(anchor="w", padx=20, pady=(20, 6))
        if acc:
            info = (f"Тема: {acc.get('topic','—')}\n"
                    f"Статус: {acc.get('status','—')}\n"
                    f"Интервал: {acc.get('interval',3)}/день\n"
                    f"Лучшее время: {acc.get('best_time','авто')}\n"
                    f"Сессия: {self.session_store.duration(acc.get('username'))}\n")
            ttk.Label(win, text=info, style="Dim.TLabel").pack(anchor="w", padx=20)
        ttk.Label(win, text="Управление окном: можно нажимать, вводить, листать (интерфейс аккаунта).",
                  style="Dim.TLabel").pack(anchor="w", padx=20, pady=(14, 10))
        ttk.Button(win, text="Закрыть (Esc)", style="Accent.TButton",
                   command=win.destroy).pack(pady=20)
        win.bind("<Escape>", lambda e: win.destroy())

    # ---------- СЛУЖЕБНЫЕ ----------
    def _on_publish_tick(self, when):
        self.log(f"[Публикация] Тик в {when.strftime('%H:%M')}")
        try:
            threading.Thread(
                target=self.publisher.process_tick,
                args=(DATA_DIR,),
                daemon=True
            ).start()
        except Exception as e:
            self.log(f"[Публикация] Ошибка: {e}")

    def _on_high_load(self):
        self.log("[Resource] Высокая нагрузка — снижаю активность")
        try:
            self.controller.stop_all()
        except Exception:
            pass

    def _on_normal_load(self):
        self.log("[Resource] Нагрузка в норме — возвращаю активность")
        try:
            self.controller.start_all()
        except Exception:
            pass

    def _generate_video(self):
        topic = self.topic_entry.get().strip()
        if not topic:
            messagebox.showwarning(APP_NAME, "Введи тему.")
            return
        quality = "4k" if self.var_quality_4k.get() else "fhd"
        self.gen_log.insert("end", f"\n[Генерация] Тема: {topic} · качество: {quality}\n")
        self.gen_log.see("end")

        def progress(p):
            self.root.after(0, lambda: self.gen_log.insert("end", f"[Анализ] {p}%\n"))
            self.root.after(0, lambda: self.gen_log.see("end"))

        def run():
            try:
                self.trend_parser.start(headless=True)
                info = self.generator.analyze_topic(topic, progress_cb=progress,
                                                    trend_parser=self.trend_parser)
                self.trend_parser.stop()
            except Exception:
                info = self.generator.analyze_topic(topic, progress_cb=progress)
            hashtags = self.generator.smart_hashtags(topic, info)
            plan = self.generator.build_video_plan(
                topic, info.get("best_duration", 15) or 15, hashtags=hashtags
            )
            self.root.after(0, lambda: self.gen_log.insert(
                "end", f"[План] {plan['duration']}с, хэштеги: {' '.join(plan['hashtags'][:5])}\n"))
            self.root.after(0, lambda: self.gen_log.see("end"))

            accs = self.accounts.list()
            banner = accs[0].get("banner") if accs else None

            video_path = self.video_builder.build(topic, plan, banner_path=banner, quality=quality)
            if video_path:
                caption = f"{topic} " + " ".join(plan.get("hashtags", [])[:5])
                if accs:
                    self.publisher.enqueue(accs[0]["username"], video_path, caption, banner)
                self.root.after(0, lambda: self.gen_log.insert(
                    "end", f"[Готово] Видео: {video_path}\n"))
                self.root.after(0, lambda: self.gen_log.see("end"))
                self.log(f"[Видео] Создано: {video_path}")
                try:
                    self.notifier.notify("VORTEX Studio", "Видео готово к публикации")
                except Exception:
                    pass
            else:
                self.root.after(0, lambda: self.gen_log.insert(
                    "end", "[Ошибка] Видео не собрано\n"))
                self.root.after(0, lambda: self.gen_log.see("end"))

        threading.Thread(target=run, daemon=True).start()

    def _send_chat(self):
        text = self.chat_entry.get().strip()
        if not text:
            return
        self.chat_log.insert("end", f"\nВы: {text}\n")
        reply = self.chat.send(text)
        self.chat_log.insert("end", f"VORTEX: {reply}\n")
        self.chat_log.see("end")
        self.chat_entry.delete(0, "end")

    def _save_settings(self):
        self.cfg["settings"]["auto_vpn"] = bool(self.var_auto_vpn.get())
        self.cfg["settings"]["notifications"] = bool(self.var_notify.get())
        save_config(self.cfg)
        messagebox.showinfo(APP_NAME, "Настройки сохранены.")

    def _start_background(self):
        self.log("[Система] VORTEX Studio запущен.")
        try:
            self.resource_monitor.start()
        except Exception:
            pass

    def _tick_scheduler(self):
        try:
            self.scheduler.tick()
        except Exception:
            pass
        try:
            self.controller.check_night_pause()
        except Exception:
            pass
        try:
            self.root.after(60000, self._tick_scheduler)
        except Exception:
            pass

    def _autosave_loop(self):
        try:
            save_config(self.cfg)
        except Exception:
            pass
        try:
            self.root.after(600000, self._autosave_loop)
        except Exception:
            pass

    def show_window(self):
        try:
            self.root.deiconify()
            self.root.lift()
        except Exception:
            pass

    def hide_to_tray(self):
        try:
            self.root.withdraw()
        except Exception:
            pass

    def quit_app(self):
        try:
            save_config(self.cfg)
        except Exception:
            pass
        try:
            self.automation.stop()
        except Exception:
            pass
        try:
            self.trading.stop()
        except Exception:
            pass
        try:
            self.resource_monitor.stop()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass


def main():
    root = tk.Tk()
    app = VortexApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
