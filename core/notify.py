import threading

try:
    from plyer import notification as _plyer_notify
    PLYER_OK = True
except Exception:
    PLYER_OK = False


class Notifier:
    def __init__(self, log_cb=None, enabled=True):
        self.log = log_cb or (lambda m: None)
        self.enabled = enabled

    def notify(self, title, message):
        if not self.enabled:
            return
        self.log(f"[Notify] {title}: {message}")
        threading.Thread(target=self._send, args=(title, message), daemon=True).start()

    def _send(self, title, message):
        if PLYER_OK:
            try:
                _plyer_notify.notify(
                    title=str(title),
                    message=str(message),
                    app_name="VORTEX Studio",
                    timeout=5,
                )
                return
            except Exception as e:
                self.log(f"[Notify] plyer ошибка: {e}")
        # фолбэк — PowerShell balloon на Windows
        try:
            import subprocess, base64
            ps = (
                "Add-Type -AssemblyName System.Windows.Forms;"
                "$n = New-Object System.Windows.Forms.NotifyIcon;"
                "$n.Icon = [System.Drawing.SystemIcons]::Information;"
                "$n.Visible = $true;"
                f"$n.ShowBalloonTip(5000, '{title.replace(chr(39), chr(39)*2)}', '{message.replace(chr(39), chr(39)*2)}', [System.Windows.Forms.ToolTipIcon]::Info);"
                "Start-Sleep -Seconds 6;"
                "$n.Dispose();"
            )
            enc = base64.b64encode(ps.encode("utf-16le")).decode("ascii")
            subprocess.Popen(
                ["powershell", "-NoProfile", "-EncodedCommand", enc],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
        except Exception as e:
            self.log(f"[Notify] PowerShell ошибка: {e}")
