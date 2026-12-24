import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path


class AccountDialog:
    def __init__(self, parent, accounts_manager, profile_editor,
                 log_cb=None, on_saved=None):
        self.parent = parent
        self.accounts = accounts_manager
        self.profile = profile_editor
        self.log = log_cb or (lambda m: None)
        self.on_saved = on_saved
        self.avatar_path = ""

        self.win = tk.Toplevel(parent)
        self.win.title("Добавить TikTok-аккаунт")
        self.win.geometry("560x720")
        self.win.configure(bg="#07070d")
        self._build()

    def _build(self):
        tk.Label(self.win, text="Подключение TikTok-аккаунта", bg="#07070d",
                 fg="#ffffff", font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=18, pady=(16, 4))
        tk.Label(self.win, text="Профиль применится при первом запуске.",
                 bg="#07070d", fg="#8a879c", font=("Segoe UI", 9)).pack(anchor="w", padx=18, pady=(0, 12))

        frame = tk.Frame(self.win, bg="#07070d", padding=18)
        frame.pack(fill="both", expand=True)

        def field(label, key):
            tk.Label(frame, text=label, bg="#07070d", fg="#eceaf6",
                     font=("Segoe UI", 10)).pack(anchor="w", pady=(6, 2))
            e = ttk.Entry(frame, width=48)
            e.pack(anchor="w")
            setattr(self, f"entry_{key}", e)

        field("Username (без @):", "username")
        field("Ник:", "nickname")
        field("Описание:", "bio")
        field("Почта:", "email")
        field("Пароль:", "password")

        tk.Label(frame, text="Тема:", bg="#07070d", fg="#eceaf6",
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(8, 2))
        self.entry_topic = ttk.Entry(frame, width=48)
        self.entry_topic.pack(anchor="w")

        tk.Label(frame, text="Язык:", bg="#07070d", fg="#eceaf6",
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(8, 2))
        self.combo_lang = ttk.Combobox(frame, values=["Русский", "English", "Другой"],
                                       state="readonly", width=45)
        self.combo_lang.set("Русский")
        self.combo_lang.pack(anchor="w")

        tk.Label(frame, text="Видео в день:", bg="#07070d", fg="#eceaf6",
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(8, 2))
        self.combo_interval = ttk.Combobox(frame, values=["3", "4"], state="readonly", width=45)
        self.combo_interval.set("3")
        self.combo_interval.pack(anchor="w")

        tk.Label(frame, text="Аватар (.png):", bg="#07070d", fg="#eceaf6",
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(8, 2))
        row = tk.Frame(frame, bg="#07070d")
        row.pack(anchor="w")
        self.lbl_avatar = tk.Label(row, text="не выбран", bg="#07070d", fg="#8a879c",
                                   font=("Segoe UI", 9))
        self.lbl_avatar.pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Выбрать .png", style="Ghost.TButton",
                   command=self._pick_avatar).pack(side="left")

        ttk.Button(frame, text="Сохранить", style="Accent.TButton",
                   command=self._save).pack(anchor="w", pady=(18, 0))

    def _pick_avatar(self):
        path = filedialog.askopenfilename(filetypes=[("PNG", "*.png")])
        if not path:
            return
        if not path.lower().endswith(".png"):
            messagebox.showerror("VORTEX Studio", "Только .png")
            return
        self.avatar_path = path
        self.lbl_avatar.config(text=Path(path).name)

    def _save(self):
        username = self.entry_username.get().strip()
        if not username:
            messagebox.showerror("VORTEX Studio", "Введите username.")
            return
        if self.accounts.get(username):
            messagebox.showerror("VORTEX Studio", "Такой аккаунт уже есть.")
            return
        nickname = self.entry_nickname.get().strip() or username
        bio = self.entry_bio.get().strip()
        email = self.entry_email.get().strip()
        password = self.entry_password.get().strip()
        topic = self.entry_topic.get().strip() or "fyp"
        lang = self.combo_lang.get() or "Русский"
        interval = int(self.combo_interval.get() or 3)

        acc = self.accounts.add(
            username=username, topic=topic, language=lang, interval=interval,
            nickname=nickname, bio=bio, avatar=self.avatar_path,
            email=email, password=password,
        )
        if not acc:
            messagebox.showwarning("VORTEX Studio", "Лимит 100 аккаунтов.")
            return

        self.win.destroy()
        if self.on_saved:
            self.on_saved(username)
