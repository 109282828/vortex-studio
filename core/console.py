class Console:
    def __init__(self):
        self.logs = []

    def log(self, text):
        self.logs.append(text)
        print(text)

    def get_logs(self):
        return self.logs
