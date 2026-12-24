import os
import json
from pathlib import Path

try:
    import requests
    REQUESTS_OK = True
except Exception:
    REQUESTS_OK = False


SYSTEM_PROMPT = (
    "Ты — встроенный ассистент приложения VORTEX Studio. "
    "Помогаешь пользователю с вопросами по TikTok-автоматизации, генерации видео, "
    "прогреву аккаунтов, трейдингу (демо), настройкам. "
    "Отвечай кратко (2-4 предложения), по делу, на русском. "
    "Если не знаешь — скажи прямо. Не выдумывай."
)


class Chat:
    """
    Чат с настоящим LLM.
    Приоритет:
      1. Ollama (http://localhost:11434) — локально, бесплатно.
      2. OpenAI-совместимый API (переменные окружения OPENAI_API_KEY + OPENAI_BASE_URL).
      3. Честный фолбэк-ответ «LLM недоступен».
    """

    def __init__(self, log_cb=None, config_file=None):
        self.log = log_cb or (lambda m: None)
        self.history = []
        self.config_file = Path(config_file) if config_file else None
        self._cfg = self._load_cfg()
        self.provider = None  # определим лениво

    def _load_cfg(self):
        if self.config_file and self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save_cfg(self):
        if not self.config_file:
            return
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self._cfg, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # ---------- Определение провайдера ----------
    def _detect_provider(self):
        if not REQUESTS_OK:
            return None

        # 1. Ollama
        try:
            r = requests.get("http://localhost:11434/api/tags", timeout=2)
            if r.status_code == 200:
                models = [m.get("name") for m in (r.json().get("models") or [])]
                if models:
                    preferred = self._cfg.get("ollama_model")
                    if preferred and preferred in models:
                        return ("ollama", "http://localhost:11434", preferred)
                    # популярные
                    for want in ("llama3.1", "llama3", "mistral", "qwen2.5", "phi3"):
                        for m in models:
                            if m.startswith(want):
                                return ("ollama", "http://localhost:11434", m)
                    return ("ollama", "http://localhost:11434", models[0])
        except Exception:
            pass

        # 2. OpenAI-совместимый API из переменных окружения
        api_key = os.getenv("OPENAI_API_KEY") or self._cfg.get("openai_api_key")
        base_url = os.getenv("OPENAI_BASE_URL") or self._cfg.get("openai_base_url")
        model = os.getenv("OPENAI_MODEL") or self._cfg.get("openai_model") or "gpt-4o-mini"
        if api_key:
            return ("openai", base_url or "https://api.openai.com/v1", model, api_key)

        return None

    def _ensure_provider(self):
        if self.provider is not None:
            return self.provider
        self.provider = self._detect_provider()
        if self.provider:
            self.log(f"[Chat] Провайдер: {self.provider[0]} · модель: {self.provider[2]}")
        else:
            self.log("[Chat] LLM не найден — Ollama не запущена, OPENAI_API_KEY не задан")
        return self.provider

    # ---------- Запрос к Ollama ----------
    def _ask_ollama(self, base_url, model, messages):
        try:
            r = requests.post(
                f"{base_url}/api/chat",
                json={"model": model, "messages": messages, "stream": False},
                timeout=60,
            )
            if r.status_code != 200:
                return None, f"Ollama HTTP {r.status_code}: {r.text[:200]}"
            data = r.json()
            content = (data.get("message") or {}).get("content") or ""
            return content.strip(), None
        except Exception as e:
            return None, f"Ollama ошибка: {e}"

    # ---------- Запрос к OpenAI-совместимому ----------
    def _ask_openai(self, base_url, model, api_key, messages):
        try:
            r = requests.post(
                f"{base_url.rstrip('/')}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={"model": model, "messages": messages},
                timeout=60,
            )
            if r.status_code != 200:
                return None, f"API HTTP {r.status_code}: {r.text[:200]}"
            data = r.json()
            content = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            return content.strip(), None
        except Exception as e:
            return None, f"API ошибка: {e}"

    # ---------- Публичный API ----------
    def send(self, message):
        self.history.append(("user", message))
        provider = self._ensure_provider()

        if not provider:
            reply = (
                "LLM недоступен. Установи Ollama (https://ollama.com) и запусти "
                "`ollama run llama3.1`, либо задай переменные окружения "
                "OPENAI_API_KEY и OPENAI_BASE_URL для OpenAI-совместимого API."
            )
            self.history.append(("vortex", reply))
            return reply

        kind = provider[0]
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for who, text in self.history[-12:]:
            role = "user" if who == "user" else "assistant"
            messages.append({"role": role, "content": text})

        if kind == "ollama":
            _, base_url, model = provider
            content, err = self._ask_ollama(base_url, model, messages)
        else:
            _, base_url, model, api_key = provider
            content, err = self._ask_openai(base_url, model, api_key, messages)

        if err or not content:
            reply = f"Не удалось получить ответ: {err or 'пустой ответ'}"
            self.history.append(("vortex", reply))
            self.log(f"[Chat] Ошибка: {err}")
            return reply

        reply = content
        self.history.append(("vortex", reply))
        return reply

    def get_history(self):
        return self.history

    def clear(self):
        self.history = []

    # ---------- Информация о состоянии (для UI) ----------
    def status(self):
        p = self._ensure_provider()
        if not p:
            return "LLM недоступен"
        if p[0] == "ollama":
            return f"Ollama · {p[2]}"
        return f"OpenAI API · {p[2]}"
