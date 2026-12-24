import os
import json
from pathlib import Path

APP_NAME = "VORTEX Studio"
APP_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "VortexStudio"
CONFIG_FILE = APP_DIR / "config.json"
ICON_FILE = APP_DIR / "icon.png"
LOG_FILE = APP_DIR / "vortex.log"
DATA_DIR = APP_DIR / "data"

DEFAULT_CONFIG = {
    "registered": False,
    "admin_code": "",
    "accounts": [],
    "settings": {
        "language": "ru",
        "auto_vpn": True,
        "vpn_app": "Hiddify",
        "pause_start": "23:00",
        "pause_end": "03:00",
        "max_browsers": 15,
        "tabs_per_browser": 5,
        "notifications": True,
        "theme": "dark",
    },
    "analytics": {},
}

def ensure_dirs():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

def load_config():
    ensure_dirs()
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            cfg = DEFAULT_CONFIG.copy()
            cfg.update(data)
            return cfg
        except Exception:
            pass
    save_config(DEFAULT_CONFIG)
    return DEFAULT_CONFIG.copy()

def save_config(cfg):
    ensure_dirs()
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
