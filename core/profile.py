from pathlib import Path
import shutil


class ProfileEditor:
    """Меняет ник, описание, аватарку через автоматизацию."""

    def __init__(self, automation, log_cb=None, data_dir=None):
        self.automation = automation
        self.log = log_cb or (lambda m: None)
        self.data_dir = Path(data_dir or "data/avatars")
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def set_avatar_file(self, username, source_path):
        src = Path(source_path)
        if not src.exists():
            self.log(f"[Profile] Файл аватарки не найден: {source_path}")
            return None
        if src.suffix.lower() != ".png":
            self.log("[Profile] Аватарка должна быть .png")
            return None
        dest = self.data_dir / f"{username.replace('@', '').replace(' ', '_')}_{src.name}"
        try:
            shutil.copyfile(src, dest)
            self.log(f"[Profile] Аватарка сохранена: {dest}")
            return str(dest)
        except Exception as e:
            self.log(f"[Profile] Ошибка сохранения аватарки: {e}")
            return None

    def apply_profile(self, username, nickname=None, bio=None, avatar_path=None):
        try:
            ok = self.automation.update_profile(
                username,
                nickname=nickname,
                bio=bio,
                avatar_path=avatar_path,
            )
            if ok:
                self.log(f"[Profile] Профиль {username} обновлён")
            else:
                self.log(f"[Profile] Не удалось обновить профиль {username}")
            return ok
        except Exception as e:
            self.log(f"[Profile] Ошибка: {e}")
            return False
