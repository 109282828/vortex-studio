import sys
import os
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

# Импорт модулей проекта
sys.path.insert(0, str(Path(__file__).parent))

from config import load_config, save_config, ICON_FILE, APP_NAME, ensure_dirs
from icon_gen import generate_icon
from vpn_hook import ensure_vpn
from tray import TrayApp

# Опционально pystray
try:
    from PIL import Image
    HAS_TRAY = True
except Exception:
    HAS_TRAY = False


class VortexApp:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        ensure_dirs()

        # Иконка кодом
        if not ICON_FILE.exists():
            generate_icon(ICON_FILE)

        self.root.title(APP_NAME)
        self.root.geometry("1200x760")
        self.root.minsize(1000, 650)
        self.root.configure(bg="#0a0a10")

        # Иконка окна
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

        # VPN
        if self.cfg["settings"].get("auto_vpn"):
            self.root.after(1000, self._check_vpn)

        # Трей
        self.tray = None
        if HAS_TRAY:
            self.tray = TrayApp(ICON_FILE, self.show_window, self.quit_app)
            self.tray.run()

        self.root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        # Вкладки-заглушки
        self.root.after(200, self._start_placeholder_tasks)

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
        style.configure("Card.TLabel", background=card, foreground=fg, font=("Segoe UI", 10))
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

    def _render_accounts_tab(self):
        f = self.tabs["Аккаунты"]
        ttk.Label(f, text="Аккаунты", style="Title.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(f, text="До 75 активных сессий (15 браузеров × 5 вкладок). Больше — в очереди.", style="Dim.TLabel").pack(anchor="w", pady=(0, 12))
        top = ttk.Frame(f)
        top.pack(fill="x", pady=(0, 8))
        ttk.Button(top, text="+ Добавить аккаунт", style="Accent.TButton",
                   command=self._add_account_dialog).pack(side="left")
        ttk.Button(top, text="Запустить всё", style="Ghost.TButton").pack(side="left", padx=6)
        ttk.Button(top, text="Пауза", style="Ghost.TButton").pack(side="left", padx=6)

        cols = ("username", "topic", "status", "interval", "best_time")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=14)
        for c, t in zip(cols, ["Аккаунт", "Тема", "Статус", "Интервал", "Лучшее время"]):
            tree.heading(c, text=t)
            tree.column(c, width=200 if c == "topic" else 150, anchor="w")
        tree.pack(fill="both", expand=True, pady=8)
        self.accounts_tree = tree
        self._refresh_accounts()

    def _render_generation_tab(self):
        f = self.tabs["Генерация"]
        ttk.Label(f, text="ИИ-генерация видео", style="Title.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(f, text="Введи тему — ИИ проанализирует 1000+ актуальных видео и соберёт ролик.", style="Dim.TLabel").pack(anchor="w", pady=(0, 12))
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

    def _render_publishing_tab(self):
        f = self.tabs["Публикация"]
        ttk.Label(f, text="Публикация и расписание", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="3–4 видео в день, лучшее время подбирает ИИ. Пауза 23:00–03:00 по МСК.", style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        for acc in self.cfg["accounts"]:
            ttk.Label(f, text=f"• {acc.get('username', '—')} — {acc.get('interval', 3)}/день").pack(anchor="w")

    def _render_analytics_tab(self):
        f = self.tabs["Аналитика"]
        ttk.Label(f, text="Аналитика", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="Просмотры · лайки · комментарии · репосты · удержание", style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        cols = ("video", "views", "likes", "comments", "reposts")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=14)
        for c, t in zip(cols, ["Видео", "Просмотры", "Лайки", "Комментарии", "Репосты"]):
            tree.heading(c, text=t)
            tree.column(c, width=180, anchor="w")
        tree.pack(fill="both", expand=True)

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

    def _render_console_tab(self):
        f = self.tabs["Консоль"]
        ttk.Label(f, text="Консоль и самовосстановление", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="Здесь видно ошибки и попытки их исправить.", style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        self.console_log = tk.Text(f, bg="#12121a", fg="#e8e6f2", bd=0, height=20, wrap="word")
        self.console_log.pack(fill="both", expand=True)

    def _render_screen_tab(self):
        f = self.tabs["Экран"]
        ttk.Label(f, text="Экран активности", style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="Сетка до 40 окон. Наблюдение за ИИ в реальном времени.", style="Dim.TLabel").pack(anchor="w", pady=(6, 12))
        grid = ttk.Frame(f)
        grid.pack(fill="both", expand=True)
        self.screen_windows = []
        for i in range(40):
            box = tk.Frame(grid, bg="#12121a", bd=0, highlightbackground="#242433",
                           highlightthickness=1)
            box.grid(row=i // 8, column=i % 8, padx=4, pady=4, sticky="nsew")
            lbl = tk.Label(box, text=f"#{i+1}\n—", bg="#12121a", fg="#8b8a99",
                           font=("Segoe UI", 8))
            lbl.pack(expand=True, fill="both")
            self.screen_windows.append(lbl)
        for r in range(5):
            grid.rowconfigure(r, weight=1)
        for c in range(8):
            grid.columnconfigure(c, weight=1)

    # ---------- Действия ----------
    def _select_tab(self, name):
        try:
            self.notebook.select(self.tabs[name])
        except Exception:
            pass

    def _admin_login(self):
        if self.cfg.get("registered"):
            messagebox.showinfo(APP_NAME, "Вы уже авторизованы как администратор.")
            return
        code = self.cfg.get("admin_code")
        if not code:
            code = "6767"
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
            if not ok:
                self._log_console("[VPN] VPN не активен и не удалось запустить автоматически.")
            else:
                self._log_console("[VPN] VPN активен.")
        except Exception as e:
            self._log_console(f"[VPN] Ошибка: {e}")

    def _log_console(self, text):
        try:
            self.console_log.insert("end", f"{text}\n")
            self.console_log.see("end")
        except Exception:
            pass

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
            acc = {
                "username": uname,
                "topic": topic.get().strip() or "—",
                "language": lang.get(),
                "interval": int(interval.get() or 3),
                "best_time": "авто",
                "banner": "",
                "status": "прогрев 24ч",
                "created": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
            }
            self.cfg["accounts"].append(acc)
            save_config(self.cfg)
            self._refresh_accounts()
            win.destroy()
            self._log_console(f"[Аккаунт] Добавлен {uname} — прогрев 24 часа.")

        ttk.Button(win, text="Сохранить", style="Accent.TButton", command=save).pack(pady=14)

    def _refresh_accounts(self):
        try:
            for row in self.accounts_tree.get_children():
                self.accounts_tree.delete(row)
            for acc in self.cfg["accounts"]:
                self.accounts_tree.insert("", "end", values=(
                    acc.get("username", "—"),
                    acc.get("topic", "—"),
                    acc.get("status", "—"),
                    f"{acc.get('interval', 3)}/день",
                    acc.get("best_time", "авто"),
                ))
        except Exception:
            pass

    def _generate_video(self):
        topic = self.topic_entry.get().strip()
        if not topic:
            messagebox.showwarning(APP_NAME, "Введи тему.")
            return
        self.gen_log.insert("end", f"\n[Генерация] Тема: {topic}\n")
        self.gen_log.insert("end", "[Анализ] Ищу актуальные видео по теме...\n")
        self.gen_log.see("end")
        # Заглушка — реальный пайплайн подключим в следующих частях
        self.root.after(1200, lambda: self._gen_step(topic, 1))
    def _gen_step(self, topic, step):
        if step <= 3:
            self.gen_log.insert("end", f"[Анализ] Просмотрено {step * 350} видео...\n")
            self.gen_log.see("end")
            self.root.after(900, lambda: self._gen_step(topic, step + 1))
        else:
            self.gen_log.insert("end", "[Готово] План видео собран (демо-режим).\n")
            self.gen_log.see("end")

    def _send_chat(self):
        text = self.chat_entry.get().strip()
        if not text:
            return
        self.chat_log.insert("end", f"\nВы: {text}\n")
        self.chat_log.insert("end", "VORTEX: Понял, работаю над этим.\n")
        self.chat_log.see("end")
        self.chat_entry.delete(0, "end")

    def _save_settings(self):
        self.cfg["settings"]["auto_vpn"] = bool(self.var_auto_vpn.get())
        self.cfg["settings"]["notifications"] = bool(self.var_notify.get())
        save_config(self.cfg)
        messagebox.showinfo(APP_NAME, "Настройки сохранены.")

    def _start_placeholder_tasks(self):
        self._log_console("[Система] VORTEX Studio запущен.")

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
            self.root.destroy()
        except Exception:
            pass


def main():
    root = tk.Tk()
    app = VortexApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
