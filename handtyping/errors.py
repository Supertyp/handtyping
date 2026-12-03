"""Errors that are shown to the user."""


class FontRejected(Exception):
    """The uploaded font can't be processed. `message` is shown to the user."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
