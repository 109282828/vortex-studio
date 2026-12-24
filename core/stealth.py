import random

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
]

VIEWPORTS = [
    {"width": 1366, "height": 768}, {"width": 1440, "height": 900},
    {"width": 1536, "height": 864}, {"width": 1600, "height": 900},
    {"width": 1920, "height": 1080}, {"width": 1280, "height": 800},
]

LOCALES = ["ru-RU", "en-US", "en-GB", "uk-UA", "kk-KZ"]
TIMEZONES = ["Europe/Moscow", "Europe/Kyiv", "Europe/Warsaw", "Europe/Berlin", "Asia/Almaty"]

STEALTH_SCRIPT = r"""
(() => {
  Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
  Object.defineProperty(navigator, 'plugins', {
    get: () => [
      { name: 'PDF Viewer', filename: 'internal-pdf-viewer', length: 1 },
      { name: 'Chrome PDF Viewer', filename: 'internal-pdf-viewer', length: 1 },
      { name: 'Chromium PDF Viewer', filename: 'internal-pdf-viewer', length: 1 },
      { name: 'Microsoft Edge PDF Viewer', filename: 'internal-pdf-viewer', length: 1 },
      { name: 'WebKit built-in PDF', filename: 'internal-pdf-viewer', length: 1 }
    ]
  });
  Object.defineProperty(navigator, 'languages', { get: () => ['ru-RU', 'ru', 'en-US', 'en'] });
  Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 8 });
  Object.defineProperty(navigator, 'deviceMemory', { get: () => 8 });
  const getParameter = WebGLRenderingContext.prototype.getParameter;
  WebGLRenderingContext.prototype.getParameter = function(p) {
    if (p === 37445) return 'Intel Inc.';
    if (p === 37446) return 'Intel Iris OpenGL Engine';
    return getParameter.apply(this, arguments);
  };
  const toDataURL = HTMLCanvasElement.prototype.toDataURL;
  HTMLCanvasElement.prototype.toDataURL = function() {
    try {
      const ctx = this.getContext('2d');
      if (ctx) {
        const img = ctx.getImageData(0, 0, this.width, this.height);
        for (let i = 0; i < img.data.length; i += 4000) img.data[i] ^= 1;
        ctx.putImageData(img, 0, 0);
      }
    } catch(e) {}
    return toDataURL.apply(this, arguments);
  };
  const origQuery = window.navigator.permissions && window.navigator.permissions.query;
  if (origQuery) window.navigator.permissions.query = (p) =>
    p.name === 'notifications' ? Promise.resolve({ state: Notification.permission }) : origQuery(p);
  if (!window.chrome) window.chrome = { runtime: {} };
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
    try:
        context.add_init_script(STEALTH_SCRIPT)
    except Exception:
        pass


def has_captcha(page):
    selectors = [
        'iframe[src*="captcha"]', 'iframe[src*="challenges"]',
        'iframe[src*="turnstile"]', 'div[class*="captcha"]',
        'div[class*="challenge"]', 'div[id*="captcha"]',
        'div[data-e2e*="captcha"]',
    ]
    try:
        for s in selectors:
            if page.query_selector(s):
                return True
        try:
            text = page.inner_text("body")[:2000].lower()
        except Exception:
            text = ""
        for phrase in ["verify you are human", "verify to continue",
                       "checking your browser", "подтвердите, что вы человек",
                       "проверка браузера", "are you a robot"]:
            if phrase in text:
                return True
        return False
    except Exception:
        return False
