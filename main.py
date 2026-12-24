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
from vpn_hook import ensure_vpn

from core.accounts import AccountsManager
from core.scheduler import Scheduler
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

        self.console = Console()
        self.accounts = AccountsManager()
        self.scheduler = Scheduler(self.accounts, self.log)
        self.analytics = Analytics(self.log, DATA_DIR / "analytics")
        self.generator = Generator(self.log)
        self.chat = Chat()
        self.screen = ScreenGrid(40)
        self.automation = TikTokAutomation(self.log, headless=False)
        self.video_builder = VideoBuilder(self.log, DATA_DIR / "videos")
        self.trend_parser = TrendParser(self.log)
        self.notifier = Notifier(self.log, enabled=self.cfg["settings"].get("notifications", True))
        self.publisher = Publisher(self.automation, self.accounts,
                                   self.scheduler, self.notifier,
                                   self.log, DATA_DIR / "queue")
        self.banners = BannerManager(self.log, DATA_DIR / "banners")

        self.scheduler.register_publish_callback(self._on_publish_tick)

        if not ICON_FILE.exists():
            try:
                generate_icon(ICON_FILE)
            except Exception:
                pass

        self.root.title(APP_NAME)
        self.root.geometry("1200x760")
        self.root.minsize(1000, 650)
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

    # ---------- ЛОГИ ----------
    def log(self, text):
        try:
            self.console.log(text)
            self._append_console(text)
        except Exception:
            pass

    def _append_console(self, text):
        try:
            self.console_log.insert("end", text + "\n")
            self.console_log.see("end")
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
        top.pack(fill="x", padx=20, pady=(16, 8))
        ttk.Label(top, text="VORTEX Studio", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text="TikTok automation · 24/7", style="Dim.TLabel").pack(side="left", padx=14, pady=(8, 0))
        right = ttk.Frame(top)
        right.pack(side="right")
        ttk.Button(right, text="Настройки", style="Ghost.TButton",
                   command=lambda: self._select_tab("Настройки")).pack(side="right", padx=4)
        ttk.Button(right, text="Зайти как админ", style="Accent.TButton",
                   command=self._admin_login).pack(side="right", padx=4)

    # ---------- ВКЛАДКИ ----------
    def _build_tabs(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=10)
        self.tabs = {}
        for name in ["Аккаунты", "Генерация", "Публикация", "Аналитика", "Чат", "Настройки", "Консоль", "Экран"]:
            frame = ttk.Frame(self.notebook, padding=16)
            self.notebook.add(frame, text=name)
            self.tabs[name] = frame

        self._render_accounts_tab()
        self._render_generation_tab()
        self._render_publishing_tab()
        self._render_analytics_tab()
        self._render_chat_tab()
        self._render_settings_tab()
        self._render_console_tab()
        self._render_screen_tab()

    # ---------- АККАУНТЫ ----------
    def _render_accounts_tab(self):
        f = self.tabs["Аккаунты"]
        ttk.Label(f, text="Аккаунты", style="Title.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(f, text="До 75 активных сессий (15 браузеров × 5 вкладок). Больше — в очереди.",
                  style="Dim.TLabel").pack(anchor="w", pady=(0, 12))
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 8))
        ttk.Button(top, text="+ Добавить аккаунт", style="Accent.TButton",
                   command=self._add_account_dialog).pack(side="left")
        ttk.Button(top, text="Баннер", style="Ghost.TButton",
                   command=self._set_banner_dialog).pack(side="left", padx=6)
        ttk.Button(top, text="Запустить всё", style="Ghost.TButton",
                   command=self._start_all).pack(side="left", padx=6)
        ttk.Button(top, text="Пауза", style="Ghost.TButton",
                   command=self._pause_all).pack(side="left", padx=6)

        cols = ("username", "topic", "status", "interval", "best_time", "banner")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=14)
        headers = ["Аккаунт", "Тема", "Статус", "Интервал", "Лучшее время", "Баннер"]
        for c, t in zip(cols, headers):
            tree.heading(c, text=t)
            tree.column(c, width=200 if c == "topic" else 140, anchor="w")
        tree.pack(fill="both", expand=True, pady=8)
        self.accounts_tree = tree
        self._refresh_accounts()

    # ---------- ГЕНЕРАЦИЯ ----------
    def _render_generation_tab(self):
        f = self.tabs["Генерация"]
        ttk.Label(f, text="ИИ-генерация видео", style="Title.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(f, text="Введи тему — ИИ проанализирует актуальные видео TikTok и соберёт ролик.",
                  style="Dim.TLabel").pack(anchor="w", pady=(0, 12))
        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Label(row, text="Тема:", style="TLabel").pack(side="left")
        self.topic_entry = ttk.Entry(row, width=60)
        self.topic_entry.pack(side="left", padx=8, fill="x", expand=True)
        ttk.Button(row, text="Сгенерировать", style="Accent.TButton",
                   command=self._generate_video).pack(side="left")
        self.gen_log = tk.Text(f, bg="#12121a", fg="#e8e6f2", bd=0,
                               insertbackground="#8b5cf6", height=20, wrap="word")
        self.gen_log.pack(fill="both", expand=True, pady=(12, 0))

    # ---------- ПУБЛИКАЦИЯ ----------
    def _render_publishing_tab(self):
        f = self.tabs["Публикация"]
        ttk.Label(f, text="Публикация и расписание", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="3–4 видео в день, лучшее время подбирает ИИ. Пауза 23:00–03:00 по МСК.",
                  style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        self.publishing_list = ttk.Frame(f)
        self.publishing_list.pack(fill="both", expand=True)
        self._refresh_publishing()

    # ---------- АНАЛИТИКА ----------
    def _render_analytics_tab(self):
        f = self.tabs["Аналитика"]
        ttk.Label(f, text="Аналитика", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="Просмотры · лайки · комментарии · репосты · удержание",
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
        ttk.Label(f, text=f"VPN-клиент: {s.get('vpn_app')}", style="Dim.TLabel").pack(anchor="w", pady=(12, 0))
        ttk.Label(f, text=f"Пауза: {s.get('pause_start')} — {s.get('pause_end')}", style="Dim.TLabel").pack(anchor="w")
        ttk.Label(f, text=f"Браузеров: {s.get('max_browsers')} × {s.get('tabs_per_browser')} вкладок", style="Dim.TLabel").pack(anchor="w")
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
        ttk.Label(f, text="Сетка до 40 окон. Наблюдение за ИИ в реальном времени.",
                  style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        grid = ttk.Frame(f)
        grid.pack(fill="both", expand=True)
        self.screen_windows = []
        for i in range(40):
            box = tk.Frame(grid, bg="#12121a", bd=0,
                           highlightbackground="#242433", highlightthickness=1)
            box.grid(row=i // 8, column=i % 8, padx=4, pady=4, sticky="nsew")
            lbl = tk.Label(box, text=f"#{i+1}\n—", bg="#12121a", fg="#8b8a99",
                           font=("Segoe UI", 8))
            lbl.pack(expand=True, fill="both")
            self.screen_windows.append(lbl)
        for r in range(5):
            grid.rowconfigure(r, weight=1)
        for c in range(8):
            grid.columnconfigure(c, weight=1)

    # ---------- ДЕЙСТВИЯ ----------
    def _select_tab(self, name):
        try:
            self.notebook.select(self.tabs[name])
        except Exception:
            pass

    def _admin_login(self):
        if self.cfg.get("registered"):
            messagebox.showinfo(APP_NAME, "Вы уже авторизованы.")
            return
        code = self.cfg.get("admin_code") or "6767"
        self.cfg["admin_code"] = code
        save_config(self.cfg)
        ans = messagebox.askstring(APP_NAME, "Введите код администратора:")
        if ans == code:
            self.cfg["registered"] = True
            save_config(self.cfg)
            messagebox.showinfo(APP_NAME, "Добро пожаловать, администратор.")
        else:
            messagebox.showerror(APP_NAME, "Неверный код.")

    def _check_vpn(self):
        try:
            ok = ensure_vpn(self.cfg["settings"].get("vpn_app", "Hiddify"))
            self.log("[VPN] активен" if ok else "[VPN] не активен и не запущен")
        except Exception as e:
            self.log(f"[VPN] Ошибка: {e}")

    def _add_account_dialog(self):
        win = tk.Toplevel(self.root)
        win.title("Добавить аккаунт")
        win.geometry("460x360")
        win.configure(bg="#0a0a10")
        ttk.Label(win, text="Подключение TikTok-аккаунта", style="Title.TLabel").pack(anchor="w", padx=16, pady=(14, 8))
        ttk.Label(win, text="Логин (почта или @username):").pack(anchor="w", padx=16)
        login = ttk.Entry(win, width=40)
        login.pack(padx=16, pady=4)
        ttk.Label(win, text="Тема аккаунта:").pack(anchor="w", padx=16, pady=(8, 0))
        topic = ttk.Entry(win, width=40)
        topic.pack(padx=16, pady=4)
        ttk.Label(win, text="Язык видео:").pack(anchor="w", padx=16, pady=(8, 0))
        lang = ttk.Combobox(win, values=["Русский", "English", "Другой"], state="readonly")
        lang.set("Русский")
        lang.pack(padx=16, pady=4)
        ttk.Label(win, text="Интервал (видео в день):").pack(anchor="w", padx=16, pady=(8, 0))
        interval = ttk.Combobox(win, values=["3", "4"], state="readonly")
        interval.set("3")
        interval.pack(padx=16, pady=4)

        def save():
            uname = login.get().strip()
            if not uname:
                messagebox.showerror(APP_NAME, "Введите логин.")
                return
            self.accounts.add(uname, topic.get().strip() or "—", lang.get(), int(interval.get() or 3))
            self._refresh_accounts()
            self._refresh_publishing()
            win.destroy()
            self.log(f"[Аккаунт] {uname} — прогрев 24 часа")

        ttk.Button(win, text="Сохранить", style="Accent.TButton", command=save).pack(pady=14)

    def _set_banner_dialog(self):
        sel = self.accounts_tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, "Выбери аккаунт в списке.")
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

    def _start_all(self):
        if not self.automation.start():
            messagebox.showerror(APP_NAME, "Playwright не установлен или браузер не запустился.")
            return
        self.scheduler.start()
        for acc in self.accounts.list():
            self.log(f"[Запуск] {acc['username']} — {acc['status']}")
            threading.Thread(target=self._run_account, args=(acc,), daemon=True).start()

    def _run_account(self, acc):
        try:
            username = acc.get("username")
            topic = acc.get("topic", "тренды")
            self.automation.login(username, DATA_DIR)
            self.automation.warmup_account(username, topic, DATA_DIR, minutes=60)
        except Exception as e:
            self.log(f"[Ошибка] {acc.get('username')}: {e}")

    def _pause_all(self):
        self.scheduler.stop()
        self.automation.stop()
        self.log("[Пауза] Активность остановлена")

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

    def _generate_video(self):
        topic = self.topic_entry.get().strip()
        if not topic:
            messagebox.showwarning(APP_NAME, "Введи тему.")
            return
        self.gen_log.insert("end", f"\n[Генерация] Тема: {topic}\n")
        self.gen_log.see("end")

        def progress(p):
            self.root.after(0, lambda: self.gen_log.insert("end", f"[Анализ] {p}%\n"))
            self.root.after(0, lambda: self.gen_log.see("end"))

        def run():
            self.trend_parser.start(headless=True)
            info = self.generator.analyze_topic(topic, progress_cb=progress,
                                                trend_parser=self.trend_parser)
            self.trend_parser.stop()
            hashtags = info.get("top_hashtags") or ["#fyp"]
            plan = self.generator.build_video_plan(
                topic, info.get("best_duration", 15) or 15, hashtags=hashtags
            )
            self.root.after(0, lambda: self.gen_log.insert(
                "end", f"[План] {plan['duration']}с, хэштеги: {' '.join(plan['hashtags'][:5])}\n"))
            self.root.after(0, lambda: self.gen_log.see("end"))

            accs = self.accounts.list()
            banner = None
            if accs:
                banner = accs[0].get("banner") or None

            video_path = self.video_builder.build(topic, plan, banner_path=banner)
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

    def _tick_scheduler(self):
        try:
            if getattr(self, "scheduler", None):
                self.scheduler.tick()
        except Exception:
            pass
        try:
            self.root.after(60000, self._tick_scheduler)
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
            self.root.destroy()
        except Exception:
            pass


def main():
    root = tk.Tk()
    app = VortexApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
