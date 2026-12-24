from pathlib import Path


class BindingView:
    """
    Собирает данные для окна «Привязка»:
    сессия, пароль, почта, username, ссылка.
    """

    def __init__(self, accounts_manager, session_store):
        self.accounts = accounts_manager
        self.sessions = session_store

    def list_accounts(self):
        return [
            {
                "username": a.get("username"),
                "nickname": a.get("nickname", a.get("username")),
                "topic": a.get("topic", "—"),
            }
            for a in self.accounts.list()
        ]

    def details(self, username):
        acc = self.accounts.get(username)
        if not acc:
            return None
        return {
            "username": acc.get("username"),
            "nickname": acc.get("nickname", acc.get("username")),
            "email": acc.get("email", "—"),
            "password": acc.get("password", "—"),
            "session": self.sessions.duration(username) if self.sessions else "—",
            "link": self.accounts.account_link(username),
            "topic": acc.get("topic", "—"),
            "status": acc.get("status", "—"),
            "banner": acc.get("banner", ""),
            "notes": acc.get("notes", ""),
        }
