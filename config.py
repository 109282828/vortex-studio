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
    "admin_code": "6767",
    "accounts": [],
    "trading_accounts": [],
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
        "max_accounts": 100,
        "max_trading_accounts": 30,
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
            # слить settings
            merged_settings = DEFAULT_CONFIG["settings"].copy()
            if isinstance(data.get("settings"), dict):
                merged_settings.update(data["settings"])
            cfg["settings"] = merged_settings
            return cfg
        except Exception:
            pass
    save_config(DEFAULT_CONFIG)
    return {**DEFAULT_CONFIG, "settings": DEFAULT_CONFIG["settings"].copy()}


def save_config(cfg):
    ensure_dirs()
    try:
        tmp = CONFIG_FILE.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        tmp.replace(CONFIG_FILE)
    except Exception:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
