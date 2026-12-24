class ScreenGrid:
    def __init__(self, max_windows=40):
        self.max_windows = max_windows
        self.windows = []

    def add(self, account_name):
        if len(self.windows) >= self.max_windows:
            return False
        self.windows.append({"account": account_name, "state": "idle"})
        return True

    def update(self, index, state):
        if 0 <= index < len(self.windows):
            self.windows[index]["state"] = state

    def list(self):
        return self.windows
