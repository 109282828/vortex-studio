import random


USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
]

VIEWPORTS = [
    {"width": 1366, "height": 768},
    {"width": 1440, "height": 900},
    {"width": 1536, "height": 864},
    {"width": 1600, "height": 900},
    {"width": 1920, "height": 1080},
    {"width": 1280, "height": 800},
]

LOCALES = ["ru-RU", "en-US", "en-GB", "uk-UA", "kk-KZ"]
TIMEZONES = ["Europe/Moscow", "Europe/Kyiv", "Europe/Warsaw", "Europe/Berlin", "Asia/Almaty"]

STEALTH_SCRIPT = r"""
(() => {
  // 1. Убираем webdriver
  Object.defineProperty(navigator, 'webdriver', { get: () => undefined });

  // 2. Плагины (живые браузеры имеют)
  Object.defineProperty(navigator, 'plugins', {
    get: () => [1, 2, 3, 4, 5]
  });

  // 3. Языки
  Object.defineProperty(navigator, 'languages', {
    get: () => ['ru-RU', 'ru', 'en-US', 'en']
  });

  // 4. Аппаратные параметры
  Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 8 });
  Object.defineProperty(navigator, 'deviceMemory', { get: () => 8 });

  // 5. WebGL vendor/renderer — маскируем
  const getParameter = WebGLRenderingContext.prototype.getParameter;
  WebGLRenderingContext.prototype.getParameter = function(parameter) {
    if (parameter === 37445) { return 'Intel Inc.'; }
    if (parameter === 37446) { return 'Intel Iris OpenGL Engine'; }
    return getParameter.apply(this, arguments);
  };

  // 6. Canvas fingerprint — слегка меняем (лёгкий шум)
  const toDataURL = HTMLCanvasElement.prototype.toDataURL;
  HTMLCanvasElement.prototype.toDataURL = function() {
    const ctx = this.getContext('2d');
    if (ctx) {
      try {
        const img = ctx.getImageData(0, 0, this.width, this.height);
        for (let i = 0; i < img.data.length; i += 4000) {
          img.data[i] = img.data[i] ^ 1;
        }
        ctx.putImageData(img, 0, 0);
      } catch(e) {}
    }
    return toDataURL.apply(this, arguments);
  };

  // 7. Permission query
  const originalQuery = window.navigator.permissions && window.navigator.permissions.query;
  if (originalQuery) {
    window.navigator.permissions.query = (parameters) => (
      parameters.name === 'notifications'
        ? Promise.resolve({ state: Notification.permission })
        : originalQuery(parameters)
    );
  }
})();
"""


def random_fingerprint():
    return {
        "user_agent": random.choice(USER_AGENTS),
        "viewport": random.choice(VIEWPORTS),
        "locale": random.choice(LOCALES),
        "timezone_id": random.choice(TIMEZONES),
    }


def apply_stealth(context):
    """Применяет скрытный скрипт ко всем страницам контекста."""
    try:
        context.add_init_script(STEALTH_SCRIPT)
    except Exception:
        pass


def has_captcha(page):
    """Универсальный детект капчи и антибот-челленджей."""
    selectors = [
        'iframe[src*="captcha"]',
        'iframe[src*="challenges"]',
        'iframe[src*="turnstile"]',
        'div[class*="captcha"]',
        'div[class*="challenge"]',
        'div[id*="captcha"]',
        'div[data-e2e*="captcha"]',
    ]
    try:
        for s in selectors:
            if page.query_selector(s):
                return True
        text = ""
        try:
            text = page.inner_text("body")[:2000].lower()
        except Exception:
            pass
        for phrase in ["verify you are human", "verify to continue",
                       "checking your browser", "подтвердите, что вы человек",
                       "проверка браузера", "are you a robot"]:
            if phrase in text:
                return True
        return False
    except Exception:
        return False
