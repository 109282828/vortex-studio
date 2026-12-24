# VORTEX Studio

Windows-приложение для управления TikTok-аккаунтами: прогрев, ИИ-генерация видео, баннеры, публикация, аналитика.

## Требования
- Windows 11
- Python 3.11+
- VPN-клиент (Хаб) с ключом Нидерландов

## Установка
1. Установи Python с python.org (галочка Add Python to PATH).
2. Открой терминал в папке проекта.
3. `pip install -r requirements.txt`
4. `python -m playwright install chromium`
5. `python main.py`

## Сборка .exe
Через GitHub Actions — автоматически при пуше в main. Артефакт в Releases.

## Структура
- `main.py` — точка входа
- `config.py` — конфиг и хранение
- `icon_gen.py` — иконка кодом
- `vpn_hook.py` — проверка VPN
- `tray.py` — трей и фон
- `ui/` — вкладки и экраны
- `core/` — логика (аккаунты, анализ, генерация)

## Лицензия
MIT
