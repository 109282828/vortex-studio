import shutil
from pathlib import Path
from datetime import datetime


class BannerManager:
    """Управляет баннерами для аккаунтов."""

    def __init__(self, log_cb=None, data_dir=None):
        self.log = log_cb or (lambda m: None)
        self.data_dir = Path(data_dir or "data/banners")
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def set_banner(self, account_username, source_path):
        src = Path(source_path)
        if not src.exists():
            self.log(f"[Banner] Файл не найден: {source_path}")
            return None
        try:
            ext = src.suffix.lower() or ".png"
            dest = self.data_dir / f"{account_username.replace('@', '').replace(' ', '_')}_{int(datetime.now().timestamp())}{ext}"
            shutil.copyfile(src, dest)
            self.log(f"[Banner] Баннер сохранён: {dest}")
            return str(dest)
        except Exception as e:
            self.log(f"[Banner] Ошибка: {e}")
            return None

    def get_banner(self, account_username):
        prefix = account_username.replace('@', '').replace(' ', '_')
        files = sorted(self.data_dir.glob(f"{prefix}_*"))
        return str(files[-1]) if files else None

    def remove_banner(self, account_username):
        prefix = account_username.replace('@', '').replace(' ', '_')
        for f in self.data_dir.glob(f"{prefix}_*"):
            try:
                f.unlink()
            except Exception:
                pass
