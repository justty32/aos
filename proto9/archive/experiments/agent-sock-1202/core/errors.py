"""The exceptions core raises."""


class SetupError(Exception):
    """The agent cannot start; the message says why."""


class SaveError(Exception):
    """A save directory or save file that cannot be used; the message says why."""


class BrainError(Exception):
    """A model call failed; the turn fails with brain_error."""


class TurnFailed(Exception):
    def __init__(self, status, msg):
        super().__init__(msg)
        self.status = status
