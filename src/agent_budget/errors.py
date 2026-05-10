class BudgetExceeded(RuntimeError):
    def __init__(self, message: str, snapshot=None):
        super().__init__(message)
        self.snapshot = snapshot

