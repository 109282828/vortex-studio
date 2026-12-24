import sys
import shutil
import tkinter as tk
from tkinter import ttk


class SelfCheckDialog:
    def __init__(self, parent, log_cb=None):
        self.parent = parent
        self.log = log_cb or (lambda m: None)
        self.win = tk.Toplevel(parent)
        self.win.title("VORTEX Studio — Проверка")
        self.win.geometry("760x620")
        self.win.configure(bg="#07070d")
        self._build()
        self._run_checks()

    def _build(self):
        tk.Label(self.win, text="Проверка окружения", bg="#07070d", fg="#ffffff",
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=16, pady=(14, 6))
        tk.Label(self.win, text="Проверяем всё, что нужно для работы.",
                 bg="#07070d", fg="#8a879c", font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(0, 10))
        self.tree = ttk.Treeview(self.win, columns=("check", "status", "info"),
                                 show="headings", height=18)
        for c, t, w in [("check", "Проверка", 220), ("status", "Статус", 100), ("info", "Инфо", 380)]:
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=16, pady=8)
        ttk.Button(self.win, text="Закрыть", style="Accent.TButton",
                   command=self.win.destroy).pack(pady=10)

    def _add(self, name, ok, info):
        self.tree.insert("", "end", values=(name, "✓ OK" if ok else "✗ Ошибка", info))

    def _run_checks(self):
        self._add("Python", sys.version_info >= (3, 8), sys.version.split()[0])

        for mod, pkg in [("playwright", "playwright"), ("PIL", "pillow"),
                         ("pystray", "pystray"), ("pyttsx3", "pyttsx3"),
                         ("moviepy", "moviepy"), ("psutil", "psutil"),
                         ("plyer", "plyer")]:
            try:
                __import__(mod)
                self._add(pkg, True, "установлен")
            except Exception:
                self._add(pkg, False, "не установлен")

        try:
            from playwright.sync_api import sync_playwright
            pw = sync_playwright().start()
            try:
                exe_path = pw.chromium.executable_path
                exists = bool(exe_path)
            finally:
                pw.stop()
            self._add("Chromium", exists, exe_path if exists else "не найден")
        except Exception:
            self._add("Chromium", False, "не найден")

        try:
            import imageio_ffmpeg
            self._add("ffmpeg", True, imageio_ffmpeg.get_ffmpeg_exe()[-50:])
        except Exception:
            self._add("ffmpeg", shutil.which("ffmpeg") is not None,
                      "через imageio-ffmpeg" if shutil.which("ffmpeg") else "не найден")

        try:
            import pyttsx3
            eng = pyttsx3.init()
            voices = eng.getProperty("voices") or []
            ru = [v for v in voices if "ru" in str(v.languages).lower() or "russian" in (v.name or "").lower()]
            self._add("Русский SAPI", bool(ru),
                      f"найдено: {len(ru)}" if ru else "не найден — озвучка англ.")
        except Exception as e:
            self._add("SAPI", False, str(e))

        ollama_ok, ollama_info = False, "не запущена"
        try:
            import requests
            r = requests.get("http://localhost:11434/api/tags", timeout=2)
            if r.status_code == 200:
                models = [m.get("name") for m in (r.json().get("models") or [])]
                ollama_ok = bool(models)
                ollama_info = f"моделей: {len(models)} · {models[0] if models else '—'}"
        except Exception:
            pass
        self._add("Ollama (LLM)", ollama_ok, ollama_info)

        import os
        openai_ok = bool(os.getenv("OPENAI_API_KEY"))
        self._add("OpenAI API", openai_ok, "ключ задан" if openai_ok else "не задан")

        try:
            from config import CONFIG_FILE, DATA_DIR
            self._add("Конфиг", CONFIG_FILE.exists(), str(CONFIG_FILE))
            self._add("Папка данных", DATA_DIR.exists(), str(DATA_DIR))
        except Exception as e:
            self._add("Конфиг", False, str(e))
