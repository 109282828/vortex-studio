import random
import textwrap
from pathlib import Path

try:
    import pyttsx3
    TTS_OK = True
except Exception:
    TTS_OK = False

try:
    from moviepy.editor import ColorClip, CompositeVideoClip, TextClip, ImageClip, AudioFileClip
    MOVIEPY_OK = True
except Exception:
    MOVIEPY_OK = False

try:
    from PIL import Image
    PIL_OK = True
except Exception:
    PIL_OK = False


class TTS:
    @staticmethod
    def synthesize(text: str, out_wav: Path, log=None) -> bool:
        if not TTS_OK:
            if log: log("[Video] pyttsx3 не установлен")
            return False
        try:
            engine = pyttsx3.init()
            voices = engine.getProperty("voices") or []
            ru_voice = None
            for v in voices:
                langs = v.languages or []
                lang_str = ""
                if langs:
                    try:
                        lang_str = langs[0].decode("utf-8", "ignore") if isinstance(langs[0], bytes) else str(langs[0])
                    except Exception:
                        lang_str = str(langs[0])
                if "ru" in lang_str.lower() or "russian" in (v.name or "").lower():
                    ru_voice = v
                    break
            if ru_voice:
                engine.setProperty("voice", ru_voice.id)
                if log: log(f"[Video] Голос: {ru_voice.name}")
            else:
                if log: log("[Video] ⚠ Русский SAPI-голос не найден, озвучка будет на английском")
            engine.setProperty("rate", 180)
            engine.setProperty("volume", 1.0)
            engine.save_to_file(text, str(out_wav))
            engine.runAndWait()
            return Path(out_wav).exists()
        except Exception as e:
            if log: log(f"[Video] Ошибка TTS: {e}")
            return False


class VideoBuilder:
    def __init__(self, log_cb=None, output_dir=None):
        self.log = log_cb or (lambda m: None)
        self.output_dir = Path(output_dir or "data/videos")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _bg_color(self):
        return random.choice([(18, 14, 30), (10, 10, 20), (22, 12, 32),
                              (14, 20, 30), (28, 18, 40), (12, 16, 26)])

    def _make_banner_image(self, banner_path, width, height):
        if not PIL_OK or not banner_path or not Path(banner_path).exists():
            return None
        try:
            img = Image.open(banner_path).convert("RGBA")
            img.thumbnail((width, height))
            return img
        except Exception:
            return None

    def build(self, topic, plan, out_name=None, banner_path=None, voice_text=None, quality="fhd"):
        if not MOVIEPY_OK:
            self.log("[Video] moviepy не установлен")
            return None
        try:
            duration = int(plan.get("duration", 15))
            w, h = (2160, 3840) if quality == "4k" else (1080, 1920)
            font_size = 96 if quality == "4k" else 56
            bg = self._bg_color()
            scenes = plan.get("scenes") or [{"t": 0, "text": topic}]

            audio_path = None
            if TTS_OK:
                text = voice_text or " ".join(s.get("text", "") for s in scenes)
                audio_path = self.output_dir / f"voice_{int(random.random()*1e6)}.wav"
                if TTS.synthesize(text, audio_path, self.log):
                    self.log("[Video] Озвучка сгенерирована")
                else:
                    audio_path = None

            background = ColorClip(size=(w, h), color=bg, duration=duration)
            clips = [background]
            for s in scenes:
                t, txt = s.get("t", 0), s.get("text", "")
                if not txt: continue
                try:
                    tc = TextClip(
                        textwrap.fill(txt, 28 if quality == "fhd" else 22),
                        fontsize=font_size, color="white", font="Arial",
                        method="caption", size=(w - 160, None), align="center",
                    )
                    tc = tc.set_position(("center", h * 0.55)).set_start(t).set_duration(3)
                    clips.append(tc)
                except Exception as e:
                    self.log(f"[Video] Ошибка сцены: {e}")

            if banner_path:
                banner_img = self._make_banner_image(banner_path, w - 120, 420)
                if banner_img is not None:
                    tmp = self.output_dir / f"banner_{int(random.random()*1e6)}.png"
                    try:
                        banner_img.save(tmp)
                        insert_at = plan.get("banner_insert_time", max(3, duration // 3))
                        bc = ImageClip(str(tmp)).set_duration(3).set_start(insert_at)
                        bc = bc.set_position(("center", h * 0.72))
                        clips.append(bc)
                        self.log(f"[Video] Баннер вставлен на {insert_at}с")
                    except Exception:
                        pass

            final = CompositeVideoClip(clips, size=(w, h)).set_duration(duration)
            if audio_path and Path(audio_path).exists():
                try:
                    final = final.set_audio(AudioFileClip(str(audio_path)))
                except Exception:
                    pass

            if not out_name:
                out_name = f"video_{int(random.random()*1e6)}_{quality}.mp4"
            out_path = self.output_dir / out_name
            self.log(f"[Video] Монтаж ({quality}): {out_path}")
            final.write_videofile(str(out_path), fps=24, codec="libx264",
                                  audio_codec="aac", preset="ultrafast",
                                  threads=2, logger=None)
            final.close()
            self.log("[Video] Готово")
            return str(out_path)
        except Exception as e:
            self.log(f"[Video] Ошибка: {e}")
            return None

    def clone_best(self, topic, plan, banner_path=None, quality="fhd"):
        new_plan = dict(plan)
        scenes = list(plan.get("scenes", []))
        random.shuffle(scenes)
        new_plan["scenes"] = scenes
        new_plan["duration"] = plan.get("duration", 15)
        new_plan["banner_insert_time"] = random.randint(2, max(3, new_plan["duration"] // 2))
        self.log("[Video] Клон — сцены перемешаны, новый фон и позиция баннера")
        return self.build(topic, new_plan, banner_path=banner_path, quality=quality)
