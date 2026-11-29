class Notifier:
    """External dependency: sends SMS/email. Mocked in tests."""

    def send(self, to, message):
        raise NotImplementedError


class LogNotifier(Notifier):
    def __init__(self):
        self.sent = []

    def send(self, to, message):
        self.sent.append((to, message))
        print(f"[notify] {to}: {message}")
