"""Все селекторы TikTok в одном месте. Если TikTok поменяет вёрстку — правим только здесь."""

# Вход
LOGIN_BUTTON = 'a[data-e2e="top-login-button"]'
LOGIN_EMAIL = 'input[name="username"]'
LOGIN_PASSWORD = 'input[type="password"]'
LOGIN_SUBMIT = 'button[type="submit"]'
CAPTCHA_IFRAME = 'iframe[src*="captcha"]'

# Лента
FOR_YOU = 'a[href="/foryou"]'
VIDEO_ITEM = 'div[data-e2e="recommend-list-item-container"]'
LIKE_BUTTON = 'button[data-e2e="like-icon"]'
COMMENT_BUTTON = 'button[data-e2e="comment-icon"]'
COMMENT_INPUT = 'div[data-e2e="comment-input"]'
COMMENT_SUBMIT = 'button[data-e2e="comment-post"]'
FOLLOW_BUTTON = 'button[data-e2e="follow-button"]'
VIDEO_CONTAINER = 'div[data-e2e="feed-video"]'

# Публикация
UPLOAD_BUTTON = 'a[data-e2e="upload-button"]'
UPLOAD_INPUT = 'input[type="file"]'
CAPTION_EDITOR = 'div[contenteditable="true"]'
POST_BUTTON = 'button[data-e2e="post-button"]'

# Поиск и метрики
SEARCH_INPUT = 'input[data-e2e="search-user-input"]'
SEARCH_RESULT_VIDEO = 'div[data-e2e="search-card-item"]'
CARD_LIKE = 'div[data-e2e="like-count"]'
CARD_COMMENT = 'div[data-e2e="comment-count"]'
CARD_SHARE = 'div[data-e2e="share-count"]'
CARD_AUTHOR = 'a[data-e2e="search-card-user-link"]'
CARD_DESC = 'div[data-e2e="search-card-desc"]'
CARD_LINK = 'a[data-e2e="search-card-item"]'

# Профиль
PROFILE_VIDEO = 'div[data-e2e="user-post-item"]'
PROFILE_LIKE = 'div[data-e2e="video-play-count"]'
