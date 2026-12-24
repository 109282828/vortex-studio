class Chat:
    def __init__(self):
        self.history = []

    def send(self, message):
        self.history.append(("user", message))
        reply = f"Понял: «{message}». Работаю."
        self.history.append(("vortex", reply))
        return reply

    def get_history(self):
        return self.history
