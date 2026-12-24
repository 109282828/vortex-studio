import tkinter as tk
from tkinter import ttk, messagebox
from tkinter import font as tkfont


class BindingDialog:
    """Окно «Привязка» — список аккаунтов и карточка с данными."""

    def __init__(self, parent, binding_view, log_cb=None):
        self.parent = parent
        self.view = binding_view
        self.log = log_cb or (lambda m: None)
        self.win = tk.Toplevel(parent)
        self.win.title("Привязка — данные аккаунтов")
        self.win.geometry("760x520")
        self.win.configure(bg="#0a0a10")
        self._build()

    def _build(self):
        ttk.Label(self.win, text="Аккаунты", style="Title.TLabel").pack(anchor="w", padx=16, pady=(14, 8))
        ttk.Label(self.win, text="Выбери аккаунт — покажет сессию, пароль, почту и ссылку.",
                  style="Dim.TLabel").pack(anchor="w", padx=16, pady=(0, 10))

        cols = ("username", "nickname", "topic")
        tree = ttk.Treeview(self.win, columns=cols, show="headings", height=8)
        for c, t in zip(cols, ["Username", "Ник", "Тема"]):
            tree.heading(c, text=t)
            tree.column(c, width=220, anchor="w")
        tree.pack(fill="x", padx=16, pady=8)
        for a in self.view.list_accounts():
            tree.insert("", "end", values=(a["username"], a["nickname"], a["topic"]))

        card = ttk.Frame(self.win, padding=16)
        card.pack(fill="both", expand=True, padx=16, pady=8)

        self.lbl_session = ttk.Label(card, text="Сессия: —", style="TLabel")
        self.lbl_session.pack(anchor="w", pady=2)
        self.lbl_email = ttk.Label(card, text="Почта: —", style="TLabel")
        self.lbl_email.pack(anchor="w", pady=2)
        self.lbl_password = ttk.Label(card, text="Пароль: —", style="TLabel")
        self.lbl_password.pack(anchor="w", pady=2)
        self.lbl_username = ttk.Label(card, text="Username: —", style="TLabel")
        self.lbl_username.pack(anchor="w", pady=2)
        self.lbl_link = ttk.Label(card, text="Ссылка: —", style="TLabel")
        self.lbl_link.pack(anchor="w", pady=2)
        self.lbl_notes = ttk.Label(card, text="Заметки: —", style="TLabel")
        self.lbl_notes.pack(anchor="w", pady=2)

        def on_select(_event):
            sel = tree.selection()
            if not sel:
                return
            values = tree.item(sel[0], "values")
            username = values[0] if values else None
            if not username:
                return
            d = self.view.details(username)
            if not d:
                return
            self.lbl_session.config(text=f"Сессия: {d['session']}")
            self.lbl_email.config(text=f"Почта: {d['email']}")
            self.lbl_password.config(text=f"Пароль: {d['password']}")
            self.lbl_username.config(text=f"Username: @{d['username'].lstrip('@')}")
            self.lbl_link.config(text=f"Ссылка: {d['link']}")
            self.lbl_notes.config(text=f"Заметки: {d['notes'] or '—'}")

        tree.bind("<<TreeviewSelect>>", on_select)
