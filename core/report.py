class ReportDialog:
    """Окно «Отчёт дня» — отдельная кнопка."""

    def __init__(self, parent, analytics, log_cb=None):
        import tkinter as tk
        from tkinter import ttk

        self.parent = parent
        self.analytics = analytics
        self.log = log_cb or (lambda m: None)
        self.win = tk.Toplevel(parent)
        self.win.title("Отчёт дня")
        self.win.geometry("640x520")
        self.win.configure(bg="#0a0a10")
        self._build()

    def _build(self):
        from tkinter import ttk
        ttk.Label(self.win, text="Отчёт дня", style="Title.TLabel").pack(anchor="w", padx=16, pady=(14, 6))

        data = self.analytics.daily_report() if self.analytics else {}
        lines = [
            f"Дата: {data.get('date', '—')}",
            f"Видео сегодня: {data.get('videos_today', 0)}",
            f"Просмотров сегодня: {data.get('views_today', 0)}",
            f"Лайков сегодня: {data.get('likes_today', 0)}",
            "",
            f"Всего видео: {data.get('total_videos', 0)}",
            f"Всего просмотров: {data.get('total_views', 0)}",
            f"Средние просмотры: {data.get('avg_views', 0)}",
        ]
        top = data.get("top_video")
        if top:
            lines.append(f"Лучшее видео: «{top.get('video', '—')}» — {top.get('views', 0)} просмотров.")
        lines.append("")
        lines.append("Рекомендации:")
        for r in data.get("recommendations", []):
            lines.append(f"• {r}")

        text = "\n".join(lines)
        txt = tk.Text(self.win, bg="#12121a", fg="#e8e6f2", bd=0,
                      wrap="word", padx=16, pady=14)
        txt.insert("1.0", text)
        txt.config(state="disabled")
        txt.pack(fill="both", expand=True, padx=16, pady=(0, 16))
