# Универсальные селекторы TikTok — с фолбэками.

LOGIN_BUTTONS = [
    'a[data-e2e="top-login-button"]',
    'button:has-text("Log in")',
    'button:has-text("Войти")',
    'a:has-text("Log in")',
]

LOGIN_EMAIL_SEL = [
    'input[name="username"]',
    'input[type="text"][name="username"]',
    'input[placeholder*="email"]',
    'input[placeholder*="Username"]',
    'input[type="email"]',
]

LOGIN_PASSWORD_SEL = [
    'input[type="password"]',
    'input[name="password"]',
]

LOGIN_SUBMIT_SEL = [
    'button[type="submit"]',
    'button:has-text("Log in")',
    'button:has-text("Войти")',
]

CAPTCHA_SELECTORS = [
    'iframe[src*="captcha"]',
    'iframe[src*="challenges"]',
    'iframe[src*="turnstile"]',
    'div[class*="captcha"]',
    'div[class*="challenge"]',
]

LIKE_SEL = [
    'button[data-e2e="like-icon"]',
    'button[aria-label*="Like"]',
    'button[aria-label*="Нравится"]',
    'span[data-e2e="like-icon"]',
]

COMMENT_BTN_SEL = [
    'button[data-e2e="comment-icon"]',
    'button[aria-label*="comment"]',
]

COMMENT_INPUT_SEL = [
    'div[data-e2e="comment-input"]',
    'div[contenteditable="true"]',
]

COMMENT_SUBMIT_SEL = [
    'button[data-e2e="comment-post"]',
    'button:has-text("Post")',
    'button:has-text("Опубликовать")',
]

FOLLOW_SEL = [
    'button[data-e2e="follow-button"]',
    'button:has-text("Follow")',
    'button:has-text("Подписаться")',
]

VIDEO_ITEM_SEL = [
    'div[data-e2e="recommend-list-item-container"]',
    'div[data-e2e="feed-video"]',
]

UPLOAD_INPUT_SEL = [
    'input[type="file"]',
    'input[accept*="video"]',
]

CAPTION_EDITOR_SEL = [
    'div[contenteditable="true"]',
    'div[data-e2e="caption"]',
    'textarea[placeholder*="caption"]',
]

POST_BUTTON_SEL = [
    'button[data-e2e="post-button"]',
    'button:has-text("Post")',
    'button:has-text("Опубликовать")',
]

PROFILE_VIDEO_SEL = [
    'div[data-e2e="user-post-item"]',
    'div[data-e2e="user-post-item-list"] > div',
]

# ===== Для TrendParser =====

SEARCH_RESULT_VIDEO = [
    'div[data-e2e="search_top-item"]',
    'div[data-e2e="search-card-item"]',
    'div[data-e2e="search_video-item"]',
    'div[data-e2e="search-result-item"]',
]

CARD_LIKE = [
    'strong[data-e2e="search-card-like-container"]',
    'span[data-e2e="like-count"]',
]

CARD_COMMENT = [
    'strong[data-e2e="search-card-comment-container"]',
    'span[data-e2e="comment-count"]',
]

CARD_SHARE = [
    'strong[data-e2e="search-card-share-container"]',
    'span[data-e2e="share-count"]',
]

CARD_AUTHOR = [
    'a[data-e2e="search-card-user-unique-id"]',
    'p[data-e2e="search-card-user-unique-id"]',
    'div[data-e2e="search-card-user-name"]',
]

CARD_DESC = [
    'div[data-e2e="search-card-desc"]',
    'span[data-e2e="search-card-video-desc"]',
]

CARD_LINK = [
    'a[data-e2e="search-card-link"]',
    'a[href*="/video/"]',
]
