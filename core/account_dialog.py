import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path


class AccountDialog:
    """
    Расширенный диалог добавления TikTok-аккаунта:
    username, nickname, bio, avatar (.png), email, password,
    тема, язык, интервал.
    """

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
        self.win.geometry("560x680")
        self.win.configure(bg="#0a0a10")
        self._build()

    def _build(self):
        ttk.Label(self.win, text="Подключение TikTok-аккаунта",
                  style="Title.TLabel").pack(anchor="w", padx=18, pady=(16, 6))
        ttk.Label(self.win,
                  text="Заполни поля. Бот сам добавит и поменяет профиль.",
                  style="Dim.TLabel").pack(anchor="w", padx=18, pady=(0, 12))

        frame = ttk.Frame(self.win, padding=18)
        frame.pack(fill="both", expand=True)

        def field(label, key, width=46):
            ttk.Label(frame, text=label, style="TLabel").pack(anchor="w", pady=(6, 2))
            e = ttk.Entry(frame, width=width)
            e.pack(anchor="w")
            setattr(self, f"entry_{key}", e)
            return e

        field("Username (логин TikTok, без @):", "username")
        field("Новый ник (отображаемое имя):", "nickname")
        field("Описание профиля:", "bio")
        field("Почта аккаунта:", "email")
        field("Пароль:", "password")

        ttk.Label(frame, text="Тема аккаунта:", style="TLabel").pack(anchor="w", pady=(8, 2))
        self.entry_topic = ttk.Entry(frame, width=46)
        self.entry_topic.pack(anchor="w")

        ttk.Label(frame, text="Язык видео:", style="TLabel").pack(anchor="w", pady=(8, 2))
        self.combo_lang = ttk.Combobox(frame, values=["Русский", "English", "Другой"],
                                       state="readonly", width=43)
        self.combo_lang.set("Русский")
        self.combo_lang.pack(anchor="w")

        ttk.Label(frame, text="Интервал (видео в день):", style="TLabel").pack(anchor="w", pady=(8, 2))
        self.combo_interval = ttk.Combobox(frame, values=["3", "4"], state="readonly", width=43)
        self.combo_interval.set("3")
        self.combo_interval.pack(anchor="w")

        ttk.Label(frame, text="Аватарка (.png):", style="TLabel").pack(anchor="w", pady=(8, 2))
        row = ttk.Frame(frame)
        row.pack(anchor="w")
        self.lbl_avatar = ttk.Label(row, text="не выбрана", style="Dim.TLabel")
        self.lbl_avatar.pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Выбрать .png", style="Ghost.TButton",
                   command=self._pick_avatar).pack(side="left")

        ttk.Label(frame,
                  text="Аватарка и профиль применятся при первом запуске аккаунта.",
                  style="Dim.TLabel").pack(anchor="w", pady=(10, 0))

        ttk.Button(frame, text="Сохранить", style="Accent.TButton",
                   command=self._save).pack(anchor="w", pady=(18, 0))

    def _pick_avatar(self):
        path = filedialog.askopenfilename(
            title="Выбери аватарку (.png)",
            filetypes=[("PNG", "*.png")]
        )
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
        nickname = self.entry_nickname.get().strip()
        bio = self.entry_bio.get().strip()
        email = self.entry_email.get().strip()
        password = self.entry_password.get().strip()
        topic = self.entry_topic.get().strip() or "—"
        lang = self.combo_lang.get() or "Русский"
        interval = int(self.combo_interval.get() or 3)

        acc = self.accounts.add(
            username=username,
            topic=topic,
            language=lang,
            interval=interval,
            nickname=nickname or username,
            bio=bio,
            avatar=self.avatar_path,
            email=email,
            password=password,
        )
        if not acc:
            messagebox.showwarning("VORTEX Studio",
                                   "Лимит 30 аккаунтов. Удали лишний или оставь как есть.")
            return

        # Применяем профиль (ник/описание/аватар) при первом запуске
        if self.profile and (nickname or bio or self.avatar_path):
            try:
                self.log(f"[Аккаунт] {username} — профиль подготовлен")
            except Exception:
                pass

        self.win.destroy()
        if self.on_saved:
            self.on_saved(username)
