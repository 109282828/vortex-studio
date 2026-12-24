import sys
import threading

try:
    import ctypes
    from ctypes import wintypes
    WIN_NOTIFY = True
except Exception:
    WIN_NOTIFY = False


def _windows_balloon(title: str, message: str):
    if not WIN_NOTIFY:
        return
    try:
        # Простейшее уведомление через tkinter-окно, если приложение активно
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        root.title(title)
        root.after(4000, root.destroy)
        root.bell()
        root.deiconify()
        root.geometry("320x80+%d+%d" % (
            root.winfo_screenwidth() - 340, 20))
        root.configure(bg="#12121a")
        lbl = tk.Label(root, text=f"{title}\n{message}",
                       bg="#12121a", fg="#e8e6f2",
                       font=("Segoe UI", 10), padx=16, pady=12,
                       wraplength=290, justify="left")
        lbl.pack(fill="both", expand=True)
        root.attributes("-topmost", True)
        root.mainloop()
    except Exception:
        pass


class Notifier:
    def __init__(self, log_cb=None, enabled=True):
        self.log = log_cb or (lambda m: None)
        self.enabled = enabled

    def notify(self, title, message):
        if not self.enabled:
            return
        self.log(f"[Notify] {title}: {message}")
        threading.Thread(target=_windows_balloon,
                         args=(title, message), daemon=True).start()
