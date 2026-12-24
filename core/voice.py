import random
import subprocess
from pathlib import Path

try:
    import yt_dlp
    YTDLP_OK = True
except Exception:
    YTDLP_OK = False

try:
    from TTS.api import TTS as XTTS
    XTTS_OK = True
except Exception:
    XTTS_OK = False

try:
    import pyttsx3
    SAPI_OK = True
except Exception:
    SAPI_OK = False


class VoiceManager:
    """
    Управляет голосами для видео.
    Приоритет:
      1. Клонированный голос (XTTS) из референс-файла (скачанного с видоса).
      2. SAPI (Windows) — если нет XTTS или референса.
      3. Оригинальный звук (если есть аудио из видоса — можно просто использовать его).
    """

    def __init__(self, log_cb=None, data_dir=None):
        self.log = log_cb or (lambda m: None)
        self.data_dir = Path(data_dir or "data/voices")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.references_dir = self.data_dir / "refs"
        self.references_dir.mkdir(parents=True, exist_ok=True)

    # ---------- Скачать аудио из видео ----------
    def download_audio_from_video(self, video_url, name=None):
        if not YTDLP_OK:
            self.log("[Voice] yt-dlp не установлен")
            return None
        try:
            safe = (name or f"ref_{int(random.random()*1e6)}").replace(" ", "_")
            out_tpl = str(self.references_dir / f"{safe}.%(ext)s")
            opts = {
                "format": "bestaudio/best",
                "outtmpl": out_tpl,
                "quiet": True,
                "noplaylist": True,
                "postprocessors": [{"key": "FFmpegExtractAudio",
                                    "preferredcodec": "wav",
                                    "preferredquality": "192"}],
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(video_url, download=True)
            wav_path = self.references_dir / f"{safe}.wav"
            if wav_path.exists():
                self.log(f"[Voice] Аудио скачано: {wav_path}")
                return str(wav_path)
            return None
        except Exception as e:
            self.log(f"[Voice] Ошибка скачивания аудио: {e}")
            return None

    # ---------- Список референсов ----------
    def list_references(self):
        return sorted([str(p) for p in self.references_dir.glob("*.wav")])

    def pick_reference(self):
        refs = self.list_references()
        return random.choice(refs) if refs else None

    # ---------- XTTS-синтез ----------
    def _xtts_synthesize(self, text, out_wav, speaker_ref):
        if not XTTS_OK:
            return False
        try:
            self.log("[Voice] XTTS синтез...")
            tts = XTTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2",
                       progress_bar=False)
            tts.tts_to_file(text=text, speaker_wav=speaker_ref,
                            language="ru", file_path=str(out_wav))
            return Path(out_wav).exists()
        except Exception as e:
            self.log(f"[Voice] XTTS ошибка: {e}")
            return False

    # ---------- SAPI ----------
    def _sapi_synthesize(self, text, out_wav):
        if not SAPI_OK:
            return False
        try:
            engine = pyttsx3.init()
            voices = engine.getProperty("voices") or []
            ru = None
            for v in voices:
                langs = v.languages or []
                ls = ""
                if langs:
                    ls = langs[0].decode("utf-8", "ignore") if isinstance(langs[0], bytes) else str(langs[0])
                if "ru" in ls.lower() or "russian" in (v.name or "").lower():
                    ru = v
                    break
            if ru:
                engine.setProperty("voice", ru.id)
                self.log(f"[Voice] SAPI голос: {ru.name}")
            else:
                self.log("[Voice] ⚠ Русский SAPI не найден — англ. голос")
            engine.setProperty("rate", 180)
            engine.setProperty("volume", 1.0)
            engine.save_to_file(text, str(out_wav))
            engine.runAndWait()
            return Path(out_wav).exists()
        except Exception as e:
            self.log(f"[Voice] SAPI ошибка: {e}")
            return False

    # ---------- Главный метод ----------
    def synthesize(self, text, out_wav):
        """
        Пытается:
        1. XTTS с референсом (если XTTS + референс есть).
        2. SAPI (если XTTS нет).
        Возвращает True/False.
        """
        out_wav = Path(out_wav)

        if XTTS_OK:
            ref = self.pick_reference()
            if ref:
                self.log(f"[Voice] Референс: {Path(ref).name}")
                if self._xtts_synthesize(text, out_wav, ref):
                    return True
                self.log("[Voice] XTTS не сработал — фолбэк на SAPI")

        return self._sapi_synthesize(text, out_wav)
