import subprocess
import os
import time

def is_vpn_active():
    """Проверяет, есть ли активный VPN-адаптер с внешним IP."""
    try:
        result = subprocess.run(
            ["powershell", "-Command",
             "(Get-NetAdapter | Where-Object {$_.Status -eq 'Up' -and $_.Name -like '*VPN*'}).Name"],
            capture_output=True, text=True, timeout=5
        )
        return bool(result.stdout.strip())
    except Exception:
        return False

def start_vpn(app_name="Hiddify"):
    """Пытается запустить VPN-клиент по имени."""
    candidates = [
        f"{app_name}.exe",
        os.path.join(os.getenv("PROGRAMFILES", ""), app_name, f"{app_name}.exe"),
        os.path.join(os.getenv("LOCALAPPDATA", ""), "Programs", app_name, f"{app_name}.exe"),
    ]
    for path in candidates:
        try:
            if os.path.exists(path):
                subprocess.Popen([path])
                time.sleep(3)
                return True
        except Exception:
            continue
    return False

def ensure_vpn(app_name="Hiddify", timeout=15):
    """Проверяет VPN. Если выключен — запускает и ждёт."""
    if is_vpn_active():
        return True
    start_vpn(app_name)
    deadline = time.time() + timeout
    while time.time() < deadline:
        if is_vpn_active():
            return True
        time.sleep(1)
    return False
