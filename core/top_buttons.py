import tkinter as tk
from tkinter import ttk, messagebox


class TopButtons:
    """
    Панель кнопок управления в шапке:
    Стоп / Старт / Перезапуск / Тишина / Отчёт / Привязка.
    """

    def __init__(self, parent, controller, binding_view,
                 on_report=None, log_cb=None):
        self.parent = parent
        self.controller = controller
        self.binding = binding_view
        self.on_report = on_report
        self.log = log_cb or (lambda m: None)
        self.frame = ttk.Frame(parent)
        self._build()

    def _build(self):
        ttk.Button(self.frame, text="Старт", style="Accent.TButton",
                   command=self._on_start).pack(side="left", padx=4)
        ttk.Button(self.frame, text="Стоп", style="Ghost.TButton",
                   command=self._on_stop).pack(side="left", padx=4)
        ttk.Button(self.frame, text="Перезапуск", style="Ghost.TButton",
                   command=self._on_restart).pack(side="left", padx=4)
        ttk.Button(self.frame, text="Тишина", style="Ghost.TButton",
                   command=self._on_silence).pack(side="left", padx=4)
        ttk.Button(self.frame, text="Отчёт", style="Ghost.TButton",
                   command=self._on_report).pack(side="left", padx=4)
        ttk.Button(self.frame, text="Привязка", style="Ghost.TButton",
                   command=self._on_binding).pack(side="left", padx=4)

    def _on_start(self):
        try:
            self.controller.start_all()
            self.log("[UI] Старт всех ботов по очереди")
        except Exception as e:
            self.log(f"[UI] Ошибка старта: {e}")

    def _on_stop(self):
        try:
            self.controller.stop_all()
            self.log("[UI] Стоп всех ботов по очереди")
        except Exception as e:
            self.log(f"[UI] Ошибка стопа: {e}")

    def _on_restart(self):
        try:
            self.controller.restart_all()
            self.log("[UI] Перезапуск страниц по очереди")
        except Exception as e:
            self.log(f"[UI] Ошибка перезапуска: {e}")

    def _on_silence(self):
        try:
            self.controller.start_silence()
            self.log("[UI] Режим тишины 20 минут")
        except Exception as e:
            self.log(f"[UI] Ошибка тишины: {e}")

    def _on_report(self):
        if self.on_report:
            try:
                self.on_report()
            except Exception as e:
                self.log(f"[UI] Ошибка отчёта: {e}")

    def _on_binding(self):
        try:
            from core.bind_dialog import BindingDialog
            BindingDialog(self.parent, self.binding, self.log)
        except Exception as e:
            self.log(f"[UI] Ошибка окна привязки: {e}")
