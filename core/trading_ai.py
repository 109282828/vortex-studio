import random
import time
import json
from pathlib import Path


class TradingAI:
    """
    Логика ИИ для вкладки «График».
    Имитация трейдинга с запоминанием ошибок и самообучением.
    """

    def __init__(self, log_cb=None, data_dir=None):
        self.log = log_cb or (lambda m: None)
        self.data_dir = Path(data_dir or "data/trading")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.errors_file = self.data_dir / "errors.json"
        self.errors = self._load_errors()
        self.strategies = [
            "скальпинг на 5m", "пробой канала", "отбой от уровня",
            "тренд по EMA", "новостной импульс", "уровень Фибоначчи",
            "RSI-дивиргенция", "объёмный всплеск"
        ]

    def _load_errors(self):
        if self.errors_file.exists():
            try:
                with open(self.errors_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save_errors(self):
        try:
            tmp = self.errors_file.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.errors, f, ensure_ascii=False, indent=2)
            tmp.replace(self.errors_file)
        except Exception as e:
            self.log(f"[TradingAI] Не удалось сохранить ошибки: {e}")

    def remember_error(self, error_text):
        self.errors.append({
            "text": error_text,
            "time": time.time(),
        })
        self._save_errors()
        self.log(f"[TradingAI] Запомнил ошибку: {error_text}")

    def is_known_error(self, error_text):
        for e in self.errors:
            if e["text"] == error_text:
                return True
        return False

    def pick_strategy(self):
        return random.choice(self.strategies)

    def simulate_step(self):
        """Один шаг симуляции: стратегия, результат, ошибки."""
        strategy = self.pick_strategy()
        success = random.random() > 0.35
        result = {
            "strategy": strategy,
            "success": success,
            "profit": round(random.uniform(1.5, 12.0), 2) if success else round(-random.uniform(0.5, 5.0), 2),
        }
        if not success:
            err = f"провал стратегии {strategy}"
            if not self.is_known_error(err):
                self.remember_error(err)
        return result

    def summary(self):
        return {
            "total_errors": len(self.errors),
            "strategies": len(self.strategies),
        }
