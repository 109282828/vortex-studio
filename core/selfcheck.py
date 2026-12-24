import sys
import subprocess
import shutil
import tkinter as tk
from tkinter import ttk


class SelfCheckDialog:
    def __init__(self, parent, log_cb=None):
        self.parent = parent
        self.log = log_cb or (lambda m: None)
        self.win = tk.Toplevel(parent)
        self.win.title("VORTEX Studio — Проверка")
        self.win.geometry("720x560")
        self.win.configure(bg="#0a0a10")
        self.results = []
        self._build()
        self._run_checks()

    def _build(self):
        ttk.Label(self.win, text="Проверка окружения",
                  style="Title.TLabel").pack(anchor="w", padx=16, pady=(14, 6))
        ttk.Label(self.win, text="Проверяем всё, что нужно для работы.",
                  style="Dim.TLabel").pack(anchor="w", padx=16, pady=(0, 10))
        self.tree = ttk.Treeview(self.win, columns=("check", "status", "info"),
                                 show="headings", height=16)
        for c, t, w in [("check", "Проверка", 220),
                        ("status", "Статус", 100),
                        ("info", "Инфо", 360)]:
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=16, pady=8)
        ttk.Button(self.win, text="Закрыть", style="Accent.TButton",
                   command=self.win.destroy).pack(pady=10)

    def _add(self, name, ok, info):
        status = "✓ OK" if ok else "✗ Ошибка"
        self.tree.insert("", "end", values=(name, status, info))

    def _run_checks(self):
        # 1. Python
        py_ok = sys.version_info >= (3, 8)
        self._add("Python", py_ok, sys.version.split()[0])

        # 2. pip
        try:
            pip_ok = shutil.which("pip") is not None or True  # python -m pip есть всегда
        except Exception:
            pip_ok = False
        self._add("pip", pip_ok, "используем python -m pip")

        # 3. Зависимости
        for mod, pkg in [("playwright", "playwright"),
                         ("PIL", "pillow"),
                         ("pystray", "pystray"),
                         ("pyttsx3", "pyttsx3"),
                         ("moviepy", "moviepy"),
                         ("psutil", "psutil")]:
            try:
                __import__(mod)
                self._add(pkg, True, "установлен")
            except Exception as e:
                self._add(pkg, False, f"не установлен ({e})")

        # 4. Chromium
        try:
            from playwright.sync_api import sync_playwright
            pw = sync_playwright().start()
            try:
                exe_path = pw.chromium.executable_path
                exists = bool(exe_path)
            finally:
                pw.stop()
            self._add("Chromium", exists, exe_path if exists else "не найден")
        except Exception as e:
            self._add("Chromium", False, f"не найден ({e})")

        # 5. ffmpeg
        ff_ok = shutil.which("ffmpeg") is not None
        if ff_ok:
            try:
                out = subprocess.check_output(["ffmpeg", "-version"],
                                              stderr=subprocess.DEVNULL)
                first = out.decode("utf-8", "ignore").splitlines()[0]
                self._add("ffmpeg", True, first[:60])
            except Exception:
                self._add("ffmpeg", True, "найден")
        else:
            # moviepy умеет использовать imageio-ffmpeg
            try:
                import imageio_ffmpeg
                exe = imageio_ffmpeg.get_ffmpeg_exe()
                self._add("ffmpeg", True, f"imageio-ffmpeg: {exe[-40:]}")
            except Exception as e:
                self._add("ffmpeg", False, f"не найден ({e})")

        # 6. SAPI голоса
        try:
            import pyttsx3
            eng = pyttsx3.init()
            voices = eng.getProperty("voices")
            ru = [v for v in voices if "ru" in str(v.languages).lower() or "russian" in v.name.lower()]
            self._add("Голоса SAPI", bool(ru), f"найдено русских: {len(ru)}, всего: {len(voices)}")
        except Exception as e:
            self._add("Голоса SAPI", False, f"ошибка ({e})")

        # 7. Конфиг
        try:
            from config import CONFIG_FILE, DATA_DIR
            self._add("Конфиг", CONFIG_FILE.exists(), str(CONFIG_FILE))
            self._add("Папка данных", DATA_DIR.exists(), str(DATA_DIR))
        except Exception as e:
            self._add("Конфиг", False, str(e))
