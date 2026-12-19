"""What can go wrong with an account. `main.py` turns each into a response."""


class NotSignedIn(Exception):
    """There is no session, or it has ended."""


class NameNotAllowed(Exception):
    """The display name breaks the rule for names."""


class NameTaken(Exception):
    """Another account has the display name."""
